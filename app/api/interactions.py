"""Interactions API endpoints for RASA and LLM interactions."""

from datetime import datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query

from app.api.deps import DbSession
from app.infra.db.models.enums import DialogType, EntityType, LanguageType, SourceType
from app.schemas.common import ErrorResponse
from app.schemas.interaction import InteractionDetailResponse, InteractionListResponse
from app.services.interaction import InteractionNotFoundError, InteractionService

router = APIRouter(prefix="/interactions", tags=["Interactions"])


def _build_filter_kwargs(
    *,
    dialog_type: DialogType | None,
    project_id: UUID | None,
    channel_id: UUID | None,
    start_date: datetime | None,
    end_date: datetime | None,
    phone_number: str | None,
    status: str | None,
    source: SourceType | None,
    result_call: list[str] | None,
    is_autoban: bool | None,
    is_autocensor: bool | None,
    language: LanguageType | None,
    dialog_length: int | None,
    dialog_length_min: int | None,
    dialog_length_max: int | None,
    duration_min: int | None,
    duration_max: int | None,
    is_rag: bool | None,
    is_transfered_to_operator: bool | None,
    channel_name: list[str] | None,
    tools_used: list[str] | None,
    feedback: list[str] | None,
    feedback_other: bool,
    message_content_search: str | None,
    aiph_scenario_path: str | None,
    hangup_reason: str | None,
    rating: str | None,
    tts_score: list[int] | None,
    asr_score: list[int] | None,
    script_score: list[int] | None,
    ai_score: list[int] | None,
    reviewer_id: UUID | None,
    type: EntityType | None,
    is_empty: bool,
) -> dict[str, Any]:
    return {
        "dialog_type": dialog_type,
        "project_id": project_id,
        "channel_id": channel_id,
        "start_date": start_date,
        "end_date": end_date,
        "phone_number": phone_number,
        "status": status,
        "source": source,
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


@router.get(
    "",
    response_model=InteractionListResponse,
    responses={
        200: {"description": "List of interactions", "model": InteractionListResponse},
        400: {"description": "Validation error", "model": ErrorResponse},
        401: {"description": "Unauthorized", "model": ErrorResponse},
    },
    summary="List Interactions",
    description="Get paginated list of all interactions (RASA + LLM) with optional filters. "
    "The response always includes the full InteractionShortResponse schema and "
    "a filter field with available filter option values.",
)
async def list_interactions(
    db: DbSession,
    offset: int = Query(default=0, ge=0, description="Number of items to skip"),
    limit: int = Query(default=20, ge=1, le=100, description="Maximum number of items to return"),
    project_id: UUID | None = Query(default=None, description="Filter by project ID"),
    dialog_type: DialogType | None = Query(default=None, description="Filter by dialog type (RASA/LLM)"),
    channel_id: UUID | None = Query(default=None, description="Filter by channel ID"),
    start_date: datetime | None = Query(default=None, description="Filter by start_time >= start_date"),
    end_date: datetime | None = Query(default=None, description="Filter by start_time <= end_date"),
    phone_number: str | None = Query(
        default=None,
        max_length=50,
        description="Filter by phone number (partial freetext search, case-insensitive)",
    ),
    status: str | None = Query(default=None, max_length=50, description="Filter by status"),
    source: SourceType | None = Query(default=None, description="Filter by source (ROBOT/OPERATOR)"),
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
        description="Filter by predefined feedback codes (multi-select, e.g. normal.1); matches ru/uz text per code",
    ),
    feedback_other: bool = Query(
        default=False,
        description="When true, include rows where feedback is outside predefined options (OR with code filter)",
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
        description="When false (default), exclude empty dialogs (is_empty=false and dialog_length!=0). "
        "When true, return all interactions including empty ones.",
    ),
) -> InteractionListResponse:
    """Get paginated list of all interactions."""
    service = InteractionService(db)
    return await service.list_interactions(
        offset=offset,
        limit=limit,
        dialog_type=dialog_type,
        project_id=project_id,
        channel_id=channel_id,
        start_date=start_date,
        end_date=end_date,
        phone_number=phone_number,
        status=status,
        source=source,
        result_call=result_call,
        is_autoban=is_autoban,
        is_autocensor=is_autocensor,
        language=language,
        dialog_length=dialog_length,
        dialog_length_min=dialog_length_min,
        dialog_length_max=dialog_length_max,
        duration_min=duration_min,
        duration_max=duration_max,
        is_rag=is_rag,
        is_transfered_to_operator=is_transfered_to_operator,
        channel_name=channel_name,
        tools_used=tools_used,
        feedback=feedback,
        feedback_other=feedback_other,
        message_content_search=message_content_search,
        aiph_scenario_path=aiph_scenario_path,
        hangup_reason=hangup_reason,
        rating=rating,
        tts_score=tts_score,
        asr_score=asr_score,
        script_score=script_score,
        ai_score=ai_score,
        reviewer_id=reviewer_id,
        type=type,
        is_empty=is_empty,
    )


@router.get(
    "/filter-options",
    responses={
        200: {"description": "Available filter option values"},
        400: {"description": "Validation error", "model": ErrorResponse},
    },
    summary="Get Filter Options",
    description="Return available filter-option values scoped by the same filters as the list endpoint. "
    "The `feedback` key lists predefined options from `feedback_options` (code, ru, uz). "
    "This is a standalone endpoint so the frontend can load filters independently "
    "of the interaction list.",
)
async def get_filter_options(
    db: DbSession,
    project_id: UUID | None = Query(default=None, description="Filter by project ID"),
    dialog_type: DialogType | None = Query(default=None, description="Filter by dialog type (RASA/LLM)"),
    channel_id: UUID | None = Query(default=None, description="Filter by channel ID"),
    start_date: datetime | None = Query(default=None, description="Filter by start_time >= start_date"),
    end_date: datetime | None = Query(default=None, description="Filter by start_time <= end_date"),
    phone_number: str | None = Query(default=None, max_length=50, description="Filter by phone number"),
    status: str | None = Query(default=None, max_length=50, description="Filter by status"),
    source: SourceType | None = Query(default=None, description="Filter by source"),
    result_call: list[str] | None = Query(default=None, description="Filter by result_call"),
    is_autoban: bool | None = Query(default=None, description="Filter by autoban flag"),
    is_autocensor: bool | None = Query(default=None, description="Filter by autocensor flag"),
    language: LanguageType | None = Query(default=None, description="Filter by language"),
    dialog_length: int | None = Query(default=None, ge=0, description="Filter by exact dialog_length"),
    dialog_length_min: int | None = Query(default=None, ge=0, description="Filter by min dialog_length"),
    dialog_length_max: int | None = Query(default=None, ge=0, description="Filter by max dialog_length"),
    duration_min: int | None = Query(default=None, ge=0, description="Filter by min duration (seconds)"),
    duration_max: int | None = Query(default=None, ge=0, description="Filter by max duration (seconds)"),
    is_rag: bool | None = Query(default=None, description="Filter by RAG flag"),
    is_transfered_to_operator: bool | None = Query(default=None, description="Filter by transferred flag"),
    channel_name: list[str] | None = Query(default=None, description="Filter by channel name"),
    tools_used: list[str] | None = Query(default=None, description="Filter by tools used"),
    feedback: list[str] | None = Query(default=None, description="Filter by feedback codes"),
    feedback_other: bool = Query(default=False, description="Filter by feedback outside predefined labels"),
    message_content_search: str | None = Query(default=None, description="Search by message content"),
    aiph_scenario_path: str | None = Query(default=None, max_length=500, description="Filter by scenario path"),
    hangup_reason: str | None = Query(default=None, max_length=100, description="Filter by hangup reason"),
    rating: str | None = Query(
        default=None,
        max_length=10,
        description="Filter by interaction.rating (interaction-level freetext, exact match; not message LIKE/DISLIKE)",
    ),
    tts_score: list[int] | None = Query(default=None, description="Filter by TTS score"),
    asr_score: list[int] | None = Query(default=None, description="Filter by ASR score"),
    script_score: list[int] | None = Query(default=None, description="Filter by Script score"),
    ai_score: list[int] | None = Query(default=None, description="Filter by AI score"),
    reviewer_id: UUID | None = Query(default=None, description="Filter by reviewer ID"),
    type: EntityType | None = Query(default=None, description="Filter by entity type (VOICE/CHAT)"),
    is_empty: bool = Query(default=False, description="Include empty dialogs"),
) -> dict[str, Any]:
    """Return available filter option values, scoped by all active filters."""
    service = InteractionService(db)
    kwargs = _build_filter_kwargs(
        dialog_type=dialog_type,
        project_id=project_id,
        channel_id=channel_id,
        start_date=start_date,
        end_date=end_date,
        phone_number=phone_number,
        status=status,
        source=source,
        result_call=result_call,
        is_autoban=is_autoban,
        is_autocensor=is_autocensor,
        language=language,
        dialog_length=dialog_length,
        dialog_length_min=dialog_length_min,
        dialog_length_max=dialog_length_max,
        duration_min=duration_min,
        duration_max=duration_max,
        is_rag=is_rag,
        is_transfered_to_operator=is_transfered_to_operator,
        channel_name=channel_name,
        tools_used=tools_used,
        feedback=feedback,
        feedback_other=feedback_other,
        message_content_search=message_content_search,
        aiph_scenario_path=aiph_scenario_path,
        hangup_reason=hangup_reason,
        rating=rating,
        tts_score=tts_score,
        asr_score=asr_score,
        script_score=script_score,
        ai_score=ai_score,
        reviewer_id=reviewer_id,
        type=type,
        is_empty=is_empty,
    )
    return await service.get_filter_options(**kwargs)


@router.get(
    "/{interaction_id}",
    response_model=InteractionDetailResponse,
    responses={
        200: {"description": "Interaction details", "model": InteractionDetailResponse},
        400: {"description": "Validation error", "model": ErrorResponse},
        401: {"description": "Unauthorized", "model": ErrorResponse},
        404: {"description": "Interaction not found", "model": ErrorResponse},
    },
    summary="Get Interaction",
    description="Get a single interaction by ID with full details. Metas (rasa_meta, llm_meta, deltam_meta, genesys_meta) are loaded based on project.dialog_type and project.crm.",
)
async def get_interaction(
    db: DbSession,
    interaction_id: UUID,
) -> InteractionDetailResponse:
    """Get interaction by ID with full details."""
    service = InteractionService(db)
    try:
        return await service.get_interaction(interaction_id)
    except InteractionNotFoundError as e:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": str(e)},
        ) from e
