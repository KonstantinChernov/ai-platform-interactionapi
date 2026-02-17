"""LLM meta model."""

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, Index, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infra.db.base import Base

if TYPE_CHECKING:
    from app.infra.db.models.interaction import Interaction


class LlmMeta(Base):
    """LLM-specific metadata for an interaction."""

    __tablename__ = "llm_meta"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    interaction_id: Mapped[UUID] = mapped_column(ForeignKey("interaction.id"), nullable=False, unique=True)
    is_autoban: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_autocensor: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_rag: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false", default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    interaction: Mapped["Interaction"] = relationship("Interaction", back_populates="llm_meta")

    __table_args__ = (
        Index("ix_llm_meta_interaction_id", "interaction_id"),
        Index("ix_llm_meta_is_autoban", "is_autoban"),
        Index("ix_llm_meta_is_autocensor", "is_autocensor"),
        Index("ix_llm_meta_is_rag", "is_rag"),
    )
