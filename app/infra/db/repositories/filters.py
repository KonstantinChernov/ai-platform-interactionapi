"""Shared interaction filter builder used by both InteractionRepository and DashboardRepository."""

from datetime import date, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import and_, exists, literal, or_, select, union_all

from app.infra.db.models.enums import DialogType, EntityType, LanguageType, SourceType


def _escape_like(value: str) -> str:
    """Escape LIKE/ILIKE metacharacters (\\, %, _) so they match literally."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def apply_interaction_filters(
    query: Any,
    *,
    require_dialog: bool = True,
    project_joined: bool = False,
    dialog_type: DialogType | None = None,
    project_id: UUID | None = None,
    channel_id: UUID | None = None,
    start_date: datetime | date | None = None,
    end_date: datetime | date | None = None,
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
    duration_min: int | None = None,
    duration_max: int | None = None,
    is_rag: bool | None = None,
    is_transfered_to_operator: bool | None = None,
    channel_name: list[str] | None = None,
    tools_used: list[str] | None = None,
    feedback: list[str] | None = None,
    feedback_other: bool = False,
    message_content_search: str | None = None,
    aiph_scenario_path: str | None = None,
    hangup_reason: str | None = None,
    rating: str | None = None,
    tts_score: list[int] | None = None,
    asr_score: list[int] | None = None,
    script_score: list[int] | None = None,
    ai_score: list[int] | None = None,
    reviewer_id: UUID | None = None,
    type: EntityType | None = None,
    is_empty: bool = False,
) -> Any:
    """Apply all common interaction filter clauses to a query.

    Parameters
    ----------
    query:
        SQLAlchemy select statement to add WHERE clauses to.
    require_dialog:
        When ``is_empty=False``, also require ``dialog_length != 0``.
        Set to ``False`` for result-statistics which counts dialog_length=0
        rows as "without_conversation".
    project_joined:
        Whether the Project table is already JOINed in the query.
        If ``False`` and ``dialog_type`` is given, a JOIN is added automatically.
    """
    from app.infra.db.models.channel import Channel
    from app.infra.db.models.feedback_option import FeedbackOption
    from app.infra.db.models.interaction import Interaction
    from app.infra.db.models.llm_meta import LlmMeta
    from app.infra.db.models.message import Message
    from app.infra.db.models.project import Project
    from app.infra.db.models.quality_control import InteractionQualityControl

    if not is_empty:
        query = query.where(Interaction.is_empty == False)  # noqa: E712
        if require_dialog:
            query = query.where(Interaction.dialog_length != literal(0))

    if dialog_type is not None:
        if not project_joined:
            query = query.join(Project, Interaction.project_id == Project.id)
        query = query.where(Project.dialog_type == dialog_type)
    if project_id is not None:
        query = query.where(Interaction.project_id == project_id)
    if channel_id is not None:
        query = query.where(Interaction.channel_id == channel_id)
    if start_date is not None:
        query = query.where(Interaction.start_time >= start_date)
    if end_date is not None:
        query = query.where(Interaction.start_time < end_date + timedelta(days=1))
    if phone_number is not None:
        escaped = _escape_like(str(phone_number))
        query = query.where(Interaction.phone_number.ilike(f"%{escaped}%"))
    if status is not None:
        query = query.where(Interaction.status == status)
    if source is not None:
        query = query.where(Interaction.source == source)
    if result_call is not None:
        query = query.where(Interaction.result_call.in_(result_call))
    if language is not None:
        query = query.where(Interaction.language == language)
    if dialog_length is not None:
        query = query.where(Interaction.dialog_length == dialog_length)
    if dialog_length_min is not None:
        query = query.where(Interaction.dialog_length >= dialog_length_min)
    if dialog_length_max is not None:
        query = query.where(Interaction.dialog_length <= dialog_length_max)
    if duration_min is not None:
        query = query.where(Interaction.duration >= duration_min)
    if duration_max is not None:
        query = query.where(Interaction.duration <= duration_max)
    if is_transfered_to_operator is not None:
        query = query.where(Interaction.is_transfered_to_operator == is_transfered_to_operator)
    if aiph_scenario_path is not None:
        query = query.where(Interaction.aiph_scenario_path == aiph_scenario_path)
    if hangup_reason is not None:
        query = query.where(Interaction.hangup_reason == hangup_reason)
    if rating is not None:
        query = query.where(Interaction.rating == rating)
    if type is not None:
        query = query.where(Interaction.type == type)

    if channel_name is not None:
        query = query.where(
            exists()
            .where(
                Channel.id == Interaction.channel_id,
                Channel.name.in_(channel_name),
            )
            .correlate(Interaction)
        )

    if tools_used is not None:
        query = query.where(Interaction.tools_used.overlap(tools_used))

    fo = FeedbackOption
    feedback_parts: list[Any] = []

    if feedback:
        texts_sq = (
            union_all(
                select(fo.ru.label("t")).where(fo.code.in_(feedback)),
                select(fo.uz.label("t")).where(fo.code.in_(feedback)),
            )
        ).subquery()
        in_sel = select(texts_sq.c.t)
        feedback_parts.append(
            or_(
                Interaction.feedback.in_(in_sel),
                exists()
                .where(
                    Message.interaction_id == Interaction.id,
                    Message.feedback.in_(in_sel),
                )
                .correlate(Interaction),
            )
        )

    if feedback_other:
        all_sq = union_all(select(fo.ru.label("t")), select(fo.uz.label("t"))).subquery()
        not_in_sel = select(all_sq.c.t)
        feedback_parts.append(
            or_(
                and_(
                    Interaction.feedback.isnot(None),
                    Interaction.feedback.notin_(not_in_sel),
                ),
                exists()
                .where(
                    Message.interaction_id == Interaction.id,
                    Message.feedback.isnot(None),
                    Message.feedback.notin_(not_in_sel),
                )
                .correlate(Interaction),
            )
        )

    if len(feedback_parts) == 1:
        query = query.where(feedback_parts[0])
    elif len(feedback_parts) == 2:
        query = query.where(or_(*feedback_parts))

    if message_content_search is not None:
        escaped_search = _escape_like(message_content_search)
        query = query.where(
            exists()
            .where(
                Message.interaction_id == Interaction.id,
                Message.content.ilike(f"%{escaped_search}%"),
            )
            .correlate(Interaction)
        )

    if (is_autoban is not None or is_autocensor is not None or is_rag is not None) and (
        dialog_type is None or dialog_type == DialogType.LLM
    ):
        query = query.join(LlmMeta, Interaction.id == LlmMeta.interaction_id)
        if is_autoban is not None:
            query = query.where(LlmMeta.is_autoban == is_autoban)
        if is_autocensor is not None:
            query = query.where(LlmMeta.is_autocensor == is_autocensor)
        if is_rag is not None:
            query = query.where(LlmMeta.is_rag == is_rag)

    qc_filters_active = any(v is not None for v in (tts_score, asr_score, script_score, ai_score, reviewer_id))
    if qc_filters_active:
        conditions: list[Any] = [InteractionQualityControl.interaction_id == Interaction.id]
        if tts_score is not None:
            conditions.append(InteractionQualityControl.tts_score.in_(tts_score))
        if asr_score is not None:
            conditions.append(InteractionQualityControl.asr_score.in_(asr_score))
        if script_score is not None:
            conditions.append(InteractionQualityControl.script_score.in_(script_score))
        if ai_score is not None:
            conditions.append(InteractionQualityControl.ai_score.in_(ai_score))
        if reviewer_id is not None:
            conditions.append(InteractionQualityControl.reviewer_id == reviewer_id)
        query = query.where(exists().where(*conditions).correlate(Interaction))

    return query
