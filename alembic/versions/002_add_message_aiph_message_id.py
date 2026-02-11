"""Add aiph_message_id to message table.

Revision ID: 002_add_message_aiph_message_id
Revises: 001_initial_schema
Create Date: 2026-02-11

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "002_add_message_aiph_message_id"
down_revision: str | None = "001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "message",
        sa.Column("aiph_message_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_index(
        "ix_message_aiph_message_id",
        "message",
        ["aiph_message_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_message_aiph_message_id", table_name="message")
    op.drop_column("message", "aiph_message_id")
