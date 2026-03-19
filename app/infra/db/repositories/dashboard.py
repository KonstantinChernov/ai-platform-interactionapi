"""Dashboard statistics repository for aggregation queries."""

from datetime import date, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import Date as SADate
from sqlalchemy import case, cast, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db.models.channel import Channel
from app.infra.db.models.enums import SourceType
from app.infra.db.models.interaction import Interaction


def _coalesced_result_call() -> Any:
    """COALESCE(NULLIF(result_call, ''), 'no_result') expression."""
    return func.coalesce(func.nullif(Interaction.result_call, ""), "no_result")


def _base_filters(
    *,
    project_id: UUID,
    start_date: date,
    end_date: date,
    source: SourceType | None,
    require_dialog: bool = True,
) -> list[Any]:
    """Build shared WHERE conditions for all dashboard queries."""
    conditions: list[Any] = [
        Interaction.project_id == project_id,
        Interaction.start_time >= start_date,
        Interaction.start_time < end_date + timedelta(days=1),
        Interaction.is_empty.is_(False),
    ]
    if require_dialog:
        conditions.append(Interaction.dialog_length > 0)
    if source is not None:
        conditions.append(Interaction.source == source)
    return conditions


class DashboardRepository:
    """Repository for dashboard aggregation queries."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_campaign_statistics_rows(
        self,
        *,
        project_id: UUID,
        start_date: date,
        end_date: date,
        source: SourceType | None = None,
        channel_names: list[str] | None = None,
        long_call_threshold: int = 120,
    ) -> list[Any]:
        """Return rows grouped by (campaign_name, result_call).

        Each row: (campaign_name, result_call_norm, total, long_count).
        """
        from sqlalchemy import select

        result_expr = _coalesced_result_call()
        long_count = func.count(case((Interaction.duration >= long_call_threshold, 1)))

        stmt = (
            select(
                Channel.name.label("campaign_name"),
                result_expr.label("result_call_norm"),
                func.count().label("total"),
                long_count.label("long_count"),
            )
            .select_from(Interaction)
            .join(Channel, Interaction.channel_id == Channel.id)
            .where(
                *_base_filters(
                    project_id=project_id,
                    start_date=start_date,
                    end_date=end_date,
                    source=source,
                ),
                Interaction.channel_id.isnot(None),
                Channel.name.isnot(None),
            )
            .group_by(Channel.name, result_expr)
        )

        if channel_names:
            stmt = stmt.where(Channel.name.in_(channel_names))

        result = await self._session.execute(stmt)
        return list(result.all())

    async def get_funnel_summary_rows(
        self,
        *,
        project_id: UUID,
        start_date: date,
        end_date: date,
        source: SourceType | None = None,
    ) -> list[Any]:
        """Return funnel summary grouped by campaign_name.

        Each row: (campaign_name, start_count, active_count, link_count, phone_count).
        """
        from sqlalchemy import select

        stmt = (
            select(
                Channel.name.label("campaign_name"),
                func.count().label("start_count"),
                func.count(case((Interaction.dialog_length >= 4, 1))).label("active_count"),
                func.count(case((Interaction.result_call == "link provided", 1))).label("link_count"),
                func.count(case((Interaction.result_call == "phone provided", 1))).label("phone_count"),
            )
            .select_from(Interaction)
            .join(Channel, Interaction.channel_id == Channel.id)
            .where(
                *_base_filters(
                    project_id=project_id,
                    start_date=start_date,
                    end_date=end_date,
                    source=source,
                ),
                Interaction.channel_id.isnot(None),
            )
            .group_by(Channel.name)
        )

        result = await self._session.execute(stmt)
        return list(result.all())

    async def get_funnel_daily_rows(
        self,
        *,
        project_id: UUID,
        start_date: date,
        end_date: date,
        source: SourceType | None = None,
    ) -> list[Any]:
        """Return funnel daily breakdown grouped by (date, campaign_name).

        Each row: (day, campaign_name, start_count, active_count, link_count, phone_count).
        """
        from sqlalchemy import select

        day_expr = cast(Interaction.start_time, SADate)

        stmt = (
            select(
                day_expr.label("day"),
                Channel.name.label("campaign_name"),
                func.count().label("start_count"),
                func.count(case((Interaction.dialog_length >= 4, 1))).label("active_count"),
                func.count(case((Interaction.result_call == "link provided", 1))).label("link_count"),
                func.count(case((Interaction.result_call == "phone provided", 1))).label("phone_count"),
            )
            .select_from(Interaction)
            .join(Channel, Interaction.channel_id == Channel.id)
            .where(
                *_base_filters(
                    project_id=project_id,
                    start_date=start_date,
                    end_date=end_date,
                    source=source,
                ),
                Interaction.channel_id.isnot(None),
            )
            .group_by(day_expr, Channel.name)
            .order_by(day_expr, Channel.name)
        )

        result = await self._session.execute(stmt)
        return list(result.all())

    async def get_result_distribution_rows(
        self,
        *,
        project_id: UUID,
        start_date: date,
        end_date: date,
        source: SourceType | None = None,
        result_call_filter: str | None = None,
        channel_name: str | None = None,
        long_call_threshold: int | None = None,
    ) -> list[Any]:
        """Return result distribution rows.

        Each row: (result_call_norm, total, with_conv, without_conv).

        When long_call_threshold is given, adds `duration >= threshold` filter.
        Endpoint 3 does NOT filter dialog_length > 0 (require_dialog=False).
        """
        from sqlalchemy import select

        result_expr = _coalesced_result_call()

        with_conv = func.count(case((Interaction.dialog_length > 0, 1)))
        without_conv = func.count(case((Interaction.dialog_length == 0, 1)))

        conditions = _base_filters(
            project_id=project_id,
            start_date=start_date,
            end_date=end_date,
            source=source,
            require_dialog=False,
        )

        need_channel_join = channel_name is not None
        stmt = select(
            result_expr.label("result_call_norm"),
            func.count().label("total"),
            with_conv.label("with_conv"),
            without_conv.label("without_conv"),
        ).select_from(Interaction)

        if need_channel_join:
            stmt = stmt.join(Channel, Interaction.channel_id == Channel.id)
            conditions.append(Channel.name == channel_name)

        if result_call_filter is not None:
            if result_call_filter == "no_result":
                from sqlalchemy import or_

                conditions.append(
                    or_(
                        Interaction.result_call.is_(None),
                        Interaction.result_call == "",
                        Interaction.result_call == "no_result",
                    )
                )
            else:
                conditions.append(Interaction.result_call == result_call_filter)

        if long_call_threshold is not None:
            conditions.append(Interaction.duration >= long_call_threshold)

        stmt = stmt.where(*conditions).group_by(result_expr)

        result = await self._session.execute(stmt)
        return list(result.all())
