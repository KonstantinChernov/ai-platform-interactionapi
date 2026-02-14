"""RASA meta model."""

from datetime import datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infra.db.base import Base

if TYPE_CHECKING:
    from app.infra.db.models.interaction import Interaction


class RasaMeta(Base):
    """RASA-specific metadata for an interaction."""

    __tablename__ = "rasa_meta"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    interaction_id: Mapped[UUID] = mapped_column(ForeignKey("interaction.id"), nullable=False, unique=True)
    rasa_steps: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    interaction: Mapped["Interaction"] = relationship("Interaction", back_populates="rasa_meta")

    __table_args__ = (Index("ix_rasa_meta_interaction_id", "interaction_id"),)
