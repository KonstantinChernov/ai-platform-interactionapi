"""Message model."""

from datetime import datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import BigInteger, DateTime, Enum, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infra.db.base import Base
from app.infra.db.models.enums import SpeakerRole

if TYPE_CHECKING:
    from app.infra.db.models.interaction import Interaction


class Message(Base):
    """Message entity representing a single message in an interaction."""

    __tablename__ = "message"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    interaction_id: Mapped[UUID] = mapped_column(ForeignKey("interaction.id"), nullable=False)
    aiph_message_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    message_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    role: Mapped[SpeakerRole | None] = mapped_column(Enum(SpeakerRole, name="speaker_role"))
    content: Mapped[str | None] = mapped_column(Text)
    meta_data: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    feedback: Mapped[str | None] = mapped_column(Text)
    rating: Mapped[str | None] = mapped_column(String(10))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    interaction: Mapped["Interaction"] = relationship("Interaction", back_populates="messages")

    __table_args__ = (
        Index("ix_message_interaction_id", "interaction_id"),
        Index("ix_message_message_time", "message_time"),
        Index("ix_message_interaction_time", "interaction_id", "message_time"),
        Index("ix_message_aiph_message_id", "aiph_message_id"),
        Index("ix_message_rating", "rating", postgresql_where="rating IS NOT NULL"),
        Index(
            "ix_message_interaction_feedback",
            "interaction_id",
            "feedback",
            postgresql_where="feedback IS NOT NULL",
        ),
    )
