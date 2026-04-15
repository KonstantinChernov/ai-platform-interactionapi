"""Predefined chat feedback options (localized labels keyed by stable code)."""

from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.infra.db.base import Base


class FeedbackOption(Base):
    """Reference rows for QC feedback filter codes and RU/UZ labels."""

    __tablename__ = "feedback_options"

    code: Mapped[str] = mapped_column(String(64), primary_key=True)
    ru: Mapped[str] = mapped_column(Text, nullable=False)
    uz: Mapped[str] = mapped_column(Text, nullable=False)
