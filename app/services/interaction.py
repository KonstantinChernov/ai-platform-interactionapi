"""Interaction service layer for business logic."""

import json
from collections.abc import Sequence
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db.models.enums import CrmType, DialogType, EntityType, LanguageType, SourceType, SpeakerRole
from app.infra.db.repositories.interaction import InteractionRepository
from app.infra.db.session import async_session_factory
from app.schemas.channel import ChannelResponse
from app.schemas.interaction import (
    DeltamMetaResponse,
    DurationInfo,
    GenesysMetaResponse,
    InteractionDetailResponse,
    InteractionListResponse,
    InteractionShortResponse,
    LlmMetaResponse,
    MessageResponse,
    ProjectShortResponse,
    QualityControlResponse,
    RasaMetaResponse,
    ScoreInfo,
)
from app.services.metadata_normalizer import normalize_llm_message_metadata


def _try_parse_json(data: Any) -> Any:
    if isinstance(data, str):
        try:
            return json.loads(data)
        except (json.JSONDecodeError, ValueError):
            return data
    return data


def _extract_reply_actions_from_events(
    events: list[dict[str, Any]] | None,
) -> dict[str, dict[str, Any]]:
    """Build aiph_message_id -> {links: parsed, suggestions: parsed} from events.

    Scans two event sources:
    1. "ChatObject sent" (transport-layer, snake_case keys):
       - object_type "ai_message": uuid -> reply_id mapping
       - object_type "reply_action" with type "links"/"suggestions": reply_id -> parsed payload
    2. "Action published" (dialog-manager, camelCase keys):
       - replyAction with type "links"/"suggestions": replyId -> parsed payload
       - replyAiMessageToChat: uuid -> replyId mapping

    ChatObject sent data takes priority; Action published fills gaps.
    """
    if not events:
        return {}

    reply_actions: dict[str, dict[str, Any]] = {}
    uuid_to_reply_id: dict[str, str] = {}

    for evt in events:
        if not isinstance(evt, dict):
            continue
        name = evt.get("name", "")
        payload = evt.get("payload")
        if not isinstance(payload, dict):
            continue

        if name == "ChatObject sent":
            chat_obj = payload.get("chat_object")
            if not isinstance(chat_obj, dict):
                continue

            obj_type = chat_obj.get("object_type", "")
            reply_id = chat_obj.get("reply_id", "")

            if obj_type == "ai_message" and reply_id:
                uuid_val = chat_obj.get("uuid", "")
                if uuid_val:
                    uuid_to_reply_id[uuid_val] = reply_id

            elif obj_type == "reply_action" and reply_id:
                action_type = chat_obj.get("type", "")
                if action_type in ("links", "suggestions"):
                    raw_payload = chat_obj.get("payload", "")
                    parsed = _try_parse_json(raw_payload)
                    reply_actions.setdefault(reply_id, {})[action_type] = parsed

        elif name == "Action published":
            action = payload.get("action")
            if not isinstance(action, dict):
                continue

            reply_id_obj = action.get("replyId")
            reply_id = ""
            if isinstance(reply_id_obj, dict):
                reply_id = reply_id_obj.get("value", "")
            elif isinstance(reply_id_obj, str):
                reply_id = reply_id_obj

            if not reply_id:
                continue

            reply_action = action.get("replyAction")
            if isinstance(reply_action, dict):
                action_type = reply_action.get("type", "")
                if action_type in ("links", "suggestions"):
                    raw_payload = reply_action.get("payload", "")
                    parsed = _try_parse_json(raw_payload)
                    reply_actions.setdefault(reply_id, {}).setdefault(action_type, parsed)

            ai_msg = action.get("replyAiMessageToChat")
            if isinstance(ai_msg, dict):
                uuid_obj = ai_msg.get("uuid")
                uuid_val = ""
                if isinstance(uuid_obj, dict):
                    uuid_val = uuid_obj.get("value", "")
                elif isinstance(uuid_obj, str):
                    uuid_val = uuid_obj
                if uuid_val:
                    uuid_to_reply_id.setdefault(uuid_val, reply_id)

    result: dict[str, dict[str, Any]] = {}
    for uuid_val, rid in uuid_to_reply_id.items():
        if rid in reply_actions:
            result[uuid_val] = reply_actions[rid]

    return result


class InteractionNotFoundError(Exception):
    """Raised when interaction is not found."""

    def __init__(self, interaction_id: UUID) -> None:
        self.interaction_id = interaction_id
        super().__init__(f"Interaction with id {interaction_id} not found")


class InteractionService:
    """Service layer for interaction operations."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._repo = InteractionRepository(session, session_factory=async_session_factory)

    async def get_interaction(self, interaction_id: UUID) -> InteractionDetailResponse:
        """Get an interaction by ID with full details (metas loaded based on project)."""
        interaction = await self._repo.get_by_id_with_details(interaction_id)
        if interaction is None:
            raise InteractionNotFoundError(interaction_id)
        return self._to_detail_response(interaction)

    async def get_filter_options(
        self,
        **filter_kwargs: Any,
    ) -> dict[str, Any]:
        """Fetch available filter option values, scoped by all active filters."""
        return await self._repo.get_filter_options(**filter_kwargs)

    async def list_interactions(
        self,
        offset: int = 0,
        limit: int = 20,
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
    ) -> InteractionListResponse:
        """Get paginated list of all interactions (RASA + LLM) with optional filters."""
        filter_kwargs: dict[str, Any] = {
            "dialog_type": dialog_type,
            "project_id": project_id,
            "channel_id": channel_id,
            "start_date": start_date,
            "end_date": end_date,
            "phone_number": phone_number,
            "status": status,
            "source": source,
            "result_call": result_call,
            "is_autoban": is_autoban,
            "is_autocensor": is_autocensor,
            "language": language,
            "dialog_length": dialog_length,
            "dialog_length_min": dialog_length_min,
            "dialog_length_max": dialog_length_max,
            "duration_min": duration_min,
            "duration_max": duration_max,
            "is_rag": is_rag,
            "is_transfered_to_operator": is_transfered_to_operator,
            "channel_name": channel_name,
            "tools_used": tools_used,
            "feedback": feedback,
            "feedback_other": feedback_other,
            "message_content_search": message_content_search,
            "aiph_scenario_path": aiph_scenario_path,
            "hangup_reason": hangup_reason,
            "rating": rating,
            "tts_score": tts_score,
            "asr_score": asr_score,
            "script_score": script_score,
            "ai_score": ai_score,
            "reviewer_id": reviewer_id,
            "type": type,
            "is_empty": is_empty,
        }
        interactions = await self._repo.get_list(offset=offset, limit=limit, **filter_kwargs)
        total = await self._repo.get_total_count(**filter_kwargs)
        stats = await self._repo.get_interaction_stats([i.id for i in interactions])
        return InteractionListResponse(
            items=[self._to_short_response(i, stats.get(i.id, {})) for i in interactions],
            total=total,
            offset=offset,
            limit=limit,
        )

    @staticmethod
    def _is_collection_project(channels: "Any") -> bool:
        """Check if any channel name contains 'collection' (case-insensitive)."""
        if not channels:
            return False
        return any("collection" in getattr(ch, "name", "").lower() for ch in channels)

    def _to_project_short_response(self, project: "Any") -> ProjectShortResponse:
        """Convert ORM project to ProjectShortResponse with computed feature flags."""
        is_collection = self._is_collection_project(project.channels)
        return ProjectShortResponse(
            id=project.id,
            name=project.name,
            has_quality_control=is_collection,
            has_annotations=is_collection,
        )

    @staticmethod
    def _extract_score_and_annotator(
        quality_controls: "Sequence[Any]",
    ) -> tuple[ScoreInfo | None, UUID | None]:
        """Extract score and annotator_id from the first quality control record."""
        if not quality_controls:
            return None, None
        qc = quality_controls[0]
        score = ScoreInfo(
            tts=float(qc.tts_score) if qc.tts_score is not None else None,
            asr=float(qc.asr_score) if qc.asr_score is not None else None,
            script=float(qc.script_score) if qc.script_score is not None else None,
        )
        return score, qc.reviewer_id

    def _to_short_response(
        self, interaction: "object", stats: dict[str, Any] | None = None
    ) -> InteractionShortResponse:
        """Convert Interaction ORM model to InteractionShortResponse."""
        from app.infra.db.models.interaction import Interaction

        i = interaction
        if not isinstance(i, Interaction):
            raise TypeError("Expected Interaction model")

        duration_info = DurationInfo(
            phrase_count=i.dialog_length,
            duration_seconds=i.duration,
        )
        score, annotator_id = self._extract_score_and_annotator(i.quality_controls)
        s = stats or {}

        return InteractionShortResponse(
            id=i.id,
            type=i.type,
            source=i.source,
            status=i.status,
            start_time=i.start_time,
            end_time=i.end_time,
            duration=i.duration,
            dialog_length=i.dialog_length,
            phone_number=i.phone_number,
            delivery_id=i.delivery_id,
            aiph_scenario_path=i.aiph_scenario_path,
            hangup_reason=i.hangup_reason,
            result_call=i.result_call,
            rating=i.rating,
            feedback=i.feedback,
            is_empty=i.is_empty,
            is_problem=i.is_problem,
            is_error=i.is_error,
            is_transfered_to_operator=i.is_transfered_to_operator,
            language=i.language,
            project_id=i.project_id,
            channel_id=i.channel_id,
            channel_name=i.channel.name if i.channel else None,
            created_at=i.created_at,
            duration_info=duration_info,
            score=score,
            annotator_id=annotator_id,
            tools_used=i.tools_used,
            likes_count=s.get("likes_count", 0),
            dislikes_count=s.get("dislikes_count", 0),
            question=s.get("question"),
        )

    @staticmethod
    def _compute_message_stats(messages: "Sequence[Any]") -> dict[str, Any]:
        """Compute likes_count, dislikes_count, and question from loaded messages."""
        likes = 0
        dislikes = 0
        question: str | None = None
        earliest_user_time = None
        for m in messages:
            if m.rating == "LIKE":
                likes += 1
            elif m.rating == "DISLIKE":
                dislikes += 1
            if m.role == SpeakerRole.USER and (earliest_user_time is None or m.message_time < earliest_user_time):
                earliest_user_time = m.message_time
                question = m.content
        return {"likes_count": likes, "dislikes_count": dislikes, "question": question}

    @staticmethod
    def _build_message_responses(
        messages: "Sequence[Any]",
        is_llm: bool,
        events: list[dict[str, Any]] | None = None,
    ) -> list[MessageResponse]:
        """Build MessageResponse list, applying LLM metadata normalization when needed."""
        if not is_llm:
            return [MessageResponse.model_validate(m) for m in messages]

        enrichment = _extract_reply_actions_from_events(events) if events else {}

        result: list[MessageResponse] = []
        for m in messages:
            raw_meta = m.meta_data

            if m.role == SpeakerRole.BOT and m.aiph_message_id:
                extra = enrichment.get(str(m.aiph_message_id), {})
                if extra:
                    if isinstance(raw_meta, list):
                        existing_types = {e.get("type") for e in raw_meta if isinstance(e, dict)}
                        for action_type, data in extra.items():
                            if action_type not in existing_types:
                                raw_meta = [*raw_meta, {"type": action_type, "data": data}]
                    elif raw_meta is None:
                        raw_meta = [{"type": k, "data": v} for k, v in extra.items()]

            result.append(
                MessageResponse(
                    id=m.id,
                    aiph_message_id=m.aiph_message_id,
                    message_time=m.message_time,
                    role=m.role,
                    content=m.content,
                    meta_data=normalize_llm_message_metadata(raw_meta),
                    feedback=m.feedback,
                    rating=m.rating,
                )
            )
        return result

    def _to_detail_response(self, interaction: "object") -> InteractionDetailResponse:
        """Convert Interaction model to InteractionDetailResponse (metas based on project)."""
        from app.infra.db.models.interaction import Interaction

        i = interaction
        if not isinstance(i, Interaction):
            raise TypeError("Expected Interaction model")

        deltam_meta = None
        genesys_meta = None
        if i.project.crm == CrmType.DELTAM and i.deltam_meta:
            deltam_meta = DeltamMetaResponse.model_validate(i.deltam_meta)
        elif i.project.crm == CrmType.GENESYS and i.genesys_meta:
            genesys_meta = GenesysMetaResponse.model_validate(i.genesys_meta)

        rasa_meta = None
        llm_meta = None
        if i.project.dialog_type == DialogType.RASA and i.rasa_meta:
            rasa_meta = RasaMetaResponse.model_validate(i.rasa_meta)
        elif i.project.dialog_type == DialogType.LLM and i.llm_meta:
            llm_meta = LlmMetaResponse.model_validate(i.llm_meta)

        duration_info = DurationInfo(
            phrase_count=i.dialog_length,
            duration_seconds=i.duration,
        )
        score, annotator_id = self._extract_score_and_annotator(i.quality_controls)
        msg_stats = self._compute_message_stats(i.messages)
        is_llm = i.project.dialog_type == DialogType.LLM
        messages = self._build_message_responses(
            i.messages,
            is_llm,
            events=i.events,  # type: ignore[arg-type]
        )

        return InteractionDetailResponse(
            id=i.id,
            type=i.type,
            source=i.source,
            dialog_type=i.project.dialog_type.value if i.project.dialog_type else None,
            crm_type=i.crm_type.value if i.crm_type else None,
            project_id=i.project_id,
            channel_id=i.channel_id,
            aiph_call_id=i.aiph_call_id,
            aiph_rps_id=i.aiph_rps_id,
            aiph_rasa_id=i.aiph_rasa_id,
            aiph_scenario_path=i.aiph_scenario_path,
            aiph_channel=i.aiph_channel,
            status=i.status,
            meta_data=i.meta_data,
            metric_steps=i.metric_steps,
            events=i.events,
            start_time=i.start_time,
            end_time=i.end_time,
            audio_url=i.audio_url,
            hangup_reason=i.hangup_reason,
            result_call=i.result_call,
            duration=i.duration,
            dialog_length=i.dialog_length,
            phone_number=i.phone_number,
            payload_name=i.payload_name,
            delivery_id=i.delivery_id,
            is_interrupted=i.is_interrupted,
            is_fallback=i.is_fallback,
            is_empty=i.is_empty,
            is_problem=i.is_problem,
            is_error=i.is_error,
            is_transfered_to_operator=i.is_transfered_to_operator,
            language=i.language,
            error_type=i.error_type,
            error_message=i.error_message,
            created_at=i.created_at,
            updated_at=i.updated_at,
            rating=i.rating,
            feedback=i.feedback,
            feedback_created_at=i.feedback_created_at,
            feedback_updated_at=i.feedback_updated_at,
            duration_info=duration_info,
            score=score,
            annotator_id=annotator_id,
            tools_used=i.tools_used,
            likes_count=msg_stats["likes_count"],
            dislikes_count=msg_stats["dislikes_count"],
            question=msg_stats["question"],
            messages=messages,
            quality_controls=[QualityControlResponse.model_validate(qc) for qc in i.quality_controls],
            project=self._to_project_short_response(i.project),
            channel=ChannelResponse.model_validate(i.channel) if i.channel else None,
            deltam_meta=deltam_meta,
            genesys_meta=genesys_meta,
            rasa_meta=rasa_meta,
            llm_meta=llm_meta,
        )
