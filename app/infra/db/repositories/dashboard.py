"""Dashboard statistics repository for aggregation queries."""

from typing import Any

from sqlalchemy import Date as SADate
from sqlalchemy import case, cast, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db.models.channel import Channel
from app.infra.db.models.interaction import Interaction
from app.infra.db.models.message import Message
from app.infra.db.repositories.filters import apply_interaction_filters


def _coalesced_result_call() -> Any:
    """COALESCE(NULLIF(result_call, ''), 'no_result') expression."""
    return func.coalesce(func.nullif(Interaction.result_call, ""), "no_result")


class DashboardRepository:
    """Repository for dashboard aggregation queries."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_campaign_statistics_rows(
        self,
        *,
        long_call_threshold: int = 120,
        **filter_kwargs: Any,
    ) -> list[Any]:
        """Return rows grouped by (campaign_name, result_call).

        Each row: (campaign_name, result_call_norm, total, long_count).
        """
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
        )

        stmt = apply_interaction_filters(stmt, **filter_kwargs)
        stmt = stmt.where(Interaction.channel_id.isnot(None), Channel.name.isnot(None))
        stmt = stmt.group_by(Channel.name, result_expr)

        result = await self._session.execute(stmt)
        return list(result.all())

    async def get_funnel_summary_rows(
        self,
        **filter_kwargs: Any,
    ) -> list[Any]:
        """Return funnel summary grouped by campaign_name.

        Each row: (campaign_name, start_count, active_count, link_count, phone_count,
        transfered_to_operator_count).
        """
        stmt = (
            select(
                Channel.name.label("campaign_name"),
                func.count(func.distinct(Interaction.id)).label("start_count"),
                func.count(func.distinct(case((Interaction.dialog_length >= 4, Interaction.id)))).label("active_count"),
                func.count(func.distinct(case((Interaction.result_call == "link provided", Interaction.id)))).label(
                    "link_count"
                ),
                func.count(func.distinct(case((Interaction.result_call == "phone provided", Interaction.id)))).label(
                    "phone_count"
                ),
                func.count(
                    func.distinct(case((Interaction.is_transfered_to_operator.is_(True), Interaction.id)))
                ).label("transfered_to_operator_count"),
                func.count(case((Message.rating == "LIKE", 1))).label("like_count"),
                func.count(case((Message.rating == "DISLIKE", 1))).label("dislike_count"),
                func.count(func.distinct(case((Message.rating.isnot(None), Interaction.id)))).label(
                    "rated_calls_count"
                ),
            )
            .select_from(Interaction)
            .join(Channel, Interaction.channel_id == Channel.id)
            .outerjoin(Message, Message.interaction_id == Interaction.id)
        )

        stmt = apply_interaction_filters(stmt, **filter_kwargs)
        stmt = stmt.where(Interaction.channel_id.isnot(None))
        stmt = stmt.group_by(Channel.name)

        result = await self._session.execute(stmt)
        return list(result.all())

    async def get_funnel_daily_rows(
        self,
        **filter_kwargs: Any,
    ) -> list[Any]:
        """Return funnel daily breakdown grouped by (date, campaign_name).

        Each row: (day, campaign_name, start_count, active_count, link_count, phone_count,
        transfered_to_operator_count).
        """
        day_expr = cast(Interaction.start_time, SADate)

        stmt = (
            select(
                day_expr.label("day"),
                Channel.name.label("campaign_name"),
                func.count(func.distinct(Interaction.id)).label("start_count"),
                func.count(func.distinct(case((Interaction.dialog_length >= 4, Interaction.id)))).label("active_count"),
                func.count(func.distinct(case((Interaction.result_call == "link provided", Interaction.id)))).label(
                    "link_count"
                ),
                func.count(func.distinct(case((Interaction.result_call == "phone provided", Interaction.id)))).label(
                    "phone_count"
                ),
                func.count(
                    func.distinct(case((Interaction.is_transfered_to_operator.is_(True), Interaction.id)))
                ).label("transfered_to_operator_count"),
                func.count(case((Message.rating == "LIKE", 1))).label("like_count"),
                func.count(case((Message.rating == "DISLIKE", 1))).label("dislike_count"),
            )
            .select_from(Interaction)
            .join(Channel, Interaction.channel_id == Channel.id)
            .outerjoin(Message, Message.interaction_id == Interaction.id)
        )

        stmt = apply_interaction_filters(stmt, **filter_kwargs)
        stmt = stmt.where(Interaction.channel_id.isnot(None))
        stmt = stmt.group_by(day_expr, Channel.name)
        stmt = stmt.order_by(day_expr, Channel.name)

        result = await self._session.execute(stmt)
        return list(result.all())

    async def get_result_distribution_rows(
        self,
        *,
        long_call_threshold: int | None = None,
        **filter_kwargs: Any,
    ) -> list[Any]:
        """Return result distribution rows.

        Each row: (result_call_norm, total, with_conv, without_conv).

        When long_call_threshold is given, adds ``duration >= threshold`` filter.
        Uses ``require_dialog=False`` so dialog_length=0 rows count as
        "without_conversation".

        The ``result_call`` filter receives special ``no_result`` handling:
        when the list contains ``"no_result"``, it also matches NULL / empty
        result_call values (consistent with the COALESCED grouping expression).
        """
        result_call_filter: list[str] | None = filter_kwargs.pop("result_call", None)

        result_expr = _coalesced_result_call()

        with_conv = func.count(case((Interaction.dialog_length > 0, 1)))
        without_conv = func.count(case((Interaction.dialog_length == 0, 1)))

        stmt = select(
            result_expr.label("result_call_norm"),
            func.count().label("total"),
            with_conv.label("with_conv"),
            without_conv.label("without_conv"),
        ).select_from(Interaction)

        stmt = apply_interaction_filters(stmt, require_dialog=False, **filter_kwargs)

        if result_call_filter is not None:
            no_result_requested = "no_result" in result_call_filter
            normal_values = [v for v in result_call_filter if v != "no_result"]

            conditions: list[Any] = []
            if normal_values:
                conditions.append(Interaction.result_call.in_(normal_values))
            if no_result_requested:
                conditions.append(
                    or_(
                        Interaction.result_call.is_(None),
                        Interaction.result_call == "",
                        Interaction.result_call == "no_result",
                    )
                )
            if conditions:
                stmt = stmt.where(or_(*conditions))

        if long_call_threshold is not None:
            stmt = stmt.where(Interaction.duration >= long_call_threshold)

        stmt = stmt.group_by(result_expr)

        result = await self._session.execute(stmt)
        return list(result.all())
