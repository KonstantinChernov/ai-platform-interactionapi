"""Genesys CRM meta model."""

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infra.db.base import Base

if TYPE_CHECKING:
    from app.infra.db.models.interaction import Interaction


class GenesysMeta(Base):
    """Genesys CRM metadata for an interaction."""

    __tablename__ = "genesys_meta"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    interaction_id: Mapped[UUID] = mapped_column(ForeignKey("interaction.id"), nullable=False, unique=True)
    genesys_id: Mapped[str | None] = mapped_column(String(255))
    genesys_name: Mapped[str | None] = mapped_column(String(255))
    genesys_campaign: Mapped[str | None] = mapped_column(String(255))
    genesys_call_uuid: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    interaction: Mapped["Interaction"] = relationship("Interaction", back_populates="genesys_meta")

    __table_args__ = (
        Index("ix_genesys_meta_interaction_id", "interaction_id"),
        Index("ix_genesys_meta_campaign", "genesys_campaign"),
        Index("ix_genesys_meta_call_uuid", "genesys_call_uuid"),
        Index("ix_genesys_meta_genesys_id", "genesys_id"),
    )
