"""Schemas for dialog export endpoint."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.infra.db.models.enums import DialogType, LanguageType, SourceType


class ExportDialogsFilterParams(BaseModel):
    """Filter parameters for dialog export (mirrors InteractionFilterParamsFull)."""

    project_id: UUID | None = Field(default=None, description="Filter by project ID")
    channel_id: UUID | None = Field(default=None, description="Filter by channel ID")
    start_date: datetime | None = Field(default=None, description="Filter by start_time >= start_date")
    end_date: datetime | None = Field(default=None, description="Filter by start_time <= end_date")
    phone_number: str | None = Field(default=None, max_length=50, description="Filter by phone number (exact match)")
    status: str | None = Field(default=None, max_length=50, description="Filter by status")
    source: SourceType | None = Field(default=None, description="Filter by source (ROBOT/OPERATOR)")
    result_call: str | None = Field(default=None, description="Filter by result_call (partial match)")
    dialog_type: DialogType | None = Field(default=None, description="Filter by dialog type (RASA/LLM)")
    is_autoban: bool | None = Field(default=None, description="Filter by autoban flag (LLM only)")
    is_autocensor: bool | None = Field(default=None, description="Filter by autocensor flag (LLM only)")
    language: LanguageType | None = Field(default=None, description="Filter by language (RU/UZ)")
    dialog_length: int | None = Field(default=None, ge=0, description="Filter by exact dialog_length value")
    is_rag: bool | None = Field(default=None, description="Filter by RAG flag (LLM only)")
    is_transfered_to_operator: bool | None = Field(default=None, description="Filter by transferred to operator flag")
    message_content_search: str | None = Field(
        default=None,
        description="Search interactions by message content (case-insensitive partial match)",
    )
