"""Interaction model."""

from datetime import datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Index, Integer, String, Text, func, text
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infra.db.base import Base
from app.infra.db.models.enums import CrmType, EntityType, LanguageType, SourceType

if TYPE_CHECKING:
    from app.infra.db.models.channel import Channel
    from app.infra.db.models.deltam_meta import DeltamMeta
    from app.infra.db.models.genesys_meta import GenesysMeta
    from app.infra.db.models.llm_meta import LlmMeta
    from app.infra.db.models.project import Project
    from app.infra.db.models.quality_control import InteractionQualityControl
    from app.infra.db.models.rasa_meta import RasaMeta

from app.infra.db.models.message import Message


class Interaction(Base):
    """Interaction entity representing a conversation/call session."""

    __tablename__ = "interaction"

    id: Mapped[UUID] = mapped_column(primary_key=True, server_default=func.uuid_generate_v4())

    # Type fields
    type: Mapped[EntityType] = mapped_column(Enum(EntityType, name="entity_type"), nullable=False)
    source: Mapped[SourceType] = mapped_column(Enum(SourceType, name="source_type"), nullable=False)
    crm_type: Mapped[CrmType | None] = mapped_column(Enum(CrmType, name="crm_type"))

    # Foreign keys
    project_id: Mapped[UUID] = mapped_column(ForeignKey("project.id"), nullable=False)
    channel_id: Mapped[UUID | None] = mapped_column(ForeignKey("channel.id"))

    # AIPH identifiers
    aiph_call_id: Mapped[str | None] = mapped_column(String(255))
    aiph_rps_id: Mapped[str | None] = mapped_column(String(255))
    aiph_rasa_id: Mapped[str | None] = mapped_column(String(255))
    aiph_scenario_path: Mapped[str | None] = mapped_column(String(500))
    aiph_channel: Mapped[str | None] = mapped_column(String(255))

    # Status and metadata
    status: Mapped[str | None] = mapped_column(String(50))
    meta_data: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    metric_steps: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    events: Mapped[dict[str, Any] | None] = mapped_column(JSONB)

    # Timing
    start_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    end_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Call details
    audio_url: Mapped[str | None] = mapped_column(String(500))
    hangup_reason: Mapped[str | None] = mapped_column(String(100))
    result_call: Mapped[str | None] = mapped_column(Text)
    duration: Mapped[int | None] = mapped_column(Integer)
    dialog_length: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")

    # Contact info
    phone_number: Mapped[str | None] = mapped_column(String(50))
    payload_name: Mapped[str | None] = mapped_column(String(255))
    delivery_id: Mapped[str | None] = mapped_column(String(255))

    # Tools
    tools_used: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False, server_default=text("ARRAY[]::TEXT[]"))

    # Flags
    is_interrupted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_fallback: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_empty: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_problem: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_error: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_transfered_to_operator: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false", default=False
    )

    # Language
    language: Mapped[LanguageType | None] = mapped_column(Enum(LanguageType, name="language_type"))

    # Error info
    error_type: Mapped[str | None] = mapped_column(String(100))
    error_message: Mapped[str | None] = mapped_column(String(500))

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    # Feedback fields
    rating: Mapped[str | None] = mapped_column(String(10))
    feedback: Mapped[str | None] = mapped_column(Text)
    feedback_created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    feedback_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="interactions")
    channel: Mapped["Channel | None"] = relationship("Channel", back_populates="interactions")
    messages: Mapped[list["Message"]] = relationship(
        "Message",
        back_populates="interaction",
        order_by=(Message.message_time, Message.id),
    )
    quality_controls: Mapped[list["InteractionQualityControl"]] = relationship(
        "InteractionQualityControl", back_populates="interaction"
    )
    deltam_meta: Mapped["DeltamMeta | None"] = relationship("DeltamMeta", back_populates="interaction", uselist=False)
    genesys_meta: Mapped["GenesysMeta | None"] = relationship(
        "GenesysMeta", back_populates="interaction", uselist=False
    )
    llm_meta: Mapped["LlmMeta | None"] = relationship("LlmMeta", back_populates="interaction", uselist=False)
    rasa_meta: Mapped["RasaMeta | None"] = relationship("RasaMeta", back_populates="interaction", uselist=False)

    __table_args__ = (
        Index("ix_interaction_project_id", "project_id"),
        Index("ix_interaction_start_time", "start_time"),
        Index("ix_interaction_created_at", "created_at"),
        Index("ix_interaction_project_start", "project_id", "start_time"),
        Index("ix_interaction_project_created_at", "project_id", "created_at"),
        Index("ix_interaction_project_status_start", "project_id", "status", "start_time"),
        Index("ix_interaction_project_phone_start", "project_id", "phone_number", "start_time"),
        Index("ix_interaction_project_channel_start", "project_id", "channel_id", "start_time"),
        Index("ix_interaction_type", "type"),
        Index("ix_interaction_source", "source"),
        Index("ix_interaction_status", "status"),
        Index(
            "ix_interaction_aiph_call_id_unique",
            "aiph_call_id",
            unique=True,
            postgresql_where="aiph_call_id IS NOT NULL",
        ),
        Index("ix_interaction_aiph_rps_id", "aiph_rps_id"),
        Index("ix_interaction_aiph_rasa_id", "aiph_rasa_id"),
        Index("ix_interaction_duration", "duration"),
        Index("ix_interaction_hangup_reason", "hangup_reason"),
        Index("ix_interaction_rating_not_null", "rating", postgresql_where=text("rating IS NOT NULL")),
        Index("ix_interaction_delivery_id", "delivery_id"),
        Index("ix_interaction_phone_number", "phone_number"),
        Index("ix_interaction_project_phone", "project_id", "phone_number"),
        Index("ix_interaction_aiph_scenario_path", "aiph_scenario_path"),
        Index("ix_interaction_dialog_length", "dialog_length"),
        Index("ix_interaction_result_call", "result_call"),
        # Composite partial indexes for filter-options (task 048)
        # project_id prefix enables skip-scan CTE per project
        Index(
            "ix_interaction_proj_status_active",
            "project_id",
            "status",
            postgresql_where=text("is_empty = false AND dialog_length != 0"),
        ),
        Index(
            "ix_interaction_proj_result_call_active",
            "project_id",
            "result_call",
            postgresql_where=text("is_empty = false AND dialog_length != 0"),
        ),
        Index(
            "ix_interaction_proj_scenario_active",
            "project_id",
            "aiph_scenario_path",
            postgresql_where=text("is_empty = false AND dialog_length != 0"),
        ),
        Index(
            "ix_interaction_proj_hangup_active",
            "project_id",
            "hangup_reason",
            postgresql_where=text("is_empty = false AND dialog_length != 0"),
        ),
        Index(
            "ix_interaction_proj_channel_id_active",
            "project_id",
            "channel_id",
            postgresql_where=text("is_empty = false AND dialog_length != 0"),
        ),
        Index(
            "ix_interaction_proj_start_time_active",
            "project_id",
            "start_time",
            postgresql_where=text("is_empty = false AND dialog_length != 0"),
        ),
        Index(
            "ix_interaction_proj_duration_active",
            "project_id",
            "duration",
            postgresql_where=text("is_empty = false AND dialog_length != 0"),
        ),
        Index(
            "ix_interaction_proj_dialog_len_active",
            "project_id",
            "dialog_length",
            postgresql_where=text("is_empty = false AND dialog_length != 0"),
        ),
        Index(
            "ix_interaction_proj_source_active",
            "project_id",
            "source",
            postgresql_where=text("is_empty = false AND dialog_length != 0"),
        ),
        Index(
            "ix_interaction_proj_language_active",
            "project_id",
            "language",
            postgresql_where=text("is_empty = false AND dialog_length != 0"),
        ),
        Index(
            "ix_interaction_proj_feedback_active",
            "project_id",
            "feedback",
            postgresql_where=text("is_empty = false AND dialog_length != 0"),
        ),
        Index(
            "ix_interaction_proj_tools_nonempty",
            "project_id",
            postgresql_where=text("is_empty = false AND dialog_length != 0 AND cardinality(tools_used) > 0"),
        ),
        Index(
            "ix_interaction_phone_number_gin",
            "phone_number",
            postgresql_using="gin",
            postgresql_ops={"phone_number": "gin_trgm_ops"},
        ),
        Index(
            "ix_interaction_dashboard_base",
            "project_id",
            "start_time",
            "source",
            postgresql_where=text("is_empty = false AND dialog_length != 0"),
        ),
        Index(
            "ix_interaction_proj_type_active",
            "project_id",
            "type",
            postgresql_where=text("is_empty = false AND dialog_length != 0"),
        ),
    )
