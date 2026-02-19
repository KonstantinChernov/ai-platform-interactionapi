"""DeltaM CRM meta model."""

from datetime import datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infra.db.base import Base

if TYPE_CHECKING:
    from app.infra.db.models.interaction import Interaction


class DeltamMeta(Base):
    """DeltaM CRM metadata for an interaction."""

    __tablename__ = "deltam_meta"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    interaction_id: Mapped[UUID] = mapped_column(ForeignKey("interaction.id"), nullable=False, unique=True)
    loan_id: Mapped[str | None] = mapped_column(String(255))
    loan_name: Mapped[str | None] = mapped_column(String(255))
    loan_sum: Mapped[str | None] = mapped_column(String(255))
    meta_data: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    interaction: Mapped["Interaction"] = relationship("Interaction", back_populates="deltam_meta")

    __table_args__ = (
        Index("ix_deltam_meta_interaction_id", "interaction_id"),
        Index("ix_deltam_meta_loan_id", "loan_id"),
    )
