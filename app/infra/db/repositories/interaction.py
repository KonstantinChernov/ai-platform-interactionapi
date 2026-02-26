"""Interaction repository for database operations."""

from datetime import datetime
from typing import TYPE_CHECKING, Any, cast
from uuid import UUID

from sqlalchemy import exists, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from app.infra.db.models.enums import DialogType, LanguageType, SourceType

if TYPE_CHECKING:
    from app.infra.db.models.interaction import Interaction
    from app.infra.db.models.llm_meta import LlmMeta
    from app.infra.db.models.message import Message
    from app.infra.db.models.project import Project
    from app.infra.db.models.quality_control import InteractionQualityControl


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

    def _get_message_model(self) -> type["Message"]:
        """Lazy import Message model."""
        from app.infra.db.models.message import Message

        return Message

    def _get_project_model(self) -> type["Project"]:
        """Lazy import Project model."""
        from app.infra.db.models.project import Project

        return Project

    def _get_quality_control_model(self) -> type["InteractionQualityControl"]:
        """Lazy import InteractionQualityControl model."""
        from app.infra.db.models.quality_control import InteractionQualityControl

        return InteractionQualityControl

    async def get_by_id_with_details(self, interaction_id: UUID) -> "Interaction | None":
        """Get interaction by ID with related data. Loads only necessary metas based on project.dialog_type and project.crm."""
        model = self._get_model()
        project_model = self._get_project_model()

        # Single query: load interaction + project + channel + messages + quality_control + all metas.
        # (Async SQLAlchemy disables lazy loading; conditional meta loading caused MissingGreenlet.
        # Service layer uses only metas matching project.dialog_type and project.crm.)
        query: Any = (
            select(model)
            .join(project_model, model.project_id == project_model.id)
            .where(model.id == interaction_id)
            .options(
                joinedload(model.project),
                joinedload(model.channel),
                selectinload(model.quality_controls),
                selectinload(model.messages),
                joinedload(model.rasa_meta),
                joinedload(model.llm_meta),
                joinedload(model.deltam_meta),
                joinedload(model.genesys_meta),
            )
        )
        result: Any = await self._session.execute(query)
        return cast("Interaction | None", result.unique().scalar_one_or_none())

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
        language: LanguageType | None = None,
        dialog_length: int | None = None,
        is_rag: bool | None = None,
        is_transfered_to_operator: bool | None = None,
        message_content_search: str | None = None,
    ) -> "list[Interaction]":
        """Get paginated list of interactions with filters."""
        model = self._get_model()
        project_model = self._get_project_model()
        query: Any = (
            select(model)
            .join(project_model, model.project_id == project_model.id)
            .options(selectinload(model.quality_controls))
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
            query = query.where(model.phone_number == str(phone_number))
        if status is not None:
            query = query.where(model.status == status)
        if source is not None:
            query = query.where(model.source == source)
        if result_call is not None:
            query = query.where(model.result_call.ilike(f"%{result_call}%"))
        if language is not None:
            query = query.where(model.language == language)
        if dialog_length is not None:
            query = query.where(model.dialog_length == dialog_length)
        if is_transfered_to_operator is not None:
            query = query.where(model.is_transfered_to_operator == is_transfered_to_operator)

        # Apply message content search via EXISTS subquery
        if message_content_search is not None:
            message_model = self._get_message_model()
            query = query.where(
                exists().where(
                    message_model.interaction_id == model.id,
                    message_model.content.ilike(f"%{message_content_search}%"),
                )
            )

        # Apply LLM-specific filters via join (when filtering by LLM or when filters set)
        if (is_autoban is not None or is_autocensor is not None or is_rag is not None) and (
            dialog_type is None or dialog_type == DialogType.LLM
        ):
            llm_meta_model = self._get_llm_meta_model()
            query = query.join(llm_meta_model, model.id == llm_meta_model.interaction_id)
            if is_autoban is not None:
                query = query.where(llm_meta_model.is_autoban == is_autoban)
            if is_autocensor is not None:
                query = query.where(llm_meta_model.is_autocensor == is_autocensor)
            if is_rag is not None:
                query = query.where(llm_meta_model.is_rag == is_rag)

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
        language: LanguageType | None = None,
        dialog_length: int | None = None,
        is_rag: bool | None = None,
        is_transfered_to_operator: bool | None = None,
        message_content_search: str | None = None,
    ) -> int:
        """Get total count of interactions with filters."""
        model = self._get_model()
        project_model = self._get_project_model()
        query: Any = select(func.count()).select_from(model).join(project_model, model.project_id == project_model.id)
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
            query = query.where(model.phone_number == str(phone_number))
        if status is not None:
            query = query.where(model.status == status)
        if source is not None:
            query = query.where(model.source == source)
        if result_call is not None:
            query = query.where(model.result_call.ilike(f"%{result_call}%"))
        if language is not None:
            query = query.where(model.language == language)
        if dialog_length is not None:
            query = query.where(model.dialog_length == dialog_length)
        if is_transfered_to_operator is not None:
            query = query.where(model.is_transfered_to_operator == is_transfered_to_operator)

        # Apply message content search via EXISTS subquery
        if message_content_search is not None:
            message_model = self._get_message_model()
            query = query.where(
                exists().where(
                    message_model.interaction_id == model.id,
                    message_model.content.ilike(f"%{message_content_search}%"),
                )
            )

        # Apply LLM-specific filters via join
        if (is_autoban is not None or is_autocensor is not None or is_rag is not None) and (
            dialog_type is None or dialog_type == DialogType.LLM
        ):
            llm_meta_model = self._get_llm_meta_model()
            query = query.join(llm_meta_model, model.id == llm_meta_model.interaction_id)
            if is_autoban is not None:
                query = query.where(llm_meta_model.is_autoban == is_autoban)
            if is_autocensor is not None:
                query = query.where(llm_meta_model.is_autocensor == is_autocensor)
            if is_rag is not None:
                query = query.where(llm_meta_model.is_rag == is_rag)

        result: Any = await self._session.execute(query)
        return int(result.scalar_one())

    async def get_for_export(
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
        language: LanguageType | None = None,
        dialog_length: int | None = None,
        is_rag: bool | None = None,
        is_transfered_to_operator: bool | None = None,
        message_content_search: str | None = None,
    ) -> "list[Interaction]":
        """Get interactions with eagerly loaded messages and quality_controls for export (no pagination)."""
        model = self._get_model()
        project_model = self._get_project_model()
        query: Any = (
            select(model)
            .join(project_model, model.project_id == project_model.id)
            .options(
                selectinload(model.messages),
                selectinload(model.quality_controls),
            )
            .order_by(model.start_time.desc())
        )

        if dialog_type is not None:
            query = query.where(project_model.dialog_type == dialog_type)
        if project_id is not None:
            query = query.where(model.project_id == project_id)
        if channel_id is not None:
            query = query.where(model.channel_id == channel_id)
        if start_date is not None:
            query = query.where(model.start_time >= start_date)
        if end_date is not None:
            query = query.where(model.start_time <= end_date)
        if phone_number is not None:
            query = query.where(model.phone_number == str(phone_number))
        if status is not None:
            query = query.where(model.status == status)
        if source is not None:
            query = query.where(model.source == source)
        if result_call is not None:
            query = query.where(model.result_call.ilike(f"%{result_call}%"))
        if language is not None:
            query = query.where(model.language == language)
        if dialog_length is not None:
            query = query.where(model.dialog_length == dialog_length)
        if is_transfered_to_operator is not None:
            query = query.where(model.is_transfered_to_operator == is_transfered_to_operator)

        if message_content_search is not None:
            message_model = self._get_message_model()
            query = query.where(
                exists().where(
                    message_model.interaction_id == model.id,
                    message_model.content.ilike(f"%{message_content_search}%"),
                )
            )

        if (is_autoban is not None or is_autocensor is not None or is_rag is not None) and (
            dialog_type is None or dialog_type == DialogType.LLM
        ):
            llm_meta_model = self._get_llm_meta_model()
            query = query.join(llm_meta_model, model.id == llm_meta_model.interaction_id)
            if is_autoban is not None:
                query = query.where(llm_meta_model.is_autoban == is_autoban)
            if is_autocensor is not None:
                query = query.where(llm_meta_model.is_autocensor == is_autocensor)
            if is_rag is not None:
                query = query.where(llm_meta_model.is_rag == is_rag)

        result: Any = await self._session.execute(query)
        return list(result.unique().scalars().all())
