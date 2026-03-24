"""Interaction repository for database operations."""

import asyncio
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import TYPE_CHECKING, Any, cast
from uuid import UUID

from sqlalchemy import exists, func, literal, or_, select, union
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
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

    def __init__(
        self,
        session: AsyncSession,
        session_factory: async_sessionmaker[AsyncSession] | None = None,
    ) -> None:
        self._session = session
        self._session_factory = session_factory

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

    async def _skip_scan_distinct(
        self,
        session: AsyncSession,
        column: Any,
        filter_kwargs: dict[str, Any],
    ) -> list[Any]:
        """Recursive CTE skip-scan for O(K * log N) distinct value retrieval.

        Uses ``ORDER BY col LIMIT 1`` instead of ``MIN(col)`` so it works
        with any ordered type including UUID.

        Requires a composite partial index ``(project_id, <column>)
        WHERE is_empty = false AND dialog_length != 0`` for best performance.
        """
        model = self._get_model()
        project_model = self._get_project_model()
        needs_project_join = filter_kwargs.get("dialog_type") is not None

        def _build_first_query(extra_condition: Any | None = None) -> Any:
            q = select(column.label("v")).select_from(model)
            if needs_project_join:
                q = q.join(project_model, model.project_id == project_model.id)
            q = self._apply_common_filters(q, model, project_model, **filter_kwargs)
            q = q.where(column.isnot(None))
            if extra_condition is not None:
                q = q.where(extra_condition)
            q = q.order_by(column).limit(1)
            return q

        base = _build_first_query()
        cte = base.cte(name="skip", recursive=True)

        scalar = _build_first_query(column > cte.c.v).correlate(cte).scalar_subquery()
        recursive = select(scalar.label("v")).where(cte.c.v.isnot(None))
        cte = cte.union_all(recursive)

        final = select(cte.c.v).where(cte.c.v.isnot(None))
        rows = await session.execute(final)
        return [v for (v,) in rows.all()]

    async def _query_min_max(
        self,
        session: AsyncSession,
        column: Any,
        filter_kwargs: dict[str, Any],
    ) -> tuple[Any, Any]:
        """MIN/MAX aggregate leveraging composite partial indexes."""
        model = self._get_model()
        project_model = self._get_project_model()
        needs_project_join = filter_kwargs.get("dialog_type") is not None

        q: Any = select(func.min(column), func.max(column)).select_from(model)
        if needs_project_join:
            q = q.join(project_model, model.project_id == project_model.id)
        q = self._apply_common_filters(q, model, project_model, **filter_kwargs)
        row = await session.execute(q)
        r = row.one()
        return r[0], r[1]

    @staticmethod
    def _escape_like(value: str) -> str:
        """Escape LIKE/ILIKE metacharacters (\\, %, _) so they match literally."""
        return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")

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
        type: EntityType | None = None,
        is_empty: bool = False,
    ) -> Any:
        """Apply all filter clauses to a query. Shared across get_list, get_total_count, get_for_export."""
        if not is_empty:
            query = query.where(model.is_empty == False)  # noqa: E712
            query = query.where(model.dialog_length != literal(0))

        if dialog_type is not None:
            query = query.where(project_model.dialog_type == dialog_type)
        if project_id is not None:
            query = query.where(model.project_id == project_id)
        if channel_id is not None:
            query = query.where(model.channel_id == channel_id)
        if start_date is not None:
            query = query.where(model.start_time >= start_date)
        if end_date is not None:
            query = query.where(model.start_time < end_date + timedelta(days=1))
        if phone_number is not None:
            escaped = self._escape_like(str(phone_number))
            query = query.where(model.phone_number.ilike(f"%{escaped}%"))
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
        if type is not None:
            query = query.where(model.type == type)

        if channel_name is not None:
            channel_model = self._get_channel_model()
            query = query.where(
                exists()
                .where(
                    channel_model.id == model.channel_id,
                    channel_model.name.in_(channel_name),
                )
                .correlate(model)
            )

        if tools_used is not None:
            query = query.where(model.tools_used.overlap(tools_used))

        if feedback is not None:
            message_model = self._get_message_model()
            query = query.where(
                or_(
                    model.feedback.in_(feedback),
                    exists()
                    .where(
                        message_model.interaction_id == model.id,
                        message_model.feedback.in_(feedback),
                    )
                    .correlate(model),
                )
            )

        if message_content_search is not None:
            message_model = self._get_message_model()
            escaped_search = self._escape_like(message_content_search)
            query = query.where(
                exists()
                .where(
                    message_model.interaction_id == model.id,
                    message_model.content.ilike(f"%{escaped_search}%"),
                )
                .correlate(model)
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
            query = query.where(exists().where(*conditions).correlate(model))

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
        """Batch fetch likes_count, dislikes_count, and question for given interaction IDs."""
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
        type: EntityType | None = None,
        is_empty: bool = False,
    ) -> "list[Interaction]":
        """Get paginated list of interactions with filters."""
        model = self._get_model()
        project_model = self._get_project_model()
        query: Any = (
            select(model)
            .join(project_model, model.project_id == project_model.id)
            .options(selectinload(model.quality_controls), joinedload(model.channel))
            .order_by(model.created_at.desc())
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
            type=type,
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
        type: EntityType | None = None,
        is_empty: bool = False,
    ) -> int:
        """Get total count of interactions with filters.

        Skips the project JOIN when dialog_type is not filtered, allowing
        PostgreSQL to use a narrower index-only scan on the composite
        partial index ``(project_id, ...) WHERE is_empty=false AND dialog_length!=0``.
        """
        model = self._get_model()
        project_model = self._get_project_model()
        query: Any = select(func.count()).select_from(model)
        if dialog_type is not None:
            query = query.join(project_model, model.project_id == project_model.id)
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
            type=type,
            is_empty=is_empty,
        )
        result: Any = await self._session.execute(query)
        return int(result.scalar_one())

    async def get_filter_options(
        self,
        **filter_kwargs: Any,
    ) -> dict[str, Any]:
        """Compute filter-option values with optimised queries.

        Optimisations vs the naive approach:
        * Hardcoded enum values for ``source`` and ``language`` (no DB hit).
        * Recursive CTE skip-scan for low-cardinality DISTINCT columns.
        * Project JOIN skipped when ``dialog_type`` is not filtered.
        * ``channel_id`` and ``channel_name`` resolved via EXISTS on the small
          ``channel`` table (~9 rows) instead of a skip-scan on ``interaction``.
        * All independent sub-queries run concurrently when a session factory
          is available.
        """
        interaction_model = self._get_model()
        project_model = self._get_project_model()
        qc_model = self._get_quality_control_model()
        needs_project_join = filter_kwargs.get("dialog_type") is not None

        result: dict[str, Any] = {
            "source": [e.value for e in SourceType],
            "language": [e.value for e in LanguageType],
            "type": [e.value for e in EntityType],
        }
        # ---- task factories: each is an async fn(session) -> value --------

        skip_scan_fields: list[tuple[str, Any]] = [
            ("status", interaction_model.status),
            ("result_call", interaction_model.result_call),
            ("aiph_scenario_path", interaction_model.aiph_scenario_path),
            ("hangup_reason", interaction_model.hangup_reason),
        ]

        tasks: list[tuple[str, Any]] = []

        for key, col in skip_scan_fields:

            async def _distinct_task(session: AsyncSession, column: Any = col) -> list[Any]:
                values = await self._skip_scan_distinct(session, column, filter_kwargs)
                return [str(v) if isinstance(v, UUID) else float(v) if isinstance(v, Decimal) else v for v in values]

            tasks.append((key, _distinct_task))

        # -- MIN/MAX ranges on interaction table --

        async def _start_date_task(session: AsyncSession) -> dict[str, Any]:
            min_dt, max_dt = await self._query_min_max(session, interaction_model.start_time, filter_kwargs)
            return {
                "from": min_dt.strftime("%Y-%m-%d") if isinstance(min_dt, datetime | date) else min_dt,
                "to": max_dt.strftime("%Y-%m-%d") if isinstance(max_dt, datetime | date) else max_dt,
            }

        tasks.append(("start_date", _start_date_task))

        for key, col in [("dialog_length", interaction_model.dialog_length), ("duration", interaction_model.duration)]:

            async def _range_task(session: AsyncSession, column: Any = col) -> dict[str, Any]:
                min_val, max_val = await self._query_min_max(session, column, filter_kwargs)
                return {
                    "from": float(min_val) if isinstance(min_val, Decimal) else min_val,
                    "to": float(max_val) if isinstance(max_val, Decimal) else max_val,
                }

            tasks.append((key, _range_task))

        # -- QC score ranges --

        qc_range_fields: list[tuple[str, Any]] = [
            ("tts_score", qc_model.tts_score),
            ("asr_score", qc_model.asr_score),
            ("script_score", qc_model.script_score),
            ("ai_score", qc_model.ai_score),
        ]

        for key, col in qc_range_fields:

            async def _qc_range_task(session: AsyncSession, column: Any = col) -> dict[str, Any]:
                q: Any = (
                    select(func.min(column), func.max(column))
                    .select_from(qc_model)
                    .join(interaction_model, qc_model.interaction_id == interaction_model.id)
                )
                if needs_project_join:
                    q = q.join(project_model, interaction_model.project_id == project_model.id)
                q = self._apply_common_filters(q, interaction_model, project_model, **filter_kwargs)
                row = await session.execute(q)
                min_val, max_val = row.one()
                return {
                    "from": float(min_val) if isinstance(min_val, Decimal) else min_val,
                    "to": float(max_val) if isinstance(max_val, Decimal) else max_val,
                }

            tasks.append((key, _qc_range_task))

        # -- reviewer_id DISTINCT --

        async def _reviewer_task(session: AsyncSession) -> list[str]:
            q: Any = (
                select(func.distinct(qc_model.reviewer_id))
                .select_from(qc_model)
                .join(interaction_model, qc_model.interaction_id == interaction_model.id)
                .where(qc_model.reviewer_id.isnot(None))
            )
            if needs_project_join:
                q = q.join(project_model, interaction_model.project_id == project_model.id)
            q = self._apply_common_filters(q, interaction_model, project_model, **filter_kwargs)
            rows = await session.execute(q)
            return [str(v) for (v,) in rows.all()]

        tasks.append(("reviewer_id", _reviewer_task))

        # -- tools_used DISTINCT (unnest) --

        async def _tools_used_task(session: AsyncSession) -> list[str]:
            q: Any = select(func.distinct(func.unnest(interaction_model.tools_used))).select_from(interaction_model)
            if needs_project_join:
                q = q.join(project_model, interaction_model.project_id == project_model.id)
            q = self._apply_common_filters(q, interaction_model, project_model, **filter_kwargs)
            q = q.where(func.cardinality(interaction_model.tools_used) > literal(0))
            rows = await session.execute(q)
            return [v for (v,) in rows.all() if v is not None]

        tasks.append(("tools_used", _tools_used_task))

        # -- feedback UNION --

        async def _feedback_task(session: AsyncSession) -> list[str]:
            message_model = self._get_message_model()

            interaction_q: Any = (
                select(interaction_model.feedback.label("feedback_value"))
                .select_from(interaction_model)
                .where(interaction_model.feedback.isnot(None))
            )
            if needs_project_join:
                interaction_q = interaction_q.join(project_model, interaction_model.project_id == project_model.id)
            interaction_q = self._apply_common_filters(interaction_q, interaction_model, project_model, **filter_kwargs)

            message_q: Any = (
                select(message_model.feedback.label("feedback_value"))
                .select_from(message_model)
                .join(interaction_model, message_model.interaction_id == interaction_model.id)
                .where(message_model.feedback.isnot(None))
            )
            if needs_project_join:
                message_q = message_q.join(project_model, interaction_model.project_id == project_model.id)
            message_q = self._apply_common_filters(message_q, interaction_model, project_model, **filter_kwargs)

            rows = await session.execute(union(interaction_q, message_q))
            return [v for (v,) in rows.all()]

        tasks.append(("feedback", _feedback_task))

        # -- channel_id + channel_name via EXISTS on the small channel table --

        async def _channel_task(session: AsyncSession) -> tuple[list[str], list[str]]:
            channel_model = self._get_channel_model()

            exists_q: Any = select(literal(1)).select_from(interaction_model)
            if needs_project_join:
                exists_q = exists_q.join(project_model, interaction_model.project_id == project_model.id)
            exists_q = self._apply_common_filters(exists_q, interaction_model, project_model, **filter_kwargs)
            exists_q = exists_q.where(interaction_model.channel_id == channel_model.id).correlate(channel_model)

            q: Any = select(channel_model.id, channel_model.name).where(exists_q.exists())
            rows = await session.execute(q)
            channel_ids: list[str] = []
            channel_names: list[str] = []
            for cid, cname in rows.all():
                channel_ids.append(str(cid))
                if cname is not None:
                    channel_names.append(cname)
            return channel_ids, channel_names

        tasks.append(("channel", _channel_task))

        # ---- execute tasks ------------------------------------------------

        factory = self._session_factory
        if factory is not None:

            async def _run(key: str, fn: Any) -> tuple[str, Any]:
                async with factory() as s:
                    return key, await fn(s)

            pairs = await asyncio.gather(*(_run(k, fn) for k, fn in tasks))
            for k, v in pairs:
                result[k] = v
        else:
            for key, fn in tasks:
                result[key] = await fn(self._session)

        # -- unpack channel task result into separate keys -------------------
        channel_data = result.pop("channel", ([], []))
        result["channel_id"] = channel_data[0]
        result["channel_name"] = channel_data[1]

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
        type: EntityType | None = None,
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
            .order_by(model.created_at.desc())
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
            type=type,
            is_empty=is_empty,
        )
        result: Any = await self._session.execute(query)
        return list(result.unique().scalars().all())
