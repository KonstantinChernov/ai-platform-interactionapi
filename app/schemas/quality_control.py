"""Quality control schemas for API request/response."""

from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class QualityControlCreateRequest(BaseModel):
    """Request body for creating a quality control record."""

    reviewer_id: UUID | None = Field(default=None, description="Reviewer UUID")

    asr_score: float | None = Field(default=None, description="ASR score")
    asr_comment: str | None = Field(default=None, description="ASR comment")
    asr_select: float | None = Field(default=None, description="ASR select")

    tts_score: float | None = Field(default=None, description="TTS score")
    tts_comment: str | None = Field(default=None, description="TTS comment")
    tts_select: float | None = Field(default=None, description="TTS select")
    tts_error_type: str | None = Field(default=None, description="TTS error type")
    tts_error_comment: str | None = Field(default=None, description="TTS error comment")
    tts_variable_handling: bool = Field(default=True, description="TTS variable handling flag")
    missing_tts_variables: dict[str, Any] | None = Field(default=None, description="Missing TTS variables")

    script_score: float | None = Field(default=None, description="Script score")
    script_comment: str | None = Field(default=None, description="Script comment")
    script_select: float | None = Field(default=None, description="Script select")
    script_error_type: str | None = Field(default=None, description="Script error type")
    script_error_comment: str | None = Field(default=None, description="Script error comment")
    scenario_issue: bool | None = Field(default=None, description="Scenario issue flag")
    scenario_issue_details: str | None = Field(default=None, description="Scenario issue details")

    ai_score: float | None = Field(default=None, description="AI score")
    ai_reasoning: str | None = Field(default=None, description="AI reasoning")

    call_result_correct: bool = Field(default=True, description="Call result correct flag")
    is_missing_greeting_farewell: bool = Field(default=False, description="Missing greeting/farewell flag")
    manual_comments: str | None = Field(default=None, description="Manual comments")


class QualityControlUpdateRequest(BaseModel):
    """Request body for updating a quality control record. All fields optional."""

    reviewer_id: UUID | None = Field(default=None, description="Reviewer UUID")

    asr_score: float | None = Field(default=None, description="ASR score")
    asr_comment: str | None = Field(default=None, description="ASR comment")
    asr_select: float | None = Field(default=None, description="ASR select")

    tts_score: float | None = Field(default=None, description="TTS score")
    tts_comment: str | None = Field(default=None, description="TTS comment")
    tts_select: float | None = Field(default=None, description="TTS select")
    tts_error_type: str | None = Field(default=None, description="TTS error type")
    tts_error_comment: str | None = Field(default=None, description="TTS error comment")
    tts_variable_handling: bool | None = Field(default=None, description="TTS variable handling flag")
    missing_tts_variables: dict[str, Any] | None = Field(default=None, description="Missing TTS variables")

    script_score: float | None = Field(default=None, description="Script score")
    script_comment: str | None = Field(default=None, description="Script comment")
    script_select: float | None = Field(default=None, description="Script select")
    script_error_type: str | None = Field(default=None, description="Script error type")
    script_error_comment: str | None = Field(default=None, description="Script error comment")
    scenario_issue: bool | None = Field(default=None, description="Scenario issue flag")
    scenario_issue_details: str | None = Field(default=None, description="Scenario issue details")

    ai_score: float | None = Field(default=None, description="AI score")
    ai_reasoning: str | None = Field(default=None, description="AI reasoning")

    call_result_correct: bool | None = Field(default=None, description="Call result correct flag")
    is_missing_greeting_farewell: bool | None = Field(default=None, description="Missing greeting/farewell flag")
    manual_comments: str | None = Field(default=None, description="Manual comments")
