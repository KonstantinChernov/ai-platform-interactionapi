"""Channel API endpoints."""

from uuid import UUID

from fastapi import APIRouter, HTTPException, Query

from app.api.deps import DbSession
from app.schemas.channel import ChannelCreate, ChannelListResponse, ChannelResponse, ChannelUpdate
from app.schemas.common import ErrorResponse
from app.services.channel import ChannelNotFoundError, ChannelService, ProjectNotFoundForChannelError

router = APIRouter(prefix="/channels", tags=["Channels"])


@router.get(
    "/",
    response_model=ChannelListResponse,
    responses={
        200: {"description": "List of channels", "model": ChannelListResponse},
        400: {"description": "Validation error", "model": ErrorResponse},
    },
    summary="List Channels",
    description="Get paginated list of channels, optionally filtered by project ID.",
)
async def list_channels(
    db: DbSession,
    offset: int = Query(default=0, ge=0, description="Number of items to skip"),
    limit: int = Query(default=20, ge=1, le=100, description="Maximum number of items to return"),
    project_id: UUID | None = Query(default=None, description="Filter by project ID"),
) -> ChannelListResponse:
    """Get paginated list of channels."""
    service = ChannelService(db)
    return await service.list_channels(offset=offset, limit=limit, project_id=project_id)


@router.get(
    "/{channel_id}",
    response_model=ChannelResponse,
    responses={
        200: {"description": "Channel details", "model": ChannelResponse},
        404: {"description": "Channel not found", "model": ErrorResponse},
    },
    summary="Get Channel",
    description="Get a single channel by ID.",
)
async def get_channel(
    db: DbSession,
    channel_id: UUID,
) -> ChannelResponse:
    """Get channel by ID."""
    service = ChannelService(db)
    try:
        return await service.get_channel(channel_id)
    except ChannelNotFoundError as e:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": str(e)},
        ) from e


@router.post(
    "/",
    response_model=ChannelResponse,
    status_code=201,
    responses={
        201: {"description": "Channel created", "model": ChannelResponse},
        400: {"description": "Validation error", "model": ErrorResponse},
        404: {"description": "Project not found", "model": ErrorResponse},
    },
    summary="Create Channel",
    description="Create a new channel.",
)
async def create_channel(
    db: DbSession,
    data: ChannelCreate,
) -> ChannelResponse:
    """Create a new channel."""
    service = ChannelService(db)
    try:
        return await service.create_channel(data)
    except ProjectNotFoundForChannelError as e:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": str(e)},
        ) from e


@router.put(
    "/{channel_id}",
    response_model=ChannelResponse,
    responses={
        200: {"description": "Channel updated", "model": ChannelResponse},
        400: {"description": "Validation error", "model": ErrorResponse},
        404: {"description": "Channel or project not found", "model": ErrorResponse},
    },
    summary="Update Channel",
    description="Update an existing channel.",
)
async def update_channel(
    db: DbSession,
    channel_id: UUID,
    data: ChannelUpdate,
) -> ChannelResponse:
    """Update a channel."""
    service = ChannelService(db)
    try:
        return await service.update_channel(channel_id, data)
    except ChannelNotFoundError as e:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": str(e)},
        ) from e
    except ProjectNotFoundForChannelError as e:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": str(e)},
        ) from e


@router.delete(
    "/{channel_id}",
    status_code=204,
    responses={
        204: {"description": "Channel deleted"},
        404: {"description": "Channel not found", "model": ErrorResponse},
    },
    summary="Delete Channel",
    description="Delete a channel by ID.",
)
async def delete_channel(
    db: DbSession,
    channel_id: UUID,
) -> None:
    """Delete a channel."""
    service = ChannelService(db)
    try:
        await service.delete_channel(channel_id)
    except ChannelNotFoundError as e:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": str(e)},
        ) from e
