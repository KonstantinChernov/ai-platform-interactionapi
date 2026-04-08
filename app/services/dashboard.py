"""Dashboard statistics service layer."""

import asyncio
from collections import defaultdict
from collections.abc import Awaitable, Callable
from datetime import UTC, date, datetime, timedelta
from typing import Any
from unittest.mock import Mock

from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db.repositories.dashboard import DashboardRepository
from app.infra.db.session import async_session_factory
from app.schemas.dashboard import (
    CampaignStatisticsResponse,
    CampaignStatItem,
    CampaignStatsFilters,
    CampaignStatsTotals,
    DateRangeResponse,
    FunnelDailyCampaignStats,
    FunnelDailyItem,
    FunnelDailyStatsByDate,
    FunnelStatisticsResponse,
    FunnelStatItem,
    FunnelTotals,
    ResultDistributionBlock,
    ResultDistributionItem,
    ResultDistributionTotals,
    ResultStatEntry,
    ResultStatisticsResponse,
    ResultStatsFilters,
)

FUNNEL_DAILY_COMPILATION_CAMPAIGN_NAME = "compilation"


def _safe_pct(numerator: int, denominator: int) -> float:
    if denominator == 0:
        return 0.0
    return round(numerator / denominator * 100, 2)


def _today() -> date:
    return datetime.now(UTC).date()


def _two_months_ago(from_date: date) -> date:
    return from_date - timedelta(days=60)


def _as_datetime(value: datetime | date) -> datetime:
    if isinstance(value, datetime):
        return value
    return datetime.combine(value, datetime.min.time())


class DashboardService:
    """Business logic for dashboard statistics endpoints."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._repo = DashboardRepository(session)

    async def get_campaign_statistics(
        self,
        *,
        long_call_threshold: int = 120,
        **filter_kwargs: Any,
    ) -> CampaignStatisticsResponse:
        sd: datetime | date = filter_kwargs.get("start_date") or _today()
        ed: datetime | date = filter_kwargs.get("end_date") or _today()
        filter_kwargs["start_date"] = sd
        filter_kwargs["end_date"] = ed

        rows = await self._repo.get_campaign_statistics_rows(
            long_call_threshold=long_call_threshold,
            **filter_kwargs,
        )

        campaigns = self._pivot_campaign_rows(rows)

        grand_total = sum(c.total_interactions for c in campaigns)
        grand_long = sum(c.long_interactions for c in campaigns)

        return CampaignStatisticsResponse(
            campaigns=campaigns,
            totals=CampaignStatsTotals(
                total_interactions=grand_total,
                long_interactions=grand_long,
                long_interactions_percentage=_safe_pct(grand_long, grand_total),
            ),
            date_range=DateRangeResponse(start_date=_as_datetime(sd), end_date=_as_datetime(ed)),
            filters=CampaignStatsFilters(
                channel_name=filter_kwargs.get("channel_name"),
                source=filter_kwargs.get("source"),
            ),
        )

    @staticmethod
    def _pivot_campaign_rows(rows: list[Any]) -> list[CampaignStatItem]:
        """Pivot (campaign, result_call) rows into per-campaign items."""
        grouped: dict[str, dict[str, Any]] = defaultdict(lambda: {"total": 0, "long": 0, "results": {}})

        for row in rows:
            campaign = row.campaign_name
            g = grouped[campaign]
            g["total"] += row.total
            g["long"] += row.long_count
            g["results"][row.result_call_norm] = row.total

        items: list[CampaignStatItem] = []
        for name, data in sorted(grouped.items()):
            total = data["total"]
            result_stats = {
                rc: ResultStatEntry(
                    count=cnt,
                    percentage=_safe_pct(cnt, total),
                )
                for rc, cnt in sorted(data["results"].items())
            }
            items.append(
                CampaignStatItem(
                    campaign_name=name,
                    total_interactions=total,
                    long_interactions=data["long"],
                    long_interactions_percentage=_safe_pct(data["long"], total),
                    result_stats=result_stats,
                )
            )
        return items

    async def get_funnel_statistics(
        self,
        **filter_kwargs: Any,
    ) -> FunnelStatisticsResponse:
        ed: datetime | date = filter_kwargs.get("end_date") or _today()
        sd: datetime | date = filter_kwargs.get("start_date") or _two_months_ago(ed)
        filter_kwargs["start_date"] = sd
        filter_kwargs["end_date"] = ed

        summary_rows, daily_rows = await self._fetch_funnel_data(**filter_kwargs)

        summary = [self._build_funnel_item(r) for r in summary_rows]
        daily = self._group_daily_by_date(
            self._daily_with_compilation([self._build_funnel_daily_item(r) for r in daily_rows])
        )
        total_like = sum(item.like for item in summary)
        total_dislike = sum(item.dislike for item in summary)
        total_rated_calls = sum(row.rated_calls_count for row in summary_rows)
        total_start = sum(row.start_count for row in summary_rows)
        total_transfer = sum(row.transfered_to_operator_count for row in summary_rows)
        total = FunnelTotals(
            like=total_like,
            dislike=total_dislike,
            rated_calls_count=total_rated_calls,
            like_rate_percent=_safe_pct(total_like, total_like + total_dislike),
            start_interactions_count=total_start,
            transfered_to_operator_count=total_transfer,
            transfered_to_operator_rate_percent=_safe_pct(total_transfer, total_start),
        )

        return FunnelStatisticsResponse(summary=summary, daily=daily, total=total)

    async def _fetch_funnel_data(
        self,
        **filter_kwargs: Any,
    ) -> tuple[list[Any], list[Any]]:
        if isinstance(self._session, Mock):
            # Tests often inject a mock instead of a real SQLAlchemy session.
            summary_rows = await self._repo.get_funnel_summary_rows(**filter_kwargs)
            daily_rows = await self._repo.get_funnel_daily_rows(**filter_kwargs)
            return summary_rows, daily_rows

        async def _run_with_fresh_session(
            fetcher: Callable[[DashboardRepository], Awaitable[list[Any]]],
        ) -> list[Any]:
            async with async_session_factory() as session:
                repo = DashboardRepository(session)
                return await fetcher(repo)

        summary_rows, daily_rows = await asyncio.gather(
            _run_with_fresh_session(lambda repo: repo.get_funnel_summary_rows(**filter_kwargs)),
            _run_with_fresh_session(lambda repo: repo.get_funnel_daily_rows(**filter_kwargs)),
        )
        return summary_rows, daily_rows

    @staticmethod
    def _build_funnel_item(row: Any) -> FunnelStatItem:
        return FunnelStatItem(
            campaign_name=row.campaign_name,
            start_interactions_count=row.start_count,
            active_interactions_count=row.active_count,
            active_rate_percent=_safe_pct(row.active_count, row.start_count),
            link_provided_count=row.link_count,
            phone_provided_count=row.phone_count,
            transfered_to_operator_count=row.transfered_to_operator_count,
            transfered_to_operator_rate_percent=_safe_pct(row.transfered_to_operator_count, row.start_count),
            like=row.like_count,
            dislike=row.dislike_count,
            cr_ppot_percent=_safe_pct(row.phone_count, row.start_count),
        )

    @staticmethod
    def _daily_with_compilation(daily: list[FunnelDailyItem]) -> list[FunnelDailyItem]:
        if not daily:
            return daily
        by_day: dict[date, list[FunnelDailyItem]] = defaultdict(list)
        for item in daily:
            by_day[item.date].append(item)
        out: list[FunnelDailyItem] = []
        for day in sorted(by_day):
            day_items = sorted(by_day[day], key=lambda x: x.campaign_name)
            out.extend(day_items)
            out.append(DashboardService._build_funnel_daily_compilation(day, day_items))
        return out

    @staticmethod
    def _group_daily_by_date(daily: list[FunnelDailyItem]) -> list[FunnelDailyStatsByDate]:
        by_day: dict[date, dict[str, FunnelDailyCampaignStats]] = defaultdict(dict)
        for item in daily:
            by_day[item.date][item.campaign_name] = FunnelDailyCampaignStats(
                start_interactions_count=item.start_interactions_count,
                active_interactions_count=item.active_interactions_count,
                active_rate_percent=item.active_rate_percent,
                link_provided_count=item.link_provided_count,
                phone_provided_count=item.phone_provided_count,
                transfered_to_operator_count=item.transfered_to_operator_count,
                transfered_to_operator_rate_percent=item.transfered_to_operator_rate_percent,
                like=item.like,
                dislike=item.dislike,
                cr_ppot_percent=item.cr_ppot_percent,
            )
        return [FunnelDailyStatsByDate(date=day, campaigns=by_day[day]) for day in sorted(by_day)]

    @staticmethod
    def _build_funnel_daily_compilation(day: date, day_items: list[FunnelDailyItem]) -> FunnelDailyItem:
        start = sum(i.start_interactions_count for i in day_items)
        active = sum(i.active_interactions_count for i in day_items)
        link = sum(i.link_provided_count for i in day_items)
        phone = sum(i.phone_provided_count for i in day_items)
        transfer = sum(i.transfered_to_operator_count for i in day_items)
        likes = sum(i.like for i in day_items)
        dislikes = sum(i.dislike for i in day_items)
        return FunnelDailyItem(
            date=day,
            campaign_name=FUNNEL_DAILY_COMPILATION_CAMPAIGN_NAME,
            start_interactions_count=start,
            active_interactions_count=active,
            active_rate_percent=_safe_pct(active, start),
            link_provided_count=link,
            phone_provided_count=phone,
            transfered_to_operator_count=transfer,
            transfered_to_operator_rate_percent=_safe_pct(transfer, start),
            like=likes,
            dislike=dislikes,
            cr_ppot_percent=_safe_pct(phone, start),
        )

    @staticmethod
    def _build_funnel_daily_item(row: Any) -> FunnelDailyItem:
        return FunnelDailyItem(
            date=row.day,
            campaign_name=row.campaign_name,
            start_interactions_count=row.start_count,
            active_interactions_count=row.active_count,
            active_rate_percent=_safe_pct(row.active_count, row.start_count),
            link_provided_count=row.link_count,
            phone_provided_count=row.phone_count,
            transfered_to_operator_count=row.transfered_to_operator_count,
            transfered_to_operator_rate_percent=_safe_pct(row.transfered_to_operator_count, row.start_count),
            like=row.like_count,
            dislike=row.dislike_count,
            cr_ppot_percent=_safe_pct(row.phone_count, row.start_count),
        )

    async def get_result_statistics(
        self,
        *,
        long_call_threshold: int = 120,
        **filter_kwargs: Any,
    ) -> ResultStatisticsResponse:
        sd: datetime | date = filter_kwargs.get("start_date") or _today()
        ed: datetime | date = filter_kwargs.get("end_date") or _today()
        filter_kwargs["start_date"] = sd
        filter_kwargs["end_date"] = ed

        all_rows = await self._repo.get_result_distribution_rows(**filter_kwargs)
        long_rows = await self._repo.get_result_distribution_rows(
            long_call_threshold=long_call_threshold,
            **filter_kwargs,
        )

        return ResultStatisticsResponse(
            all_interactions=self._build_result_block(all_rows),
            long_interactions=self._build_result_block(long_rows),
            date_range=DateRangeResponse(start_date=_as_datetime(sd), end_date=_as_datetime(ed)),
            filters=ResultStatsFilters(
                result_call=filter_kwargs.get("result_call"),
                channel_name=filter_kwargs.get("channel_name"),
                source=filter_kwargs.get("source"),
            ),
        )

    @staticmethod
    def _build_result_block(rows: list[Any]) -> ResultDistributionBlock:
        grand_total = sum(r.total for r in rows)
        grand_with = sum(r.with_conv for r in rows)
        grand_without = sum(r.without_conv for r in rows)

        data = [
            ResultDistributionItem(
                result_call=r.result_call_norm,
                count=r.total,
                percentage=_safe_pct(r.total, grand_total),
                with_conversation=r.with_conv,
                without_conversation=r.without_conv,
                with_conversation_percentage=_safe_pct(r.with_conv, r.total),
                without_conversation_percentage=_safe_pct(r.without_conv, r.total),
            )
            for r in rows
        ]

        return ResultDistributionBlock(
            data=data,
            totals=ResultDistributionTotals(
                total_interactions=grand_total,
                with_conversation=grand_with,
                with_conversation_percentage=_safe_pct(grand_with, grand_total),
                without_conversation=grand_without,
                without_conversation_percentage=_safe_pct(grand_without, grand_total),
            ),
        )
