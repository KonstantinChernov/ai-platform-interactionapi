"""Add meta_data JSONB column to deltam_meta table.

Revision ID: 007_deltam_meta_meta_data
Revises: 006_gin_idx_message_content
Create Date: 2026-02-19

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "007_deltam_meta_meta_data"
down_revision: str | None = "006_gin_idx_message_content"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("deltam_meta", sa.Column("meta_data", JSONB, nullable=True))


def downgrade() -> None:
    op.drop_column("deltam_meta", "meta_data")
