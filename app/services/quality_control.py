"""Quality control service layer for business logic."""

from uuid import UUID

from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db.repositories.quality_control import QualityControlRepository
from app.schemas.interaction import QualityControlResponse
from app.schemas.quality_control import QualityControlCreateRequest, QualityControlUpdateRequest


class InteractionNotFoundError(Exception):
    """Raised when the parent interaction does not exist."""

    def __init__(self, interaction_id: UUID) -> None:
        self.interaction_id = interaction_id
        super().__init__(f"Interaction with id {interaction_id} not found")


class QualityControlNotFoundError(Exception):
    """Raised when a quality control record is not found."""

    def __init__(self, qc_id: int, interaction_id: UUID) -> None:
        self.qc_id = qc_id
        self.interaction_id = interaction_id
        super().__init__(f"Quality control record {qc_id} not found for interaction {interaction_id}")


class QualityControlService:
    """Service layer for quality control CRUD operations."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._repo = QualityControlRepository(session)

    async def _ensure_interaction_exists(self, interaction_id: UUID) -> None:
        """Raise InteractionNotFoundError if the interaction does not exist."""
        from app.infra.db.models.interaction import Interaction

        stmt = select(exists().where(Interaction.id == interaction_id))
        result = await self._session.execute(stmt)
        if not result.scalar():
            raise InteractionNotFoundError(interaction_id)

    async def create_quality_control(
        self,
        interaction_id: UUID,
        body: QualityControlCreateRequest,
    ) -> QualityControlResponse:
        """Create a new quality control record for an interaction."""
        await self._ensure_interaction_exists(interaction_id)
        qc = await self._repo.create(interaction_id, body.model_dump())
        await self._session.commit()
        return QualityControlResponse.model_validate(qc)

    async def update_quality_control(
        self,
        interaction_id: UUID,
        qc_id: int,
        body: QualityControlUpdateRequest,
    ) -> QualityControlResponse:
        """Update an existing quality control record."""
        await self._ensure_interaction_exists(interaction_id)
        qc = await self._repo.get_by_id(qc_id, interaction_id)
        if qc is None:
            raise QualityControlNotFoundError(qc_id, interaction_id)
        qc = await self._repo.update(qc, body.model_dump(exclude_unset=True))
        await self._session.commit()
        return QualityControlResponse.model_validate(qc)

    async def delete_quality_control(
        self,
        interaction_id: UUID,
        qc_id: int,
    ) -> None:
        """Delete a quality control record."""
        await self._ensure_interaction_exists(interaction_id)
        qc = await self._repo.get_by_id(qc_id, interaction_id)
        if qc is None:
            raise QualityControlNotFoundError(qc_id, interaction_id)
        await self._repo.delete(qc)
        await self._session.commit()
