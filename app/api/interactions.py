"""Interactions API endpoints for RASA and LLM interactions."""

from datetime import datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import JSONResponse

from app.api.deps import DbSession
from app.infra.db.models.enums import DialogType, LanguageType, SourceType
from app.schemas.common import ErrorResponse
from app.schemas.interaction import InteractionDetailResponse, InteractionListResponse
from app.services.interaction import InteractionNotFoundError, InteractionService
from app.services.project import ProjectNotFoundError, ProjectService

router = APIRouter(prefix="/interactions", tags=["Interactions"])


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
    "When project_id is provided, the response fields are trimmed based on "
    "the project's response_columns setting.",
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
    phone_number: str | None = Query(default=None, max_length=50, description="Filter by phone number (exact match)"),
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
    is_rag: bool | None = Query(default=None, description="Filter by RAG flag (LLM only)"),
    is_transfered_to_operator: bool | None = Query(default=None, description="Filter by transferred to operator flag"),
    message_content_search: str | None = Query(
        default=None, description="Search interactions by message content (case-insensitive partial match)"
    ),
    aiph_scenario_path: str | None = Query(
        default=None, max_length=500, description="Filter by scenario path (exact match)"
    ),
    hangup_reason: str | None = Query(
        default=None, max_length=100, description="Filter by hang up reason (User/Robot)"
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
    is_empty: bool = Query(
        default=False,
        description="When false (default), exclude empty dialogs (is_empty=false and dialog_length!=0). "
        "When true, return all interactions including empty ones.",
    ),
) -> InteractionListResponse | Any:
    """Get paginated list of all interactions."""
    service = InteractionService(db)
    result = await service.list_interactions(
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
        is_rag=is_rag,
        is_transfered_to_operator=is_transfered_to_operator,
        message_content_search=message_content_search,
        aiph_scenario_path=aiph_scenario_path,
        hangup_reason=hangup_reason,
        tts_score=tts_score,
        asr_score=asr_score,
        script_score=script_score,
        ai_score=ai_score,
        reviewer_id=reviewer_id,
        is_empty=is_empty,
    )

    if project_id is not None:
        try:
            project = await ProjectService(db).get_project(project_id)
            filter_options = None
            if project.filters:
                raw_filters = await ProjectService(db).get_raw_filters(project_id)
                if raw_filters:
                    filter_options = await service.get_filter_options(project_id, raw_filters)

            if project.response_columns:
                trimmed_items = service.trim_items(result.items, project.response_columns)
                return JSONResponse(
                    content={
                        "items": trimmed_items,
                        "total": result.total,
                        "offset": result.offset,
                        "limit": result.limit,
                        "filter": filter_options,
                    }
                )
            if filter_options is not None:
                result.filter = filter_options
        except ProjectNotFoundError:
            pass

    return result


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
