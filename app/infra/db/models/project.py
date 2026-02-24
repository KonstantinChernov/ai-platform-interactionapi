"""Project model."""

from datetime import datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import ARRAY, Boolean, DateTime, Enum, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infra.db.base import Base
from app.infra.db.models.enums import CrmType, DialogType

if TYPE_CHECKING:
    from app.infra.db.models.channel import Channel
    from app.infra.db.models.interaction import Interaction


class Project(Base):
    """Project entity representing a grouping of channels and interactions."""

    __tablename__ = "project"

    id: Mapped[UUID] = mapped_column(primary_key=True, server_default=func.uuid_generate_v4())
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    parent_id: Mapped[UUID | None] = mapped_column(ForeignKey("project.id"))
    crm: Mapped[CrmType | None] = mapped_column(Enum(CrmType, name="crm_type"))
    dialog_type: Mapped[DialogType | None] = mapped_column(Enum(DialogType, name="dialog_type"))
    filters: Mapped[Any | None] = mapped_column(JSONB, nullable=True, default=None)
    response_columns: Mapped[list[str] | None] = mapped_column(ARRAY(Text), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    # Self-referential relationship for hierarchy
    parent: Mapped["Project | None"] = relationship("Project", remote_side=[id], back_populates="children")
    children: Mapped[list["Project"]] = relationship("Project", back_populates="parent")

    # Relationships
    channels: Mapped[list["Channel"]] = relationship("Channel", back_populates="project")
    interactions: Mapped[list["Interaction"]] = relationship("Interaction", back_populates="project")

    __table_args__ = (
        Index("ix_project_parent_id", "parent_id"),
        Index("ix_project_archived", "archived"),
        Index("ix_project_name", "name"),
        Index("ix_project_crm", "crm"),
        Index("ix_project_dialog_type", "dialog_type"),
    )
