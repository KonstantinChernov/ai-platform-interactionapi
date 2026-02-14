"""Channel model."""

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infra.db.base import Base

if TYPE_CHECKING:
    from app.infra.db.models.interaction import Interaction
    from app.infra.db.models.project import Project


class Channel(Base):
    """Channel entity representing a communication channel within a project."""

    __tablename__ = "channel"

    id: Mapped[UUID] = mapped_column(primary_key=True, server_default=func.uuid_generate_v4())
    name: Mapped[str] = mapped_column(String(255), nullable=False)

    # AIPH configuration fields
    aiph_project: Mapped[str | None] = mapped_column(String(255))
    mapping: Mapped[str | None] = mapped_column(String(255))
    agent: Mapped[str | None] = mapped_column(String(255))
    script: Mapped[str | None] = mapped_column(String(255))

    # Flags
    is_operator: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_test: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    # Foreign key
    project_id: Mapped[UUID] = mapped_column(ForeignKey("project.id"), nullable=False)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="channels")
    interactions: Mapped[list["Interaction"]] = relationship("Interaction", back_populates="channel")

    __table_args__ = (
        Index("ix_channel_project_id", "project_id"),
        Index("ix_channel_is_active", "is_active"),
        Index("ix_channel_project_name", "project_id", "name"),
    )
