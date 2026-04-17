"""Schemas for dialog export endpoint."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.infra.db.models.enums import DialogType, EntityType, LanguageType, SourceType


class ExportDialogsFilterParams(BaseModel):
    """Filter parameters for dialog export (mirrors InteractionFilterParamsFull)."""

    project_id: UUID | None = Field(default=None, description="Filter by project ID")
    channel_id: UUID | None = Field(default=None, description="Filter by channel ID")
    start_date: datetime | None = Field(default=None, description="Filter by start_time >= start_date")
    end_date: datetime | None = Field(default=None, description="Filter by start_time <= end_date")
    phone_number: str | None = Field(
        default=None, max_length=50, description="Filter by phone number (partial freetext search, case-insensitive)"
    )
    status: str | None = Field(default=None, max_length=50, description="Filter by status")
    source: SourceType | None = Field(default=None, description="Filter by source (ROBOT/OPERATOR)")
    result_call: list[str] | None = Field(default=None, description="Filter by result_call (multi-select, exact match)")
    dialog_type: DialogType | None = Field(default=None, description="Filter by dialog type (RASA/LLM)")
    type: EntityType | None = Field(default=None, description="Filter by entity type (VOICE/CHAT)")
    is_autoban: bool | None = Field(default=None, description="Filter by autoban flag (LLM only)")
    is_autocensor: bool | None = Field(default=None, description="Filter by autocensor flag (LLM only)")
    language: LanguageType | None = Field(default=None, description="Filter by language (RU/UZ)")
    dialog_length: int | None = Field(default=None, ge=0, description="Filter by exact dialog_length value")
    dialog_length_min: int | None = Field(
        default=None, ge=0, description="Filter by minimum dialog_length (phrase count)"
    )
    dialog_length_max: int | None = Field(
        default=None, ge=0, description="Filter by maximum dialog_length (phrase count)"
    )
    duration_min: int | None = Field(default=None, ge=0, description="Filter by minimum duration (seconds)")
    duration_max: int | None = Field(default=None, ge=0, description="Filter by maximum duration (seconds)")
    is_rag: bool | None = Field(default=None, description="Filter by RAG flag (LLM only)")
    is_transfered_to_operator: bool | None = Field(default=None, description="Filter by transferred to operator flag")
    channel_name: list[str] | None = Field(
        default=None,
        description="Filter by channel name (multi-select, exact match against channel.name)",
    )
    tools_used: list[str] | None = Field(
        default=None,
        description="Filter by tools used (multi-select, interactions using ANY of the specified tools)",
    )
    feedback: list[str] | None = Field(
        default=None,
        description="Filter by predefined feedback codes (multi-select); matches stored text via feedback_options",
    )
    feedback_other: bool = Field(
        default=False,
        description="When true, include rows with feedback outside predefined ru/uz (same semantics as list)",
    )
    message_content_search: str | None = Field(
        default=None,
        description="Search interactions by message content (case-insensitive partial match)",
    )
    aiph_scenario_path: str | None = Field(
        default=None, max_length=500, description="Filter by scenario path (exact match)"
    )
    hangup_reason: str | None = Field(default=None, max_length=100, description="Filter by hang up reason (User/Robot)")
    rating: str | None = Field(
        default=None,
        max_length=10,
        description="Filter by interaction.rating (interaction-level freetext, exact match; not message LIKE/DISLIKE)",
    )
    tts_score: list[int] | None = Field(
        default=None, description="Filter by TTS score (multi-select: 1=Bad, 2=Okay, 3=Good)"
    )
    asr_score: list[int] | None = Field(
        default=None, description="Filter by ASR score (multi-select: 1=Bad, 2=Okay, 3=Good)"
    )
    script_score: list[int] | None = Field(
        default=None, description="Filter by Script score (multi-select: 1=Bad, 2=Okay, 3=Good)"
    )
    ai_score: list[int] | None = Field(
        default=None, description="Filter by AI score (multi-select: 1=Bad, 2=Okay, 3=Good)"
    )
    reviewer_id: UUID | None = Field(default=None, description="Filter by annotator/reviewer ID")
