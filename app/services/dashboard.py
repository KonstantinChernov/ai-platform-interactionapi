"""Dashboard statistics service layer."""

from collections import defaultdict
from datetime import UTC, date, datetime
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db.models.enums import SourceType
from app.infra.db.repositories.dashboard import DashboardRepository
from app.schemas.dashboard import (
    CampaignStatisticsResponse,
    CampaignStatItem,
    CampaignStatsFilters,
    CampaignStatsTotals,
    DateRangeResponse,
    FunnelDailyItem,
    FunnelStatisticsResponse,
    FunnelStatItem,
    ResultDistributionBlock,
    ResultDistributionItem,
    ResultDistributionTotals,
    ResultStatEntry,
    ResultStatisticsResponse,
    ResultStatsFilters,
)


def _safe_pct(numerator: int, denominator: int) -> float:
    if denominator == 0:
        return 0.0
    return round(numerator / denominator * 100, 2)


def _today() -> date:
    return datetime.now(UTC).date()


class DashboardService:
    """Business logic for dashboard statistics endpoints."""

    def __init__(self, session: AsyncSession) -> None:
        self._repo = DashboardRepository(session)

    async def get_campaign_statistics(
        self,
        *,
        project_id: UUID,
        start_date: date | None = None,
        end_date: date | None = None,
        source: SourceType | None = None,
        channel_names: list[str] | None = None,
        long_call_threshold: int = 120,
    ) -> CampaignStatisticsResponse:
        sd = start_date or _today()
        ed = end_date or _today()

        rows = await self._repo.get_campaign_statistics_rows(
            project_id=project_id,
            start_date=sd,
            end_date=ed,
            source=source,
            channel_names=channel_names,
            long_call_threshold=long_call_threshold,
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
            date_range=DateRangeResponse(start_date=sd, end_date=ed),
            filters=CampaignStatsFilters(
                channel_name=channel_names,
                source=source,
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
        *,
        project_id: UUID,
        start_date: date | None = None,
        end_date: date | None = None,
        source: SourceType | None = None,
    ) -> FunnelStatisticsResponse:
        sd = start_date or _today()
        ed = end_date or _today()

        summary_rows, daily_rows = await self._fetch_funnel_data(
            project_id=project_id, start_date=sd, end_date=ed, source=source
        )

        summary = [self._build_funnel_item(r) for r in summary_rows]
        daily = [self._build_funnel_daily_item(r) for r in daily_rows]

        return FunnelStatisticsResponse(summary=summary, daily=daily)

    async def _fetch_funnel_data(
        self,
        *,
        project_id: UUID,
        start_date: date,
        end_date: date,
        source: SourceType | None,
    ) -> tuple[list[Any], list[Any]]:
        summary_rows = await self._repo.get_funnel_summary_rows(
            project_id=project_id,
            start_date=start_date,
            end_date=end_date,
            source=source,
        )
        daily_rows = await self._repo.get_funnel_daily_rows(
            project_id=project_id,
            start_date=start_date,
            end_date=end_date,
            source=source,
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
            cr_ppot_percent=_safe_pct(row.phone_count, row.start_count),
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
            cr_ppot_percent=_safe_pct(row.phone_count, row.start_count),
        )

    async def get_result_statistics(
        self,
        *,
        project_id: UUID,
        start_date: date | None = None,
        end_date: date | None = None,
        source: SourceType | None = None,
        result_call_filter: str | None = None,
        channel_name: str | None = None,
        long_call_threshold: int = 120,
    ) -> ResultStatisticsResponse:
        sd = start_date or _today()
        ed = end_date or _today()

        all_rows = await self._repo.get_result_distribution_rows(
            project_id=project_id,
            start_date=sd,
            end_date=ed,
            source=source,
            result_call_filter=result_call_filter,
            channel_name=channel_name,
        )
        long_rows = await self._repo.get_result_distribution_rows(
            project_id=project_id,
            start_date=sd,
            end_date=ed,
            source=source,
            result_call_filter=result_call_filter,
            channel_name=channel_name,
            long_call_threshold=long_call_threshold,
        )

        return ResultStatisticsResponse(
            all_interactions=self._build_result_block(all_rows),
            long_interactions=self._build_result_block(long_rows),
            date_range=DateRangeResponse(start_date=sd, end_date=ed),
            filters=ResultStatsFilters(
                result_call=result_call_filter,
                channel_name=channel_name,
                source=source,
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
