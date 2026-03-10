"""Project service layer for business logic."""

from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db.repositories.project import ProjectRepository
from app.schemas.project import ProjectCreate, ProjectListResponse, ProjectResponse, ProjectUpdate


class ProjectNotFoundError(Exception):
    """Raised when project is not found."""

    def __init__(self, project_id: UUID) -> None:
        self.project_id = project_id
        super().__init__(f"Project with id {project_id} not found")


class ProjectService:
    """Service layer for project operations."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._repo = ProjectRepository(session)

    @staticmethod
    def _is_collection_project(channels: "Any") -> bool:
        """Check if any channel name contains 'collection' (case-insensitive)."""
        if not channels:
            return False
        return any("collection" in getattr(ch, "name", "").lower() for ch in channels)

    def _to_response(self, project: "Any") -> ProjectResponse:
        """Convert ORM project to ProjectResponse with computed feature flags."""
        is_collection = self._is_collection_project(project.channels)
        resp = ProjectResponse.model_validate(project)
        resp.has_quality_control = is_collection
        resp.has_annotations = is_collection
        return resp

    async def get_project(self, project_id: UUID) -> ProjectResponse:
        """Get a project by ID."""
        project = await self._repo.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(project_id)
        return self._to_response(project)

    async def list_projects(self, offset: int = 0, limit: int = 20) -> ProjectListResponse:
        """Get paginated list of projects."""
        projects = await self._repo.get_list(offset=offset, limit=limit)
        total = await self._repo.get_total_count()
        return ProjectListResponse(
            items=[self._to_response(p) for p in projects],
            total=total,
            offset=offset,
            limit=limit,
        )

    async def get_raw_filters(self, project_id: UUID) -> list[dict[str, Any]] | None:
        """Return the raw JSONB filters for a project (including internal keys like ``source``)."""
        project = await self._repo.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(project_id)
        return project.filters

    async def create_project(self, data: ProjectCreate) -> ProjectResponse:
        """Create a new project."""
        from app.infra.db.models.project import Project

        project: Project = Project(
            name=data.name,
            description=data.description,
            archived=data.archived,
            parent_id=data.parent_id,
            crm=data.crm,
            dialog_type=data.dialog_type,
            filters=data.filters,
            response_columns=data.response_columns,
        )
        project = await self._repo.create(project)
        await self._session.commit()
        return self._to_response(project)

    async def update_project(self, project_id: UUID, data: ProjectUpdate) -> ProjectResponse:
        """Update an existing project."""
        project = await self._repo.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(project_id)

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(project, field, value)

        project = await self._repo.update(project)
        await self._session.commit()
        return self._to_response(project)

    async def delete_project(self, project_id: UUID) -> None:
        """Delete a project."""
        project = await self._repo.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError(project_id)
        await self._repo.delete(project)
        await self._session.commit()
