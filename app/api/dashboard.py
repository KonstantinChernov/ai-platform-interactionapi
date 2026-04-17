"""Dashboard statistics API endpoints."""

from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.api.deps import DbSession
from app.infra.db.models.enums import DialogType, EntityType, LanguageType, SourceType
from app.schemas.common import ErrorResponse
from app.schemas.dashboard import (
    CampaignStatisticsResponse,
    FunnelStatisticsResponse,
    ResultStatisticsResponse,
)
from app.services.dashboard import DashboardService

router = APIRouter(prefix="/interactions/dashboard", tags=["Dashboard Statistics"])


async def _get_dashboard_filter_params(
    project_id: UUID = Query(..., description="Project ID (required)"),
    start_date: datetime | None = Query(default=None, description="Filter by start_time >= start_date"),
    end_date: datetime | None = Query(default=None, description="Filter by start_time <= end_date"),
    source: SourceType | None = Query(default=None, description="Filter by source (ROBOT/OPERATOR)"),
    dialog_type: DialogType | None = Query(default=None, description="Filter by dialog type (RASA/LLM)"),
    channel_id: UUID | None = Query(default=None, description="Filter by channel ID"),
    phone_number: str | None = Query(
        default=None,
        max_length=50,
        description="Filter by phone number (partial freetext search, case-insensitive)",
    ),
    status: str | None = Query(default=None, max_length=50, description="Filter by status"),
    result_call: list[str] | None = Query(
        default=None, description="Filter by result_call (multi-select, exact match)"
    ),
    is_autoban: bool | None = Query(default=None, description="Filter by autoban flag (LLM only)"),
    is_autocensor: bool | None = Query(default=None, description="Filter by autocensor flag (LLM only)"),
    language: LanguageType | None = Query(default=None, description="Filter by language (RU/UZ)"),
    dialog_length: int | None = Query(default=None, ge=0, description="Filter by exact dialog_length value"),
    dialog_length_min: int | None = Query(
        default=None, ge=0, description="Filter by minimum dialog_length (phrase count)"
    ),
    dialog_length_max: int | None = Query(
        default=None, ge=0, description="Filter by maximum dialog_length (phrase count)"
    ),
    duration_min: int | None = Query(default=None, ge=0, description="Filter by minimum duration (seconds)"),
    duration_max: int | None = Query(default=None, ge=0, description="Filter by maximum duration (seconds)"),
    is_rag: bool | None = Query(default=None, description="Filter by RAG flag (LLM only)"),
    is_transfered_to_operator: bool | None = Query(default=None, description="Filter by transferred to operator flag"),
    channel_name: list[str] | None = Query(
        default=None,
        description="Filter by channel name (multi-select, exact match against channel.name)",
    ),
    tools_used: list[str] | None = Query(
        default=None,
        description="Filter by tools used (multi-select, interactions using ANY of the specified tools)",
    ),
    feedback: list[str] | None = Query(
        default=None,
        description="Filter by predefined feedback codes (multi-select)",
    ),
    feedback_other: bool = Query(
        default=False,
        description="When true, include rows where feedback is outside predefined options",
    ),
    message_content_search: str | None = Query(
        default=None, description="Search interactions by message content (case-insensitive partial match)"
    ),
    aiph_scenario_path: str | None = Query(
        default=None, max_length=500, description="Filter by scenario path (exact match)"
    ),
    hangup_reason: str | None = Query(
        default=None, max_length=100, description="Filter by hang up reason (User/Robot)"
    ),
    rating: str | None = Query(
        default=None,
        max_length=10,
        description="Filter by interaction.rating (interaction-level freetext, exact match; not message LIKE/DISLIKE)",
    ),
    tts_score: list[int] | None = Query(
        default=None, description="Filter by TTS score (multi-select: 1=Bad, 2=Okay, 3=Good)"
    ),
    asr_score: list[int] | None = Query(
        default=None, description="Filter by ASR score (multi-select: 1=Bad, 2=Okay, 3=Good)"
    ),
    script_score: list[int] | None = Query(
        default=None, description="Filter by Script score (multi-select: 1=Bad, 2=Okay, 3=Good)"
    ),
    ai_score: list[int] | None = Query(
        default=None, description="Filter by AI score (multi-select: 1=Bad, 2=Okay, 3=Good)"
    ),
    reviewer_id: UUID | None = Query(default=None, description="Filter by annotator/reviewer ID"),
    type: EntityType | None = Query(default=None, description="Filter by entity type (VOICE/CHAT)"),
    is_empty: bool = Query(
        default=False,
        description="When false (default), exclude empty dialogs. "
        "When true, return all interactions including empty ones.",
    ),
) -> dict[str, Any]:
    return {
        "project_id": project_id,
        "start_date": start_date,
        "end_date": end_date,
        "source": source,
        "dialog_type": dialog_type,
        "channel_id": channel_id,
        "phone_number": phone_number,
        "status": status,
        "result_call": result_call,
        "is_autoban": is_autoban,
        "is_autocensor": is_autocensor,
        "language": language,
        "dialog_length": dialog_length,
        "dialog_length_min": dialog_length_min,
        "dialog_length_max": dialog_length_max,
        "duration_min": duration_min,
        "duration_max": duration_max,
        "is_rag": is_rag,
        "is_transfered_to_operator": is_transfered_to_operator,
        "channel_name": channel_name,
        "tools_used": tools_used,
        "feedback": feedback,
        "feedback_other": feedback_other,
        "message_content_search": message_content_search,
        "aiph_scenario_path": aiph_scenario_path,
        "hangup_reason": hangup_reason,
        "rating": rating,
        "tts_score": tts_score,
        "asr_score": asr_score,
        "script_score": script_score,
        "ai_score": ai_score,
        "reviewer_id": reviewer_id,
        "type": type,
        "is_empty": is_empty,
    }


DashboardFilterParams = Annotated[dict[str, Any], Depends(_get_dashboard_filter_params)]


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
    filter_params: DashboardFilterParams,
    long_call_threshold: int = Query(
        default=120, ge=0, description="Duration threshold (seconds) for long interactions"
    ),
) -> CampaignStatisticsResponse:
    service = DashboardService(db)
    return await service.get_campaign_statistics(
        long_call_threshold=long_call_threshold,
        **filter_params,
    )


@router.get(
    "/funnel-statistics",
    response_model=FunnelStatisticsResponse,
    responses={
        200: {"description": "Funnel statistics", "model": FunnelStatisticsResponse},
        400: {"description": "Validation error", "model": ErrorResponse},
    },
    summary="Funnel Statistics",
    description="Campaign funnel metrics (start chats, active chats, link/phone provided, "
    "transfers to operator) with summary and daily breakdown.",
)
async def get_funnel_statistics(
    db: DbSession,
    filter_params: DashboardFilterParams,
) -> FunnelStatisticsResponse:
    service = DashboardService(db)
    return await service.get_funnel_statistics(**filter_params)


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
    filter_params: DashboardFilterParams,
    long_call_threshold: int = Query(
        default=120, ge=0, description="Duration threshold (seconds) for long interactions"
    ),
) -> ResultStatisticsResponse:
    service = DashboardService(db)
    return await service.get_result_statistics(
        long_call_threshold=long_call_threshold,
        **filter_params,
    )
