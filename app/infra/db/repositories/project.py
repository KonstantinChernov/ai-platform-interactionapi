"""Project repository for database operations."""

from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

if TYPE_CHECKING:
    from app.infra.db.models.project import Project


class ProjectRepository:
    """Repository for Project CRUD operations."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    def _get_model(self) -> type["Project"]:
        """Lazy import to avoid circular imports."""
        from app.infra.db.models.project import Project

        return Project

    async def get_by_id(self, project_id: UUID) -> "Project | None":
        """Get project by ID."""
        model = self._get_model()
        result: Any = await self._session.execute(
            select(model).options(selectinload(model.channels)).where(model.id == project_id)
        )
        row: Project | None = result.scalar_one_or_none()
        return row

    async def get_list(self, offset: int = 0, limit: int = 20) -> "list[Project]":
        """Get paginated list of projects."""
        model = self._get_model()
        result: Any = await self._session.execute(
            select(model)
            .options(selectinload(model.channels))
            .order_by(model.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_total_count(self) -> int:
        """Get total count of projects."""
        model = self._get_model()
        result: Any = await self._session.execute(select(func.count()).select_from(model))
        return int(result.scalar_one())

    async def create(self, project: "Project") -> "Project":
        """Create a new project."""
        self._session.add(project)
        await self._session.flush()
        await self._session.refresh(project)
        return project

    async def update(self, project: "Project") -> "Project":
        """Update an existing project."""
        await self._session.flush()
        await self._session.refresh(project)
        return project

    async def delete(self, project: "Project") -> None:
        """Delete a project."""
        await self._session.delete(project)
        await self._session.flush()
