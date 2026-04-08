"""Dashboard statistics repository for aggregation queries."""

from types import SimpleNamespace
from typing import Any

from sqlalchemy import Date as SADate
from sqlalchemy import case, cast, func, or_, select, true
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
        base_stmt = (
            select(
                Channel.name.label("campaign_name"),
                func.count(Interaction.id).label("start_count"),
                func.count(case((Interaction.dialog_length >= 4, 1))).label("active_count"),
                func.count(case((Interaction.result_call == "link provided", 1))).label("link_count"),
                func.count(case((Interaction.result_call == "phone provided", 1))).label("phone_count"),
                func.count(case((Interaction.is_transfered_to_operator.is_(True), 1))).label(
                    "transfered_to_operator_count"
                ),
            )
            .select_from(Interaction)
            .join(Channel, Interaction.channel_id == Channel.id)
        )

        base_stmt = apply_interaction_filters(base_stmt, **filter_kwargs)
        base_stmt = base_stmt.where(Interaction.channel_id.isnot(None))
        base_stmt = base_stmt.group_by(Channel.name)

        filtered_interactions = apply_interaction_filters(
            select(
                Interaction.id.label("interaction_id"),
                Channel.name.label("campaign_name"),
            )
            .select_from(Interaction)
            .join(Channel, Interaction.channel_id == Channel.id)
            .where(Interaction.channel_id.isnot(None)),
            **filter_kwargs,
        ).subquery("filtered_funnel_interactions")

        rating_lateral = (
            select(
                func.count(case((Message.rating == "LIKE", 1))).label("like_count"),
                func.count(case((Message.rating == "DISLIKE", 1))).label("dislike_count"),
                func.count(case((Message.rating.isnot(None), 1))).label("rated_count"),
            )
            .select_from(Message)
            .where(Message.interaction_id == filtered_interactions.c.interaction_id)
            .lateral("funnel_summary_rating_lateral")
        )

        ratings_stmt = (
            select(
                filtered_interactions.c.campaign_name.label("campaign_name"),
                func.coalesce(func.sum(rating_lateral.c.like_count), 0).label("like_count"),
                func.coalesce(func.sum(rating_lateral.c.dislike_count), 0).label("dislike_count"),
                func.count(case((rating_lateral.c.rated_count > 0, 1))).label("rated_calls_count"),
            )
            .select_from(filtered_interactions)
            .outerjoin(rating_lateral, true())
            .group_by(filtered_interactions.c.campaign_name)
        )

        base_result = await self._session.execute(base_stmt)
        ratings_result = await self._session.execute(ratings_stmt)
        base_rows = list(base_result.all())
        ratings_by_campaign = {row.campaign_name: row for row in ratings_result.all()}

        merged_rows: list[Any] = []
        for base_row in base_rows:
            rating_row = ratings_by_campaign.get(base_row.campaign_name)
            merged_rows.append(
                SimpleNamespace(
                    campaign_name=base_row.campaign_name,
                    start_count=base_row.start_count,
                    active_count=base_row.active_count,
                    link_count=base_row.link_count,
                    phone_count=base_row.phone_count,
                    transfered_to_operator_count=base_row.transfered_to_operator_count,
                    like_count=rating_row.like_count if rating_row is not None else 0,
                    dislike_count=rating_row.dislike_count if rating_row is not None else 0,
                    rated_calls_count=rating_row.rated_calls_count if rating_row is not None else 0,
                )
            )
        return merged_rows

    async def get_funnel_daily_rows(
        self,
        **filter_kwargs: Any,
    ) -> list[Any]:
        """Return funnel daily breakdown grouped by (date, campaign_name).

        Each row: (day, campaign_name, start_count, active_count, link_count, phone_count,
        transfered_to_operator_count).
        """
        day_expr = cast(Interaction.start_time, SADate)

        base_stmt = (
            select(
                day_expr.label("day"),
                Channel.name.label("campaign_name"),
                func.count(Interaction.id).label("start_count"),
                func.count(case((Interaction.dialog_length >= 4, 1))).label("active_count"),
                func.count(case((Interaction.result_call == "link provided", 1))).label("link_count"),
                func.count(case((Interaction.result_call == "phone provided", 1))).label("phone_count"),
                func.count(case((Interaction.is_transfered_to_operator.is_(True), 1))).label(
                    "transfered_to_operator_count"
                ),
            )
            .select_from(Interaction)
            .join(Channel, Interaction.channel_id == Channel.id)
        )

        base_stmt = apply_interaction_filters(base_stmt, **filter_kwargs)
        base_stmt = base_stmt.where(Interaction.channel_id.isnot(None))
        base_stmt = base_stmt.group_by(day_expr, Channel.name)
        base_stmt = base_stmt.order_by(day_expr, Channel.name)

        filtered_interactions = apply_interaction_filters(
            select(
                Interaction.id.label("interaction_id"),
                cast(Interaction.start_time, SADate).label("day"),
                Channel.name.label("campaign_name"),
            )
            .select_from(Interaction)
            .join(Channel, Interaction.channel_id == Channel.id)
            .where(Interaction.channel_id.isnot(None)),
            **filter_kwargs,
        ).subquery("filtered_funnel_daily_interactions")

        rating_lateral = (
            select(
                func.count(case((Message.rating == "LIKE", 1))).label("like_count"),
                func.count(case((Message.rating == "DISLIKE", 1))).label("dislike_count"),
            )
            .select_from(Message)
            .where(Message.interaction_id == filtered_interactions.c.interaction_id)
            .lateral("funnel_daily_rating_lateral")
        )

        ratings_stmt = (
            select(
                filtered_interactions.c.day.label("day"),
                filtered_interactions.c.campaign_name.label("campaign_name"),
                func.coalesce(func.sum(rating_lateral.c.like_count), 0).label("like_count"),
                func.coalesce(func.sum(rating_lateral.c.dislike_count), 0).label("dislike_count"),
            )
            .select_from(filtered_interactions)
            .outerjoin(rating_lateral, true())
            .group_by(filtered_interactions.c.day, filtered_interactions.c.campaign_name)
            .order_by(filtered_interactions.c.day, filtered_interactions.c.campaign_name)
        )

        base_result = await self._session.execute(base_stmt)
        ratings_result = await self._session.execute(ratings_stmt)
        base_rows = list(base_result.all())
        ratings_by_key = {(row.day, row.campaign_name): row for row in ratings_result.all()}

        merged_rows: list[Any] = []
        for base_row in base_rows:
            rating_row = ratings_by_key.get((base_row.day, base_row.campaign_name))
            merged_rows.append(
                SimpleNamespace(
                    day=base_row.day,
                    campaign_name=base_row.campaign_name,
                    start_count=base_row.start_count,
                    active_count=base_row.active_count,
                    link_count=base_row.link_count,
                    phone_count=base_row.phone_count,
                    transfered_to_operator_count=base_row.transfered_to_operator_count,
                    like_count=rating_row.like_count if rating_row is not None else 0,
                    dislike_count=rating_row.dislike_count if rating_row is not None else 0,
                )
            )
        return merged_rows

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
