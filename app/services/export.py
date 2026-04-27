"""Export service layer for dialog data XLSX generation."""

import json
import logging
import tempfile
from datetime import datetime
from typing import Any
from uuid import UUID

from openpyxl import Workbook
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db.models.enums import DialogType, EntityType, LanguageType, SourceType, SpeakerRole
from app.infra.db.repositories.interaction import InteractionRepository

logger = logging.getLogger(__name__)

XLSX_COLUMNS = [
    "timestamp",
    "sender_id",
    "dialog ID",
    "sender",
    "pharse",
    "Censor",
    "Suggest",
    "Link",
    "tool1",
    "tool1_responce",
    "tool2",
    "tool2_responce",
    "tool3",
    "tool3_responce",
    "tool4",
    "tool4_responce",
    "tool5",
    "tool5_responce",
    "thougts",
    "Feedback",
    "Feedback text",
]


def _decode_json_string(value: Any) -> Any:
    """Decode a JSON string, handling unicode escapes. Returns original value if not a string."""
    if isinstance(value, str):
        try:
            return json.loads(value)
        except (json.JSONDecodeError, ValueError):
            return value
    return value


def _extract_suggest(meta_items: list[dict[str, Any]]) -> str:
    """Extract Suggest field from message meta_data items where type='suggestions'."""
    for item in meta_items:
        if item.get("type") == "suggestions":
            data = _decode_json_string(item.get("data", ""))
            if isinstance(data, dict) and "data" in data:
                inner = data["data"]
                if isinstance(inner, list):
                    values = [str(entry.get("value", "")) for entry in inner if isinstance(entry, dict)]
                    return f"list[{'/'.join(values)}]"
            if isinstance(data, list):
                values = [str(entry.get("value", "")) for entry in data if isinstance(entry, dict)]
                return f"list[{'/'.join(values)}]"
    return ""


def _extract_link(meta_items: list[dict[str, Any]]) -> str:
    """Extract Link field from message meta_data items where type='links'."""
    for item in meta_items:
        if item.get("type") == "links":
            data = _decode_json_string(item.get("data", ""))
            if isinstance(data, dict) and "data" in data:
                return json.dumps(data["data"], ensure_ascii=False)
            if isinstance(data, list):
                return json.dumps(data, ensure_ascii=False)
            if isinstance(data, str):
                return data
            return json.dumps(data, ensure_ascii=False)
    return ""


def _extract_tools(meta_items: list[dict[str, Any]]) -> list[tuple[str, str]]:
    """Extract tool type/data pairs from meta_data items (not suggestions/links), up to 5."""
    tools: list[tuple[str, str]] = []
    for item in meta_items:
        item_type = item.get("type", "")
        if item_type in ("suggestions", "links"):
            continue
        data = _decode_json_string(item.get("data", ""))
        if not isinstance(data, str):
            data = json.dumps(data, ensure_ascii=False)
        tools.append((str(item_type), data))
        if len(tools) >= 5:
            break
    return tools


def _resolve_sender_id(
    role: SpeakerRole | None,
    interaction_meta_data: dict[str, Any] | None,
    interaction_id: UUID,
    message_meta_data: Any,
) -> str | None:
    """Resolve sender_id based on message role.

    - USER/BOT: interaction.meta_data->>'user_id', fallback to interaction.id
    - OPERATOR: message.meta_data operator_id, or None
    """
    if role in (SpeakerRole.USER, SpeakerRole.BOT):
        if isinstance(interaction_meta_data, dict) and "user_id" in interaction_meta_data:
            return str(interaction_meta_data["user_id"])
        return str(interaction_id)

    if role == SpeakerRole.OPERATOR:
        if isinstance(message_meta_data, dict):
            op_id = message_meta_data.get("operator_id")
            if op_id is not None:
                return str(op_id)
        if isinstance(message_meta_data, list):
            for entry in message_meta_data:
                if isinstance(entry, dict) and "operator_id" in entry:
                    return str(entry["operator_id"])
        return None

    return None


def _get_meta_items(meta_data: Any) -> list[dict[str, Any]]:
    """Normalize message meta_data to a list of dicts for extraction."""
    if isinstance(meta_data, list):
        return [item for item in meta_data if isinstance(item, dict)]
    if isinstance(meta_data, dict):
        return [meta_data]
    return []


def build_export_row(
    message: "Any",
    interaction_id: UUID,
    interaction_meta_data: dict[str, Any] | None,
    ai_reasoning: str | None,
) -> list[Any]:
    """Build a single XLSX row from a message and its interaction context."""
    meta_items = _get_meta_items(message.meta_data)
    role: SpeakerRole | None = message.role

    sender_id = _resolve_sender_id(role, interaction_meta_data, interaction_id, message.meta_data)

    suggest = _extract_suggest(meta_items)
    link = _extract_link(meta_items)
    tools = _extract_tools(meta_items)

    row: list[Any] = [
        message.message_time.isoformat() if isinstance(message.message_time, datetime) else str(message.message_time),
        sender_id,
        str(interaction_id),
        role.value if role else None,
        message.content,
        "",  # Censor - always empty
        suggest,
        link,
    ]

    for i in range(5):
        if i < len(tools):
            row.append(tools[i][0])
            row.append(tools[i][1])
        else:
            row.append("")
            row.append("")

    row.append(ai_reasoning)
    row.append(message.rating)
    row.append(message.feedback)

    return row


class ExportService:
    """Service for exporting dialog data to XLSX."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._repo = InteractionRepository(session)

    async def export_dialogs_xlsx(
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
    ) -> tempfile.SpooledTemporaryFile[bytes]:
        """Fetch interactions with messages/QC and write XLSX to a spooled temp file.

        Caller must close the returned file after the response is sent.
        """
        wb = Workbook(write_only=True)
        ws = wb.create_sheet("Sheet", 0)
        ws.append(XLSX_COLUMNS)

        async for interaction in self._repo.get_for_export(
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
            duration_min=duration_min,
            duration_max=duration_max,
            is_rag=is_rag,
            is_transfered_to_operator=is_transfered_to_operator,
            channel_name=channel_name,
            tools_used=tools_used,
            feedback=feedback,
            feedback_other=feedback_other,
            message_content_search=message_content_search,
            aiph_scenario_path=aiph_scenario_path,
            hangup_reason=hangup_reason,
            rating=rating,
            tts_score=tts_score,
            asr_score=asr_score,
            script_score=script_score,
            ai_score=ai_score,
            reviewer_id=reviewer_id,
            type=type,
            is_empty=is_empty,
        ):
            ai_reasoning: str | None = None
            if interaction.quality_controls:
                ai_reasoning = interaction.quality_controls[0].ai_reasoning

            # Same ordering key as Interaction.messages (message_time, id).
            sorted_messages = sorted(interaction.messages, key=lambda m: (m.message_time, m.id))

            for message in sorted_messages:
                row = build_export_row(
                    message=message,
                    interaction_id=interaction.id,
                    interaction_meta_data=interaction.meta_data,
                    ai_reasoning=ai_reasoning,
                )
                ws.append(row)

        tmp = tempfile.SpooledTemporaryFile(max_size=8 * 1024 * 1024, mode="w+b")
        wb.save(tmp)
        tmp.seek(0)
        return tmp
