"""Quality control API endpoints for interaction quality control records."""

from uuid import UUID

from fastapi import APIRouter, HTTPException

from app.api.deps import DbSession
from app.schemas.common import ErrorResponse
from app.schemas.interaction import QualityControlResponse
from app.schemas.quality_control import QualityControlCreateRequest, QualityControlUpdateRequest
from app.services.quality_control import (
    InteractionNotFoundError,
    QualityControlNotFoundError,
    QualityControlService,
)

router = APIRouter(prefix="/interactions/{interaction_id}/quality-control", tags=["Quality Control"])


@router.post(
    "",
    response_model=QualityControlResponse,
    status_code=201,
    responses={
        201: {"description": "Quality control record created", "model": QualityControlResponse},
        400: {"description": "Validation error", "model": ErrorResponse},
        404: {"description": "Interaction not found", "model": ErrorResponse},
        500: {"description": "Internal server error", "model": ErrorResponse},
    },
    summary="Create Quality Control Record",
    description="Create a new quality control record for a specific interaction.",
)
async def create_quality_control(
    db: DbSession,
    interaction_id: UUID,
    body: QualityControlCreateRequest,
) -> QualityControlResponse:
    """Create a new quality control record for an interaction."""
    service = QualityControlService(db)
    try:
        return await service.create_quality_control(interaction_id, body)
    except InteractionNotFoundError as e:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": str(e)},
        ) from e


@router.put(
    "/{qc_id}",
    response_model=QualityControlResponse,
    responses={
        200: {"description": "Quality control record updated", "model": QualityControlResponse},
        400: {"description": "Validation error", "model": ErrorResponse},
        404: {"description": "Interaction or quality control record not found", "model": ErrorResponse},
        500: {"description": "Internal server error", "model": ErrorResponse},
    },
    summary="Update Quality Control Record",
    description="Update an existing quality control record identified by qc_id for a specific interaction.",
)
async def update_quality_control(
    db: DbSession,
    interaction_id: UUID,
    qc_id: int,
    body: QualityControlUpdateRequest,
) -> QualityControlResponse:
    """Update an existing quality control record."""
    service = QualityControlService(db)
    try:
        return await service.update_quality_control(interaction_id, qc_id, body)
    except InteractionNotFoundError as e:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": str(e)},
        ) from e
    except QualityControlNotFoundError as e:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": str(e)},
        ) from e


@router.delete(
    "/{qc_id}",
    status_code=204,
    responses={
        204: {"description": "Quality control record deleted"},
        400: {"description": "Validation error", "model": ErrorResponse},
        404: {"description": "Interaction or quality control record not found", "model": ErrorResponse},
        500: {"description": "Internal server error", "model": ErrorResponse},
    },
    summary="Delete Quality Control Record",
    description="Delete a specific quality control record identified by qc_id for a specific interaction.",
)
async def delete_quality_control(
    db: DbSession,
    interaction_id: UUID,
    qc_id: int,
) -> None:
    """Delete a quality control record."""
    service = QualityControlService(db)
    try:
        await service.delete_quality_control(interaction_id, qc_id)
    except InteractionNotFoundError as e:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": str(e)},
        ) from e
    except QualityControlNotFoundError as e:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": str(e)},
        ) from e
