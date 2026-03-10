"""Interaction repository for database operations."""

from datetime import date, datetime
from decimal import Decimal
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

    def _apply_common_filters(
        self,
        query: Any,
        model: type["Interaction"],
        project_model: type["Project"],
        *,
        dialog_type: DialogType | None = None,
        project_id: UUID | None = None,
        channel_id: UUID | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        phone_number: str | None = None,
        status: str | None = None,
        source: SourceType | None = None,
        result_call: list[str] | None = None,
        is_autoban: bool | None = None,
        is_autocensor: bool | None = None,
        language: LanguageType | None = None,
        dialog_length: int | None = None,
        dialog_length_min: int | None = None,
        dialog_length_max: int | None = None,
        is_rag: bool | None = None,
        is_transfered_to_operator: bool | None = None,
        message_content_search: str | None = None,
        aiph_scenario_path: str | None = None,
        hangup_reason: str | None = None,
        tts_score: list[int] | None = None,
        asr_score: list[int] | None = None,
        script_score: list[int] | None = None,
        ai_score: list[int] | None = None,
        reviewer_id: UUID | None = None,
        is_empty: bool = False,
    ) -> Any:
        """Apply all filter clauses to a query. Shared across get_list, get_total_count, get_for_export."""
        if not is_empty:
            query = query.where(model.is_empty == False)  # noqa: E712
            query = query.where(model.dialog_length != 0)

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
            query = query.where(model.result_call.in_(result_call))
        if language is not None:
            query = query.where(model.language == language)
        if dialog_length is not None:
            query = query.where(model.dialog_length == dialog_length)
        if dialog_length_min is not None:
            query = query.where(model.dialog_length >= dialog_length_min)
        if dialog_length_max is not None:
            query = query.where(model.dialog_length <= dialog_length_max)
        if is_transfered_to_operator is not None:
            query = query.where(model.is_transfered_to_operator == is_transfered_to_operator)
        if aiph_scenario_path is not None:
            query = query.where(model.aiph_scenario_path == aiph_scenario_path)
        if hangup_reason is not None:
            query = query.where(model.hangup_reason == hangup_reason)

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

        qc_filters_active = any(v is not None for v in (tts_score, asr_score, script_score, ai_score, reviewer_id))
        if qc_filters_active:
            qc_model = self._get_quality_control_model()
            conditions: list[Any] = [qc_model.interaction_id == model.id]
            if tts_score is not None:
                conditions.append(qc_model.tts_score.in_(tts_score))
            if asr_score is not None:
                conditions.append(qc_model.asr_score.in_(asr_score))
            if script_score is not None:
                conditions.append(qc_model.script_score.in_(script_score))
            if ai_score is not None:
                conditions.append(qc_model.ai_score.in_(ai_score))
            if reviewer_id is not None:
                conditions.append(qc_model.reviewer_id == reviewer_id)
            query = query.where(exists().where(*conditions))

        return query

    async def get_by_id_with_details(self, interaction_id: UUID) -> "Interaction | None":
        """Get interaction by ID with related data. Loads only necessary metas based on project.dialog_type and project.crm."""
        model = self._get_model()
        project_model = self._get_project_model()

        query: Any = (
            select(model)
            .join(project_model, model.project_id == project_model.id)
            .where(model.id == interaction_id)
            .options(
                joinedload(model.project).selectinload(project_model.channels),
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
        result_call: list[str] | None = None,
        is_autoban: bool | None = None,
        is_autocensor: bool | None = None,
        language: LanguageType | None = None,
        dialog_length: int | None = None,
        dialog_length_min: int | None = None,
        dialog_length_max: int | None = None,
        is_rag: bool | None = None,
        is_transfered_to_operator: bool | None = None,
        message_content_search: str | None = None,
        aiph_scenario_path: str | None = None,
        hangup_reason: str | None = None,
        tts_score: list[int] | None = None,
        asr_score: list[int] | None = None,
        script_score: list[int] | None = None,
        ai_score: list[int] | None = None,
        reviewer_id: UUID | None = None,
        is_empty: bool = False,
    ) -> "list[Interaction]":
        """Get paginated list of interactions with filters."""
        model = self._get_model()
        project_model = self._get_project_model()
        query: Any = (
            select(model)
            .join(project_model, model.project_id == project_model.id)
            .options(selectinload(model.quality_controls), joinedload(model.channel))
            .order_by(model.start_time.desc())
        )
        query = self._apply_common_filters(
            query,
            model,
            project_model,
            dialog_type=dialog_type,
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
            language=language,
            dialog_length=dialog_length,
            dialog_length_min=dialog_length_min,
            dialog_length_max=dialog_length_max,
            is_rag=is_rag,
            is_transfered_to_operator=is_transfered_to_operator,
            message_content_search=message_content_search,
            aiph_scenario_path=aiph_scenario_path,
            hangup_reason=hangup_reason,
            tts_score=tts_score,
            asr_score=asr_score,
            script_score=script_score,
            ai_score=ai_score,
            reviewer_id=reviewer_id,
            is_empty=is_empty,
        )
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
        result_call: list[str] | None = None,
        is_autoban: bool | None = None,
        is_autocensor: bool | None = None,
        language: LanguageType | None = None,
        dialog_length: int | None = None,
        dialog_length_min: int | None = None,
        dialog_length_max: int | None = None,
        is_rag: bool | None = None,
        is_transfered_to_operator: bool | None = None,
        message_content_search: str | None = None,
        aiph_scenario_path: str | None = None,
        hangup_reason: str | None = None,
        tts_score: list[int] | None = None,
        asr_score: list[int] | None = None,
        script_score: list[int] | None = None,
        ai_score: list[int] | None = None,
        reviewer_id: UUID | None = None,
        is_empty: bool = False,
    ) -> int:
        """Get total count of interactions with filters."""
        model = self._get_model()
        project_model = self._get_project_model()
        query: Any = select(func.count()).select_from(model).join(project_model, model.project_id == project_model.id)
        query = self._apply_common_filters(
            query,
            model,
            project_model,
            dialog_type=dialog_type,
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
            language=language,
            dialog_length=dialog_length,
            dialog_length_min=dialog_length_min,
            dialog_length_max=dialog_length_max,
            is_rag=is_rag,
            is_transfered_to_operator=is_transfered_to_operator,
            message_content_search=message_content_search,
            aiph_scenario_path=aiph_scenario_path,
            hangup_reason=hangup_reason,
            tts_score=tts_score,
            asr_score=asr_score,
            script_score=script_score,
            ai_score=ai_score,
            reviewer_id=reviewer_id,
            is_empty=is_empty,
        )
        result: Any = await self._session.execute(query)
        return int(result.scalar_one())

    def _resolve_source(self, source: str) -> tuple[type, Any] | None:
        """Resolve a ``table.column`` source string to (model_class, column_attr).

        Returns ``None`` when the source cannot be resolved.
        """
        if "." not in source:
            return None
        table_name, col_name = source.split(".", 1)
        table_map: dict[str, type] = {
            "interaction": self._get_model(),
            "quality_control": self._get_quality_control_model(),
        }
        model = table_map.get(table_name)
        if model is None:
            return None
        column = getattr(model, col_name, None)
        if column is None:
            return None
        return model, column

    async def get_filter_options(
        self,
        project_id: UUID,
        filter_config: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Build filter-option values for each entry in *filter_config*.

        The method is **generic**: it reads ``source`` (``table.column``) from
        each config dict and queries distinct values or min/max ranges
        accordingly.
        """
        interaction_model = self._get_model()
        qc_model = self._get_quality_control_model()
        result: dict[str, Any] = {}

        for entry in filter_config:
            field_name: str | None = entry.get("field")
            filter_type: str | None = entry.get("type")
            source: str | None = entry.get("source")
            if not field_name or not filter_type or not source:
                continue

            resolved = self._resolve_source(source)
            if resolved is None:
                continue
            source_model, column = resolved

            is_qc = source_model is qc_model

            if filter_type in ("date-range", "range"):
                if is_qc:
                    query: Any = (
                        select(func.min(column), func.max(column))
                        .select_from(qc_model)
                        .join(interaction_model, qc_model.interaction_id == interaction_model.id)
                        .where(interaction_model.project_id == project_id)
                    )
                else:
                    query = select(func.min(column), func.max(column)).where(interaction_model.project_id == project_id)
                row = await self._session.execute(query)
                min_val, max_val = row.one()
                if filter_type == "date-range":
                    result[field_name] = {
                        "from": min_val.strftime("%Y-%m-%d") if isinstance(min_val, datetime | date) else min_val,
                        "to": max_val.strftime("%Y-%m-%d") if isinstance(max_val, datetime | date) else max_val,
                    }
                else:
                    result[field_name] = {
                        "from": float(min_val) if isinstance(min_val, Decimal) else min_val,
                        "to": float(max_val) if isinstance(max_val, Decimal) else max_val,
                    }

            elif filter_type in ("multi-select", "single-select"):
                if is_qc:
                    query = (
                        select(func.distinct(column))
                        .select_from(qc_model)
                        .join(interaction_model, qc_model.interaction_id == interaction_model.id)
                        .where(interaction_model.project_id == project_id)
                        .where(column.isnot(None))
                    )
                else:
                    query = (
                        select(func.distinct(column))
                        .where(interaction_model.project_id == project_id)
                        .where(column.isnot(None))
                    )
                rows = await self._session.execute(query)
                values = [v for (v,) in rows.all()]
                result[field_name] = [
                    str(v) if isinstance(v, UUID) else float(v) if isinstance(v, Decimal) else v for v in values
                ]

        return result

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
        result_call: list[str] | None = None,
        is_autoban: bool | None = None,
        is_autocensor: bool | None = None,
        language: LanguageType | None = None,
        dialog_length: int | None = None,
        dialog_length_min: int | None = None,
        dialog_length_max: int | None = None,
        is_rag: bool | None = None,
        is_transfered_to_operator: bool | None = None,
        message_content_search: str | None = None,
        aiph_scenario_path: str | None = None,
        hangup_reason: str | None = None,
        tts_score: list[int] | None = None,
        asr_score: list[int] | None = None,
        script_score: list[int] | None = None,
        ai_score: list[int] | None = None,
        reviewer_id: UUID | None = None,
        is_empty: bool = False,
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
        query = self._apply_common_filters(
            query,
            model,
            project_model,
            dialog_type=dialog_type,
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
            language=language,
            dialog_length=dialog_length,
            dialog_length_min=dialog_length_min,
            dialog_length_max=dialog_length_max,
            is_rag=is_rag,
            is_transfered_to_operator=is_transfered_to_operator,
            message_content_search=message_content_search,
            aiph_scenario_path=aiph_scenario_path,
            hangup_reason=hangup_reason,
            tts_score=tts_score,
            asr_score=asr_score,
            script_score=script_score,
            ai_score=ai_score,
            reviewer_id=reviewer_id,
            is_empty=is_empty,
        )
        result: Any = await self._session.execute(query)
        return list(result.unique().scalars().all())
