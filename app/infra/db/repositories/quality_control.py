"""Quality control repository for database operations."""

from typing import TYPE_CHECKING, Any, cast
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

if TYPE_CHECKING:
    from app.infra.db.models.quality_control import InteractionQualityControl


class QualityControlRepository:
    """Repository for InteractionQualityControl CRUD operations."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    def _get_model(self) -> type["InteractionQualityControl"]:
        """Lazy import to avoid circular imports."""
        from app.infra.db.models.quality_control import InteractionQualityControl

        return InteractionQualityControl

    async def get_by_id(self, qc_id: int, interaction_id: UUID) -> "InteractionQualityControl | None":
        """Get a quality control record by ID and interaction_id."""
        model = self._get_model()
        query: Any = select(model).where(model.id == qc_id, model.interaction_id == interaction_id)
        result: Any = await self._session.execute(query)
        return cast("InteractionQualityControl | None", result.scalar_one_or_none())

    async def create(self, interaction_id: UUID, data: dict[str, Any]) -> "InteractionQualityControl":
        """Create a new quality control record."""
        model = self._get_model()
        qc = model(interaction_id=interaction_id, **data)
        self._session.add(qc)
        await self._session.flush()
        await self._session.refresh(qc)
        return qc

    async def update(self, qc: "InteractionQualityControl", data: dict[str, Any]) -> "InteractionQualityControl":
        """Update an existing quality control record with non-None fields."""
        for key, value in data.items():
            if value is not None:
                setattr(qc, key, value)
        await self._session.flush()
        await self._session.refresh(qc)
        return qc

    async def delete(self, qc: "InteractionQualityControl") -> None:
        """Delete a quality control record."""
        await self._session.delete(qc)
        await self._session.flush()
