"""Interaction schemas for API request/response."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field, field_serializer, field_validator

from app.infra.db.models.enums import EntityType, LanguageType, SourceType, SpeakerRole
from app.schemas.channel import ChannelResponse
from app.utils.case_convert import convert_keys_to_snake_case


class InteractionFilterParams(BaseModel):
    """Filter parameters for interaction queries."""

    project_id: UUID | None = Field(default=None, description="Filter by project ID")
    channel_id: UUID | None = Field(default=None, description="Filter by channel ID")
    start_date: datetime | None = Field(default=None, description="Filter by start_time >= start_date")
    end_date: datetime | None = Field(
        default=None,
        description="Filter by start_time < end_date + 1 day (inclusive-date semantics: all interactions on end_date are included)",
    )
    phone_number: str | None = Field(
        default=None, max_length=50, description="Filter by phone number (partial freetext search, case-insensitive)"
    )
    status: str | None = Field(default=None, max_length=50, description="Filter by status")
    source: SourceType | None = Field(default=None, description="Filter by source (ROBOT/OPERATOR)")
    result_call: list[str] | None = Field(default=None, description="Filter by result_call (multi-select, exact match)")
    aiph_scenario_path: str | None = Field(
        default=None, max_length=500, description="Filter by scenario path (exact match)"
    )
    hangup_reason: str | None = Field(default=None, max_length=100, description="Filter by hang up reason (User/Robot)")
    rating: str | None = Field(
        default=None,
        max_length=10,
        description="Filter by interaction.rating (interaction-level freetext, exact match; not message LIKE/DISLIKE)",
    )
    dialog_length_min: int | None = Field(
        default=None, ge=0, description="Filter by minimum dialog_length (phrase count)"
    )
    dialog_length_max: int | None = Field(
        default=None, ge=0, description="Filter by maximum dialog_length (phrase count)"
    )
    duration_min: int | None = Field(default=None, ge=0, description="Filter by minimum duration (seconds)")
    duration_max: int | None = Field(default=None, ge=0, description="Filter by maximum duration (seconds)")
    tts_score: list[int] | None = Field(
        default=None, description="Filter by TTS score values (multi-select: 1=Bad, 2=Okay, 3=Good)"
    )
    asr_score: list[int] | None = Field(
        default=None, description="Filter by ASR score values (multi-select: 1=Bad, 2=Okay, 3=Good)"
    )
    script_score: list[int] | None = Field(
        default=None, description="Filter by Script score values (multi-select: 1=Bad, 2=Okay, 3=Good)"
    )
    ai_score: list[int] | None = Field(
        default=None, description="Filter by AI score values (multi-select: 1=Bad, 2=Okay, 3=Good)"
    )
    reviewer_id: UUID | None = Field(default=None, description="Filter by annotator/reviewer ID")


class RasaInteractionFilterParams(InteractionFilterParams):
    """Filter parameters for RASA interaction queries."""

    pass


class InteractionFilterParamsFull(InteractionFilterParams):
    """Filter parameters for unified interaction queries (RASA + LLM)."""

    type: EntityType | None = Field(default=None, description="Filter by entity type (VOICE/CHAT)")
    is_autoban: bool | None = Field(default=None, description="Filter by autoban flag (LLM only)")
    is_autocensor: bool | None = Field(default=None, description="Filter by autocensor flag (LLM only)")
    language: LanguageType | None = Field(default=None, description="Filter by language (RU/UZ)")
    dialog_length: int | None = Field(default=None, ge=0, description="Filter by exact dialog_length value")
    is_rag: bool | None = Field(default=None, description="Filter by RAG flag (LLM only)")
    is_transfered_to_operator: bool | None = Field(default=None, description="Filter by transferred to operator flag")
    is_empty: bool = Field(
        default=False,
        description="When false (default), exclude empty dialogs. When true, return all including empty ones.",
    )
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
        description="Filter by predefined feedback codes (multi-select, e.g. normal.1); "
        "matches stored text against ru OR uz for each code on interaction.feedback OR message.feedback",
    )
    feedback_other: bool = Field(
        default=False,
        description="When true, include rows where interaction or message feedback is outside predefined ru/uz",
    )
    message_content_search: str | None = Field(
        default=None,
        description="Search interactions by message content (case-insensitive partial match)",
    )


class DurationInfo(BaseModel):
    """Combined duration information (phrase count + duration in seconds)."""

    phrase_count: int = Field(..., description="Number of phrases/messages in the dialog")
    duration_seconds: int | None = Field(default=None, description="Duration in seconds")


class ScoreInfo(BaseModel):
    """Quality control scores (TTS, ASR, Script)."""

    tts: float | None = Field(default=None, description="TTS score")
    asr: float | None = Field(default=None, description="ASR score")
    script: float | None = Field(default=None, description="Script score")


class InteractionShortResponse(BaseModel):
    """Short interaction response for list endpoints."""

    id: UUID = Field(..., description="Interaction unique identifier")
    type: EntityType = Field(..., description="Entity type (VOICE/CHAT)")
    source: SourceType = Field(..., description="Source type (ROBOT/OPERATOR)")
    status: str | None = Field(default=None, description="Interaction status")
    start_time: datetime | None = Field(default=None, description="Start time")
    end_time: datetime | None = Field(default=None, description="End time")
    duration: int | None = Field(default=None, description="Duration in seconds")
    dialog_length: int = Field(default=0, description="Number of messages in the dialog")
    phone_number: str | None = Field(default=None, description="Phone number")
    delivery_id: str | None = Field(default=None, description="Delivery ID")
    aiph_scenario_path: str | None = Field(default=None, description="Scenario name (AIPH scenario path)")
    hangup_reason: str | None = Field(default=None, description="Hang up reason (User/Robot)")
    result_call: str | None = Field(default=None, description="Call result")
    rating: str | None = Field(default=None, description="Rating")
    feedback: str | None = Field(default=None, description="Feedback")
    is_empty: bool = Field(default=False, description="Empty dialog flag")
    is_problem: bool = Field(default=False, description="Problem flag")
    is_error: bool = Field(default=False, description="Error flag")
    is_transfered_to_operator: bool = Field(default=False, description="Transferred to operator flag")
    language: LanguageType | None = Field(default=None, description="Interaction language (RU/UZ)")
    project_id: UUID = Field(..., description="Project ID")
    channel_id: UUID | None = Field(default=None, description="Channel ID")
    channel_name: str | None = Field(default=None, description="Channel name (from related channel record)")
    created_at: datetime = Field(..., description="Creation timestamp")
    duration_info: DurationInfo = Field(..., description="Combined duration (phrase count + seconds)")
    score: ScoreInfo | None = Field(default=None, description="Quality control scores (TTS/ASR/Script)")
    annotator_id: UUID | None = Field(default=None, description="Reviewer/annotator ID from quality control")
    tools_used: list[str] = Field(default_factory=list, description="List of tools used during the interaction")
    likes_count: int = Field(default=0, description="Total count of LIKE ratings from messages")
    dislikes_count: int = Field(default=0, description="Total count of DISLIKE ratings from messages")
    question: str | None = Field(default=None, description="Content of the first USER message in the interaction")

    model_config = {"from_attributes": True}


class InteractionListResponse(BaseModel):
    """Paginated list of interactions."""

    items: list[InteractionShortResponse]
    total: int = Field(..., description="Total number of interactions", ge=0)
    offset: int = Field(..., description="Current offset", ge=0)
    limit: int = Field(..., description="Current limit", ge=1)


class MessageResponse(BaseModel):
    """Message response schema."""

    id: int = Field(..., description="Message unique identifier")
    aiph_message_id: UUID | None = Field(default=None, description="AIPH message UUID identifier")
    message_time: datetime = Field(..., description="Message timestamp")
    role: SpeakerRole | None = Field(default=None, description="Speaker role")
    content: str | None = Field(default=None, description="Message content")
    meta_data: dict[str, Any] | list[dict[str, Any]] | None = Field(default=None, description="Message metadata")
    feedback: str | None = Field(default=None, description="Message feedback")
    rating: str | None = Field(default=None, description="Message rating")

    @field_serializer("message_time")
    def _serialize_message_time(self, v: datetime) -> str:
        return v.isoformat(timespec="milliseconds")

    @field_validator("meta_data", mode="before")
    @classmethod
    def _snake_case_meta_data(cls, v: Any) -> Any:
        return convert_keys_to_snake_case(v)

    model_config = {"from_attributes": True}


class QualityControlResponse(BaseModel):
    """Quality control response schema."""

    id: int = Field(..., description="Quality control unique identifier")
    reviewer_id: UUID | None = Field(default=None, description="Reviewer ID")

    asr_score: float | None = Field(default=None, description="ASR score")
    asr_comment: str | None = Field(default=None, description="ASR comment")
    asr_select: float | None = Field(default=None, description="ASR select")

    tts_score: float | None = Field(default=None, description="TTS score")
    tts_comment: str | None = Field(default=None, description="TTS comment")
    tts_select: float | None = Field(default=None, description="TTS select")
    tts_error_type: str | None = Field(default=None, description="TTS error type")
    tts_error_comment: str | None = Field(default=None, description="TTS error comment")
    tts_variable_handling: bool = Field(..., description="TTS variable handling flag")
    missing_tts_variables: dict[str, Any] | None = Field(default=None, description="Missing TTS variables")

    @field_validator("missing_tts_variables", mode="before")
    @classmethod
    def _snake_case_missing_tts_variables(cls, v: Any) -> Any:
        return convert_keys_to_snake_case(v)

    script_score: float | None = Field(default=None, description="Script score")
    script_comment: str | None = Field(default=None, description="Script comment")
    script_select: float | None = Field(default=None, description="Script select")
    script_error_type: str | None = Field(default=None, description="Script error type")
    script_error_comment: str | None = Field(default=None, description="Script error comment")
    scenario_issue: bool | None = Field(default=None, description="Scenario issue flag")
    scenario_issue_details: str | None = Field(default=None, description="Scenario issue details")

    ai_score: float | None = Field(default=None, description="AI score")
    ai_reasoning: str | None = Field(default=None, description="AI reasoning")

    call_result_correct: bool = Field(..., description="Call result correct flag")
    is_missing_greeting_farewell: bool = Field(..., description="Missing greeting/farewell flag")
    manual_comments: str | None = Field(default=None, description="Manual comments")

    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = {"from_attributes": True}


class RasaMetaResponse(BaseModel):
    """RASA meta response schema."""

    id: int = Field(..., description="RASA meta unique identifier")
    rasa_steps: dict[str, Any] | None = Field(default=None, description="RASA steps data")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    @field_validator("rasa_steps", mode="before")
    @classmethod
    def _snake_case_rasa_steps(cls, v: Any) -> Any:
        return convert_keys_to_snake_case(v)

    model_config = {"from_attributes": True}


class LlmMetaResponse(BaseModel):
    """LLM meta response schema."""

    id: int = Field(..., description="LLM meta unique identifier")
    is_autoban: bool = Field(..., description="Autoban flag")
    is_autocensor: bool = Field(..., description="Autocensor flag")
    is_rag: bool = Field(default=False, description="RAG flag")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = {"from_attributes": True}


class DeltamMetaResponse(BaseModel):
    """DeltaM CRM meta response schema."""

    id: int = Field(..., description="DeltaM meta unique identifier")
    loan_id: str | None = Field(default=None, description="Loan ID")
    loan_name: str | None = Field(default=None, description="Loan name")
    loan_sum: str | None = Field(default=None, description="Loan sum")
    meta_data: dict[str, Any] | None = Field(default=None, description="Additional metadata (JSONB)")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    @field_validator("meta_data", mode="before")
    @classmethod
    def _snake_case_meta_data(cls, v: Any) -> Any:
        return convert_keys_to_snake_case(v)

    model_config = {"from_attributes": True}


class GenesysMetaResponse(BaseModel):
    """Genesys CRM meta response schema."""

    id: int = Field(..., description="Genesys meta unique identifier")
    genesys_id: str | None = Field(default=None, description="Genesys ID")
    genesys_name: str | None = Field(default=None, description="Genesys name")
    genesys_campaign: str | None = Field(default=None, description="Genesys campaign")
    genesys_call_uuid: str | None = Field(default=None, description="Genesys call UUID")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = {"from_attributes": True}


class ProjectShortResponse(BaseModel):
    """Short project response for nested data."""

    id: UUID = Field(..., description="Project unique identifier")
    name: str = Field(..., description="Project name")
    has_quality_control: bool = Field(
        default=False,
        description="Whether this project supports Quality Control",
    )
    has_annotations: bool = Field(
        default=False,
        description="Whether this project supports Annotations",
    )

    model_config = {"from_attributes": True}


class ChannelShortResponse(BaseModel):
    """Short channel response for nested data."""

    id: UUID = Field(..., description="Channel unique identifier")
    name: str = Field(..., description="Channel name")

    model_config = {"from_attributes": True}


class InteractionBaseDetailResponse(BaseModel):
    """Base detail response with all interaction fields."""

    id: UUID = Field(..., description="Interaction unique identifier")
    type: EntityType = Field(..., description="Entity type (VOICE/CHAT)")
    source: SourceType = Field(..., description="Source type (ROBOT/OPERATOR)")
    dialog_type: str | None = Field(default=None, description="Dialog type")
    crm_type: str | None = Field(default=None, description="CRM type")

    project_id: UUID = Field(..., description="Project ID")
    channel_id: UUID | None = Field(default=None, description="Channel ID")

    aiph_call_id: str | None = Field(default=None, description="AIPH call ID")
    aiph_rps_id: str | None = Field(default=None, description="AIPH RPS ID")
    aiph_rasa_id: str | None = Field(default=None, description="AIPH RASA ID")
    aiph_scenario_path: str | None = Field(default=None, description="AIPH scenario path")
    aiph_channel: str | None = Field(default=None, description="AIPH channel")

    status: str | None = Field(default=None, description="Interaction status")
    meta_data: Any = Field(default=None, description="Metadata (JSONB)")
    metric_steps: Any = Field(default=None, description="Metric steps (JSONB)")
    events: Any = Field(default=None, description="Events (JSONB)")

    @field_validator("meta_data", "metric_steps", "events", mode="before")
    @classmethod
    def _snake_case_jsonb_fields(cls, v: Any) -> Any:
        return convert_keys_to_snake_case(v)

    start_time: datetime | None = Field(default=None, description="Start time")
    end_time: datetime | None = Field(default=None, description="End time")

    audio_url: str | None = Field(default=None, description="Audio URL")
    hangup_reason: str | None = Field(default=None, description="Hangup reason")
    result_call: str | None = Field(default=None, description="Call result")
    duration: int | None = Field(default=None, description="Duration in seconds")
    dialog_length: int = Field(default=0, description="Number of messages in the dialog")

    phone_number: str | None = Field(default=None, description="Phone number")
    payload_name: str | None = Field(default=None, description="Payload name")
    delivery_id: str | None = Field(default=None, description="Delivery ID")

    is_interrupted: bool = Field(..., description="Interrupted flag")
    is_fallback: bool = Field(..., description="Fallback flag")
    is_empty: bool = Field(..., description="Empty flag")
    is_problem: bool = Field(..., description="Problem flag")
    is_error: bool = Field(..., description="Error flag")
    is_transfered_to_operator: bool = Field(default=False, description="Transferred to operator flag")

    language: LanguageType | None = Field(default=None, description="Interaction language (RU/UZ)")

    error_type: str | None = Field(default=None, description="Error type")
    error_message: str | None = Field(default=None, description="Error message")

    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    rating: str | None = Field(default=None, description="Rating")
    feedback: str | None = Field(default=None, description="Feedback")
    feedback_created_at: datetime = Field(..., description="Feedback creation timestamp")
    feedback_updated_at: datetime = Field(..., description="Feedback update timestamp")

    duration_info: DurationInfo = Field(..., description="Combined duration (phrase count + seconds)")
    score: ScoreInfo | None = Field(default=None, description="Quality control scores (TTS/ASR/Script)")
    annotator_id: UUID | None = Field(default=None, description="Reviewer/annotator ID from quality control")
    tools_used: list[str] = Field(default_factory=list, description="List of tools used during the interaction")
    likes_count: int = Field(default=0, description="Total count of LIKE ratings from messages")
    dislikes_count: int = Field(default=0, description="Total count of DISLIKE ratings from messages")
    question: str | None = Field(default=None, description="Content of the first USER message in the interaction")

    messages: list[MessageResponse] = Field(default_factory=list, description="Interaction messages")
    quality_controls: list[QualityControlResponse] = Field(default_factory=list, description="Quality control records")
    project: ProjectShortResponse = Field(..., description="Project data")
    channel: ChannelResponse | None = Field(default=None, description="Full channel data")
    deltam_meta: DeltamMetaResponse | None = Field(default=None, description="DeltaM CRM metadata")
    genesys_meta: GenesysMetaResponse | None = Field(default=None, description="Genesys CRM metadata")

    model_config = {"from_attributes": True}


class RasaInteractionDetailResponse(InteractionBaseDetailResponse):
    """Full RASA interaction detail response."""

    rasa_meta: RasaMetaResponse | None = Field(default=None, description="RASA metadata")


class LlmInteractionDetailResponse(InteractionBaseDetailResponse):
    """Full LLM interaction detail response."""

    llm_meta: LlmMetaResponse | None = Field(default=None, description="LLM metadata")


class InteractionDetailResponse(InteractionBaseDetailResponse):
    """Unified interaction detail response (RASA or LLM; metas loaded based on project)."""

    rasa_meta: RasaMetaResponse | None = Field(
        default=None, description="RASA metadata (when project.dialog_type=RASA)"
    )
    llm_meta: LlmMetaResponse | None = Field(default=None, description="LLM metadata (when project.dialog_type=LLM)")
