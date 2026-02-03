"""Project API endpoints."""

from uuid import UUID

from fastapi import APIRouter, HTTPException, Query

from app.api.deps import DbSession
from app.schemas.common import ErrorResponse
from app.schemas.project import ProjectCreate, ProjectListResponse, ProjectResponse, ProjectUpdate
from app.services.project import ProjectNotFoundError, ProjectService

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.get(
    "/",
    response_model=ProjectListResponse,
    responses={
        200: {"description": "List of projects", "model": ProjectListResponse},
        400: {"description": "Validation error", "model": ErrorResponse},
    },
    summary="List Projects",
    description="Get paginated list of all projects.",
)
async def list_projects(
    db: DbSession,
    offset: int = Query(default=0, ge=0, description="Number of items to skip"),
    limit: int = Query(default=20, ge=1, le=100, description="Maximum number of items to return"),
) -> ProjectListResponse:
    """Get paginated list of projects."""
    service = ProjectService(db)
    return await service.list_projects(offset=offset, limit=limit)


@router.get(
    "/{project_id}",
    response_model=ProjectResponse,
    responses={
        200: {"description": "Project details", "model": ProjectResponse},
        404: {"description": "Project not found", "model": ErrorResponse},
    },
    summary="Get Project",
    description="Get a single project by ID.",
)
async def get_project(
    db: DbSession,
    project_id: UUID,
) -> ProjectResponse:
    """Get project by ID."""
    service = ProjectService(db)
    try:
        return await service.get_project(project_id)
    except ProjectNotFoundError as e:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": str(e)},
        ) from e


@router.post(
    "/",
    response_model=ProjectResponse,
    status_code=201,
    responses={
        201: {"description": "Project created", "model": ProjectResponse},
        400: {"description": "Validation error", "model": ErrorResponse},
    },
    summary="Create Project",
    description="Create a new project.",
)
async def create_project(
    db: DbSession,
    data: ProjectCreate,
) -> ProjectResponse:
    """Create a new project."""
    service = ProjectService(db)
    return await service.create_project(data)


@router.put(
    "/{project_id}",
    response_model=ProjectResponse,
    responses={
        200: {"description": "Project updated", "model": ProjectResponse},
        400: {"description": "Validation error", "model": ErrorResponse},
        404: {"description": "Project not found", "model": ErrorResponse},
    },
    summary="Update Project",
    description="Update an existing project.",
)
async def update_project(
    db: DbSession,
    project_id: UUID,
    data: ProjectUpdate,
) -> ProjectResponse:
    """Update a project."""
    service = ProjectService(db)
    try:
        return await service.update_project(project_id, data)
    except ProjectNotFoundError as e:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": str(e)},
        ) from e


@router.delete(
    "/{project_id}",
    status_code=204,
    responses={
        204: {"description": "Project deleted"},
        404: {"description": "Project not found", "model": ErrorResponse},
    },
    summary="Delete Project",
    description="Delete a project by ID.",
)
async def delete_project(
    db: DbSession,
    project_id: UUID,
) -> None:
    """Delete a project."""
    service = ProjectService(db)
    try:
        await service.delete_project(project_id)
    except ProjectNotFoundError as e:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": str(e)},
        ) from e
