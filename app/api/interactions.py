"""Interactions API endpoints for RASA and LLM interactions."""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query

from app.api.deps import DbSession
from app.infra.db.models.enums import SourceType
from app.schemas.common import ErrorResponse
from app.schemas.interaction import (
    InteractionListResponse,
    LlmInteractionDetailResponse,
    RasaInteractionDetailResponse,
)
from app.services.interaction import InteractionNotFoundError, InteractionService

router = APIRouter(prefix="/interactions", tags=["Interactions"])


# ==================== RASA Interactions ====================


@router.get(
    "/rasa",
    response_model=InteractionListResponse,
    responses={
        200: {"description": "List of RASA interactions", "model": InteractionListResponse},
        400: {"description": "Validation error", "model": ErrorResponse},
    },
    summary="List RASA Interactions",
    description="Get paginated list of RASA interactions with optional filters.",
)
async def list_rasa_interactions(
    db: DbSession,
    offset: int = Query(default=0, ge=0, description="Number of items to skip"),
    limit: int = Query(default=20, ge=1, le=100, description="Maximum number of items to return"),
    project_id: UUID | None = Query(default=None, description="Filter by project ID"),
    channel_id: UUID | None = Query(default=None, description="Filter by channel ID"),
    start_date: datetime | None = Query(default=None, description="Filter by start_time >= start_date"),
    end_date: datetime | None = Query(default=None, description="Filter by start_time <= end_date"),
    phone_number: str | None = Query(default=None, max_length=50, description="Filter by phone number (exact match)"),
    status: str | None = Query(default=None, max_length=50, description="Filter by status"),
    source: SourceType | None = Query(default=None, description="Filter by source (ROBOT/OPERATOR)"),
    result_call: str | None = Query(default=None, description="Filter by result_call (partial match)"),
) -> InteractionListResponse:
    """Get paginated list of RASA interactions."""
    service = InteractionService(db)
    return await service.list_rasa_interactions(
        offset=offset,
        limit=limit,
        project_id=project_id,
        channel_id=channel_id,
        start_date=start_date,
        end_date=end_date,
        phone_number=phone_number,
        status=status,
        source=source,
        result_call=result_call,
    )


@router.get(
    "/rasa/{interaction_id}",
    response_model=RasaInteractionDetailResponse,
    responses={
        200: {"description": "RASA interaction details", "model": RasaInteractionDetailResponse},
        400: {"description": "Validation error", "model": ErrorResponse},
        401: {"description": "Unauthorized", "model": ErrorResponse},
        404: {"description": "Interaction not found", "model": ErrorResponse},
    },
    summary="Get RASA Interaction",
    description="Get a single RASA interaction by ID with full details including messages and metadata.",
)
async def get_rasa_interaction(
    db: DbSession,
    interaction_id: UUID,
) -> RasaInteractionDetailResponse:
    """Get RASA interaction by ID with full details."""
    service = InteractionService(db)
    try:
        return await service.get_rasa_interaction(interaction_id)
    except InteractionNotFoundError as e:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": str(e)},
        ) from e


# ==================== LLM Interactions ====================


@router.get(
    "/llm",
    response_model=InteractionListResponse,
    responses={
        200: {"description": "List of LLM interactions", "model": InteractionListResponse},
        400: {"description": "Validation error", "model": ErrorResponse},
    },
    summary="List LLM Interactions",
    description="Get paginated list of LLM interactions with optional filters.",
)
async def list_llm_interactions(
    db: DbSession,
    offset: int = Query(default=0, ge=0, description="Number of items to skip"),
    limit: int = Query(default=20, ge=1, le=100, description="Maximum number of items to return"),
    project_id: UUID | None = Query(default=None, description="Filter by project ID"),
    channel_id: UUID | None = Query(default=None, description="Filter by channel ID"),
    start_date: datetime | None = Query(default=None, description="Filter by start_time >= start_date"),
    end_date: datetime | None = Query(default=None, description="Filter by start_time <= end_date"),
    phone_number: str | None = Query(default=None, max_length=50, description="Filter by phone number (exact match)"),
    status: str | None = Query(default=None, max_length=50, description="Filter by status"),
    source: SourceType | None = Query(default=None, description="Filter by source (ROBOT/OPERATOR)"),
    result_call: str | None = Query(default=None, description="Filter by result_call (partial match)"),
    is_autoban: bool | None = Query(default=None, description="Filter by autoban flag"),
    is_autocensor: bool | None = Query(default=None, description="Filter by autocensor flag"),
) -> InteractionListResponse:
    """Get paginated list of LLM interactions."""
    service = InteractionService(db)
    return await service.list_llm_interactions(
        offset=offset,
        limit=limit,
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
    )


@router.get(
    "/llm/{interaction_id}",
    response_model=LlmInteractionDetailResponse,
    responses={
        200: {"description": "LLM interaction details", "model": LlmInteractionDetailResponse},
        400: {"description": "Validation error", "model": ErrorResponse},
        401: {"description": "Unauthorized", "model": ErrorResponse},
        404: {"description": "Interaction not found", "model": ErrorResponse},
    },
    summary="Get LLM Interaction",
    description="Get a single LLM interaction by ID with full details including messages and metadata.",
)
async def get_llm_interaction(
    db: DbSession,
    interaction_id: UUID,
) -> LlmInteractionDetailResponse:
    """Get LLM interaction by ID with full details."""
    service = InteractionService(db)
    try:
        return await service.get_llm_interaction(interaction_id)
    except InteractionNotFoundError as e:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": str(e)},
        ) from e
