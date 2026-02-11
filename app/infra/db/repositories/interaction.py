"""Interaction repository for database operations."""

from datetime import datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from app.infra.db.models.enums import CrmType, DialogType, SourceType

if TYPE_CHECKING:
    from app.infra.db.models.interaction import Interaction
    from app.infra.db.models.llm_meta import LlmMeta
    from app.infra.db.models.project import Project


class InteractionRepository:
    """Repository for Interaction read operations."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    def _get_model(self) -> type["Interaction"]:
        """Lazy import to avoid circular imports."""
        from app.infra.db.models.interaction import Interaction

        return Interaction

    def _get_llm_meta_model(self) -> type["LlmMeta"]:
        """Lazy import LlmMeta model."""
        from app.infra.db.models.llm_meta import LlmMeta

        return LlmMeta

    def _get_project_model(self) -> type["Project"]:
        """Lazy import Project model."""
        from app.infra.db.models.project import Project

        return Project

    async def get_by_id_with_details(self, interaction_id: UUID) -> "Interaction | None":
        """Get interaction by ID with related data. Loads only necessary metas based on project.dialog_type and project.crm."""
        model = self._get_model()
        project_model = self._get_project_model()

        # First load interaction with project, channel, messages, quality_control (no metas)
        query: Any = (
            select(model)
            .join(project_model, model.project_id == project_model.id)
            .where(model.id == interaction_id)
            .options(
                joinedload(model.project),
                joinedload(model.channel),
                joinedload(model.quality_control),
                selectinload(model.messages),
            )
        )
        result: Any = await self._session.execute(query)
        row: Interaction | None = result.unique().scalar_one_or_none()
        if row is None:
            return None

        # Load only necessary metas based on project.dialog_type and project.crm
        proj = row.project
        opts: list[Any] = []
        if proj.dialog_type == DialogType.RASA:
            opts.append(joinedload(model.rasa_meta))
        elif proj.dialog_type == DialogType.LLM:
            opts.append(joinedload(model.llm_meta))
        if proj.crm == CrmType.DELTAM:
            opts.append(joinedload(model.deltam_meta))
        elif proj.crm == CrmType.GENESYS:
            opts.append(joinedload(model.genesys_meta))

        if opts:
            reload_query = (
                select(model)
                .where(model.id == interaction_id)
                .options(*opts)
            )
            reload_result = await self._session.execute(reload_query)
            reload_row = reload_result.unique().scalar_one_or_none()
            if reload_row:
                row.deltam_meta = reload_row.deltam_meta
                row.genesys_meta = reload_row.genesys_meta
                row.rasa_meta = reload_row.rasa_meta
                row.llm_meta = reload_row.llm_meta
        return row

    async def get_list(
        self,
        dialog_type: DialogType | None = None,
        offset: int = 0,
        limit: int = 20,
        project_id: UUID | None = None,
        channel_id: UUID | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        phone_number: str | None = None,
        status: str | None = None,
        source: SourceType | None = None,
        result_call: str | None = None,
        is_autoban: bool | None = None,
        is_autocensor: bool | None = None,
    ) -> "list[Interaction]":
        """Get paginated list of interactions with filters."""
        model = self._get_model()
        project_model = self._get_project_model()
        query: Any = (
            select(model)
            .join(project_model, model.project_id == project_model.id)
            .order_by(model.start_time.desc())
        )
        if dialog_type is not None:
            query = query.where(project_model.dialog_type == dialog_type)

        # Apply common filters
        if project_id is not None:
            query = query.where(model.project_id == project_id)
        if channel_id is not None:
            query = query.where(model.channel_id == channel_id)
        if start_date is not None:
            query = query.where(model.start_time >= start_date)
        if end_date is not None:
            query = query.where(model.start_time <= end_date)
        if phone_number is not None:
            query = query.where(model.phone_number == phone_number)
        if status is not None:
            query = query.where(model.status == status)
        if source is not None:
            query = query.where(model.source == source)
        if result_call is not None:
            query = query.where(model.result_call.ilike(f"%{result_call}%"))

        # Apply LLM-specific filters via join (when filtering by LLM or when filters set)
        if (is_autoban is not None or is_autocensor is not None) and (
            dialog_type is None or dialog_type == DialogType.LLM
        ):
            llm_meta_model = self._get_llm_meta_model()
            query = query.join(llm_meta_model, model.id == llm_meta_model.interaction_id)
            if is_autoban is not None:
                query = query.where(llm_meta_model.is_autoban == is_autoban)
            if is_autocensor is not None:
                query = query.where(llm_meta_model.is_autocensor == is_autocensor)

        query = query.offset(offset).limit(limit)
        result: Any = await self._session.execute(query)
        return list(result.scalars().all())

    async def get_total_count(
        self,
        dialog_type: DialogType | None = None,
        project_id: UUID | None = None,
        channel_id: UUID | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        phone_number: str | None = None,
        status: str | None = None,
        source: SourceType | None = None,
        result_call: str | None = None,
        is_autoban: bool | None = None,
        is_autocensor: bool | None = None,
    ) -> int:
        """Get total count of interactions with filters."""
        model = self._get_model()
        project_model = self._get_project_model()
        query: Any = (
            select(func.count())
            .select_from(model)
            .join(project_model, model.project_id == project_model.id)
        )
        if dialog_type is not None:
            query = query.where(project_model.dialog_type == dialog_type)

        # Apply common filters
        if project_id is not None:
            query = query.where(model.project_id == project_id)
        if channel_id is not None:
            query = query.where(model.channel_id == channel_id)
        if start_date is not None:
            query = query.where(model.start_time >= start_date)
        if end_date is not None:
            query = query.where(model.start_time <= end_date)
        if phone_number is not None:
            query = query.where(model.phone_number == phone_number)
        if status is not None:
            query = query.where(model.status == status)
        if source is not None:
            query = query.where(model.source == source)
        if result_call is not None:
            query = query.where(model.result_call.ilike(f"%{result_call}%"))

        # Apply LLM-specific filters via join
        if (is_autoban is not None or is_autocensor is not None) and (
            dialog_type is None or dialog_type == DialogType.LLM
        ):
            llm_meta_model = self._get_llm_meta_model()
            query = query.join(llm_meta_model, model.id == llm_meta_model.interaction_id)
            if is_autoban is not None:
                query = query.where(llm_meta_model.is_autoban == is_autoban)
            if is_autocensor is not None:
                query = query.where(llm_meta_model.is_autocensor == is_autocensor)

        result: Any = await self._session.execute(query)
        return int(result.scalar_one())
