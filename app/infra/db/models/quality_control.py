"""Interaction Quality Control model."""

from datetime import datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, Index, Numeric, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infra.db.base import Base

if TYPE_CHECKING:
    from app.infra.db.models.interaction import Interaction


class InteractionQualityControl(Base):
    """Quality control review entity for an interaction."""

    __tablename__ = "interaction_quality_control"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    interaction_id: Mapped[UUID] = mapped_column(ForeignKey("interaction.id"), nullable=False)
    reviewer_id: Mapped[UUID | None] = mapped_column()

    # ASR (Automatic Speech Recognition) scores
    asr_score: Mapped[float | None] = mapped_column(Numeric)
    asr_comment: Mapped[str | None] = mapped_column(Text)
    asr_select: Mapped[float | None] = mapped_column(Numeric)

    # TTS (Text-to-Speech) scores
    tts_score: Mapped[float | None] = mapped_column(Numeric)
    tts_comment: Mapped[str | None] = mapped_column(Text)
    tts_select: Mapped[float | None] = mapped_column(Numeric)
    tts_error_type: Mapped[str | None] = mapped_column(Text)
    tts_error_comment: Mapped[str | None] = mapped_column(Text)
    tts_variable_handling: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    missing_tts_variables: Mapped[dict[str, Any] | None] = mapped_column(JSONB)

    # Script scores
    script_score: Mapped[float | None] = mapped_column(Numeric)
    script_comment: Mapped[str | None] = mapped_column(Text)
    script_select: Mapped[float | None] = mapped_column(Numeric)
    script_error_type: Mapped[str | None] = mapped_column(Text)
    script_error_comment: Mapped[str | None] = mapped_column(Text)
    scenario_issue: Mapped[bool | None] = mapped_column(Boolean)
    scenario_issue_details: Mapped[str | None] = mapped_column(Text)

    # AI assessment
    ai_score: Mapped[float | None] = mapped_column(Numeric)
    ai_reasoning: Mapped[str | None] = mapped_column(Text)

    # General fields
    call_result_correct: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_missing_greeting_farewell: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    manual_comments: Mapped[str | None] = mapped_column(Text)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    interaction: Mapped["Interaction"] = relationship("Interaction", back_populates="quality_controls")

    __table_args__ = (
        Index("ix_interaction_qc_interaction_id", "interaction_id"),
        Index("ix_interaction_qc_reviewer_id", "reviewer_id"),
        Index("ix_interaction_qc_tts_score", "tts_score"),
        Index("ix_interaction_qc_asr_score", "asr_score"),
        Index("ix_interaction_qc_script_score", "script_score"),
        Index("ix_interaction_qc_ai_score", "ai_score"),
    )
