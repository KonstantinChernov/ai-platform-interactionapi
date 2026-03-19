"""Dashboard statistics API endpoints."""

from datetime import date
from uuid import UUID

from fastapi import APIRouter, Query

from app.api.deps import DbSession
from app.infra.db.models.enums import SourceType
from app.schemas.common import ErrorResponse
from app.schemas.dashboard import (
    CampaignStatisticsResponse,
    FunnelStatisticsResponse,
    ResultStatisticsResponse,
)
from app.services.dashboard import DashboardService

router = APIRouter(prefix="/interactions/dashboard", tags=["Dashboard Statistics"])


@router.get(
    "/campaign-statistics",
    response_model=CampaignStatisticsResponse,
    responses={
        200: {"description": "Campaign statistics", "model": CampaignStatisticsResponse},
        400: {"description": "Validation error", "model": ErrorResponse},
    },
    summary="Campaign Statistics",
    description="Marketing campaign interaction statistics grouped by channel name, "
    "with result breakdown and long-interaction analysis.",
)
async def get_campaign_statistics(
    db: DbSession,
    project_id: UUID = Query(..., description="Project ID (required)"),
    start_date: date | None = Query(default=None, description="Start date (default: today)"),
    end_date: date | None = Query(default=None, description="End date (default: today)"),
    source: SourceType | None = Query(default=None, description="Filter by source (ROBOT/OPERATOR)"),
    channel_name: list[str] | None = Query(default=None, description="Filter by channel/campaign name(s)"),
    long_call_threshold: int = Query(
        default=120, ge=0, description="Duration threshold (seconds) for long interactions"
    ),
) -> CampaignStatisticsResponse:
    service = DashboardService(db)
    return await service.get_campaign_statistics(
        project_id=project_id,
        start_date=start_date,
        end_date=end_date,
        source=source,
        channel_names=channel_name,
        long_call_threshold=long_call_threshold,
    )


@router.get(
    "/funnel-statistics",
    response_model=FunnelStatisticsResponse,
    responses={
        200: {"description": "Funnel statistics", "model": FunnelStatisticsResponse},
        400: {"description": "Validation error", "model": ErrorResponse},
    },
    summary="Funnel Statistics",
    description="Campaign funnel metrics (start chats, active chats, link/phone provided) "
    "with summary and daily breakdown.",
)
async def get_funnel_statistics(
    db: DbSession,
    project_id: UUID = Query(..., description="Project ID (required)"),
    start_date: date | None = Query(default=None, description="Start date (default: today)"),
    end_date: date | None = Query(default=None, description="End date (default: today)"),
    source: SourceType | None = Query(default=None, description="Filter by source (ROBOT/OPERATOR)"),
) -> FunnelStatisticsResponse:
    service = DashboardService(db)
    return await service.get_funnel_statistics(
        project_id=project_id,
        start_date=start_date,
        end_date=end_date,
        source=source,
    )


@router.get(
    "/result-statistics",
    response_model=ResultStatisticsResponse,
    responses={
        200: {"description": "Result statistics", "model": ResultStatisticsResponse},
        400: {"description": "Validation error", "model": ErrorResponse},
    },
    summary="Result Statistics",
    description="Interaction result distribution with conversation presence breakdown " "and long-interaction variant.",
)
async def get_result_statistics(
    db: DbSession,
    project_id: UUID = Query(..., description="Project ID (required)"),
    start_date: date | None = Query(default=None, description="Start date (default: today)"),
    end_date: date | None = Query(default=None, description="End date (default: today)"),
    source: SourceType | None = Query(default=None, description="Filter by source (ROBOT/OPERATOR)"),
    result_call: str | None = Query(
        default=None,
        description='Filter to specific result_call value (special: "no_result" matches NULL/empty)',
    ),
    channel_name: str | None = Query(default=None, description="Filter by campaign/channel name"),
    long_call_threshold: int = Query(
        default=120, ge=0, description="Duration threshold (seconds) for long interactions"
    ),
) -> ResultStatisticsResponse:
    service = DashboardService(db)
    return await service.get_result_statistics(
        project_id=project_id,
        start_date=start_date,
        end_date=end_date,
        source=source,
        result_call_filter=result_call,
        channel_name=channel_name,
        long_call_threshold=long_call_threshold,
    )
