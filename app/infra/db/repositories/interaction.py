"""Interaction repository for database operations."""

from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any, cast
from uuid import UUID

from sqlalchemy import exists, func, or_, select, union
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from app.infra.db.models.enums import DialogType, EntityType, LanguageType, SourceType, SpeakerRole

if TYPE_CHECKING:
    from app.infra.db.models.channel import Channel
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

    def _get_channel_model(self) -> type["Channel"]:
        """Lazy import Channel model."""
        from app.infra.db.models.channel import Channel

        return Channel

    def _apply_common_filters(
        self,
        query: Any,
        model: type["Interaction"],
        project_model: type["Project"],
        *,
        type: EntityType | None = None,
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
        channel_name: list[str] | None = None,
        tools_used: list[str] | None = None,
        feedback: list[str] | None = None,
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

        if type is not None:
            query = query.where(model.type == type)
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

        if channel_name is not None:
            channel_model = self._get_channel_model()
            query = query.where(
                exists().where(
                    channel_model.id == model.channel_id,
                    channel_model.name.in_(channel_name),
                )
            )

        if tools_used is not None:
            query = query.where(model.tools_used.overlap(tools_used))

        if feedback is not None:
            message_model = self._get_message_model()
            query = query.where(
                or_(
                    model.feedback.in_(feedback),
                    exists().where(
                        message_model.interaction_id == model.id,
                        message_model.feedback.in_(feedback),
                    ),
                )
            )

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

    async def get_interaction_stats(self, interaction_ids: list[UUID]) -> dict[UUID, dict[str, Any]]:
        """Batch fetch likes_count, dislikes_count, and question for given interaction IDs.

        Returns a mapping of interaction_id -> {likes_count, dislikes_count, question}.
        """
        if not interaction_ids:
            return {}

        message_model = self._get_message_model()

        counts_query: Any = (
            select(
                message_model.interaction_id,
                func.count().filter(message_model.rating == "LIKE").label("likes_count"),
                func.count().filter(message_model.rating == "DISLIKE").label("dislikes_count"),
            )
            .where(message_model.interaction_id.in_(interaction_ids))
            .group_by(message_model.interaction_id)
        )
        counts_result = await self._session.execute(counts_query)
        counts_map: dict[UUID, dict[str, int]] = {
            row.interaction_id: {"likes_count": row.likes_count, "dislikes_count": row.dislikes_count}
            for row in counts_result
        }

        question_query: Any = (
            select(message_model.interaction_id, message_model.content)
            .where(
                message_model.interaction_id.in_(interaction_ids),
                message_model.role == SpeakerRole.USER,
            )
            .distinct(message_model.interaction_id)
            .order_by(message_model.interaction_id, message_model.message_time.asc())
        )
        question_result = await self._session.execute(question_query)
        question_map: dict[UUID, str | None] = {row.interaction_id: row.content for row in question_result}

        result: dict[UUID, dict[str, Any]] = {}
        for iid in interaction_ids:
            counts = counts_map.get(iid, {"likes_count": 0, "dislikes_count": 0})
            result[iid] = {
                "likes_count": counts["likes_count"],
                "dislikes_count": counts["dislikes_count"],
                "question": question_map.get(iid),
            }
        return result

    async def get_list(
        self,
        type: EntityType | None = None,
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
        channel_name: list[str] | None = None,
        tools_used: list[str] | None = None,
        feedback: list[str] | None = None,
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
            type=type,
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
            channel_name=channel_name,
            tools_used=tools_used,
            feedback=feedback,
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
        type: EntityType | None = None,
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
        channel_name: list[str] | None = None,
        tools_used: list[str] | None = None,
        feedback: list[str] | None = None,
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
            type=type,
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
            channel_name=channel_name,
            tools_used=tools_used,
            feedback=feedback,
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

    async def get_filter_options(self, **filter_kwargs: Any) -> dict[str, Any]:
        """Compute filter-option values for all accepted endpoint filters.

        All active filters cascade into option values via a shared filtered
        subquery produced by ``_apply_common_filters``.

        Multi-select filters return distinct non-null values.
        Range / date-range filters return ``{"from": min, "to": max}``.
        ``phone_number`` is fetched separately to avoid bloating the merged
        aggregation with high-cardinality ``array_agg``.
        """
        interaction_model = self._get_model()
        project_model = self._get_project_model()
        qc_model = self._get_quality_control_model()
        result: dict[str, Any] = {}

        base = select(interaction_model.id).join(project_model, interaction_model.project_id == project_model.id)
        base = self._apply_common_filters(base, interaction_model, project_model, **filter_kwargs)
        filtered_ids = base.subquery()

        def _in_filtered(q: Any) -> Any:
            return q.where(interaction_model.id.in_(select(filtered_ids.c.id)))

        merged_query: Any = _in_filtered(
            select(
                func.array_agg(func.distinct(interaction_model.status)).filter(interaction_model.status.isnot(None)),
                func.array_agg(func.distinct(interaction_model.source)).filter(interaction_model.source.isnot(None)),
                func.array_agg(func.distinct(interaction_model.result_call)).filter(
                    interaction_model.result_call.isnot(None)
                ),
                func.array_agg(func.distinct(interaction_model.language)).filter(
                    interaction_model.language.isnot(None)
                ),
                func.array_agg(func.distinct(interaction_model.aiph_scenario_path)).filter(
                    interaction_model.aiph_scenario_path.isnot(None)
                ),
                func.array_agg(func.distinct(interaction_model.hangup_reason)).filter(
                    interaction_model.hangup_reason.isnot(None)
                ),
                func.array_agg(func.distinct(interaction_model.channel_id)).filter(
                    interaction_model.channel_id.isnot(None)
                ),
                func.array_agg(func.distinct(interaction_model.type)).filter(interaction_model.type.isnot(None)),
                func.min(interaction_model.start_time),
                func.max(interaction_model.start_time),
                func.min(interaction_model.dialog_length),
                func.max(interaction_model.dialog_length),
                func.min(interaction_model.duration),
                func.max(interaction_model.duration),
            )
        )
        merged_row = await self._session.execute(merged_query)
        (
            statuses,
            sources,
            result_calls,
            languages,
            scenario_paths,
            hangup_reasons,
            channel_ids,
            types,
            start_time_min,
            start_time_max,
            dialog_length_min,
            dialog_length_max,
            duration_min,
            duration_max,
        ) = merged_row.one()

        def _coerce_list(values: list[Any] | None) -> list[Any]:
            if values is None:
                return []
            return [str(v) if isinstance(v, UUID) else float(v) if isinstance(v, Decimal) else v for v in values]

        result["status"] = _coerce_list(statuses)
        result["source"] = _coerce_list(sources)
        result["result_call"] = _coerce_list(result_calls)
        result["language"] = _coerce_list(languages)
        result["aiph_scenario_path"] = _coerce_list(scenario_paths)
        result["hangup_reason"] = _coerce_list(hangup_reasons)
        result["channel_id"] = _coerce_list(channel_ids)
        result["type"] = _coerce_list(types)

        result["start_date"] = {
            "from": start_time_min.strftime("%Y-%m-%d")
            if isinstance(start_time_min, datetime | date)
            else start_time_min,
            "to": start_time_max.strftime("%Y-%m-%d")
            if isinstance(start_time_max, datetime | date)
            else start_time_max,
        }
        result["dialog_length"] = {
            "from": float(dialog_length_min) if isinstance(dialog_length_min, Decimal) else dialog_length_min,
            "to": float(dialog_length_max) if isinstance(dialog_length_max, Decimal) else dialog_length_max,
        }
        result["duration"] = {
            "from": float(duration_min) if isinstance(duration_min, Decimal) else duration_min,
            "to": float(duration_max) if isinstance(duration_max, Decimal) else duration_max,
        }

        # phone_number: separate query to avoid high-cardinality array_agg bloat
        phone_query: Any = select(func.distinct(interaction_model.phone_number)).where(
            interaction_model.id.in_(select(filtered_ids.c.id)),
            interaction_model.phone_number.isnot(None),
        )
        rows = await self._session.execute(phone_query)
        result["phone_number"] = [v for (v,) in rows.all()]

        # dialog_type from project (requires join)
        dialog_type_query: Any = (
            select(func.distinct(project_model.dialog_type))
            .select_from(interaction_model)
            .join(project_model, interaction_model.project_id == project_model.id)
            .where(
                interaction_model.id.in_(select(filtered_ids.c.id)),
                project_model.dialog_type.isnot(None),
            )
        )
        rows = await self._session.execute(dialog_type_query)
        result["dialog_type"] = [v.value if hasattr(v, "value") else v for (v,) in rows.all()]

        qc_range_fields: list[tuple[str, Any]] = [
            ("tts_score", qc_model.tts_score),
            ("asr_score", qc_model.asr_score),
            ("script_score", qc_model.script_score),
            ("ai_score", qc_model.ai_score),
        ]
        for key, column in qc_range_fields:
            qc_query: Any = (
                select(func.min(column), func.max(column))
                .select_from(qc_model)
                .join(interaction_model, qc_model.interaction_id == interaction_model.id)
                .where(interaction_model.id.in_(select(filtered_ids.c.id)))
            )
            row = await self._session.execute(qc_query)
            min_val, max_val = row.one()
            result[key] = {
                "from": float(min_val) if isinstance(min_val, Decimal) else min_val,
                "to": float(max_val) if isinstance(max_val, Decimal) else max_val,
            }

        reviewer_query: Any = (
            select(func.distinct(qc_model.reviewer_id))
            .select_from(qc_model)
            .join(interaction_model, qc_model.interaction_id == interaction_model.id)
            .where(
                interaction_model.id.in_(select(filtered_ids.c.id)),
                qc_model.reviewer_id.isnot(None),
            )
        )
        rows = await self._session.execute(reviewer_query)
        result["reviewer_id"] = [str(v) for (v,) in rows.all()]

        channel_model = self._get_channel_model()
        channel_name_query: Any = (
            select(func.distinct(channel_model.name))
            .select_from(channel_model)
            .join(interaction_model, channel_model.id == interaction_model.channel_id)
            .where(
                interaction_model.id.in_(select(filtered_ids.c.id)),
                channel_model.name.isnot(None),
            )
        )
        rows = await self._session.execute(channel_name_query)
        result["channel_name"] = [v for (v,) in rows.all()]

        tools_used_query: Any = select(func.distinct(func.unnest(interaction_model.tools_used))).where(
            interaction_model.id.in_(select(filtered_ids.c.id))
        )
        rows = await self._session.execute(tools_used_query)
        result["tools_used"] = [v for (v,) in rows.all() if v is not None]

        message_model = self._get_message_model()
        interaction_feedback_q: Any = select(interaction_model.feedback.label("feedback_value")).where(
            interaction_model.id.in_(select(filtered_ids.c.id)),
            interaction_model.feedback.isnot(None),
        )
        message_feedback_q: Any = (
            select(message_model.feedback.label("feedback_value"))
            .select_from(message_model)
            .join(interaction_model, message_model.interaction_id == interaction_model.id)
            .where(
                interaction_model.id.in_(select(filtered_ids.c.id)),
                message_model.feedback.isnot(None),
            )
        )
        feedback_union = union(interaction_feedback_q, message_feedback_q)
        rows = await self._session.execute(feedback_union)
        result["feedback"] = [v for (v,) in rows.all()]

        return result

    async def get_for_export(
        self,
        type: EntityType | None = None,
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
        channel_name: list[str] | None = None,
        tools_used: list[str] | None = None,
        feedback: list[str] | None = None,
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
            type=type,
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
            channel_name=channel_name,
            tools_used=tools_used,
            feedback=feedback,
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
