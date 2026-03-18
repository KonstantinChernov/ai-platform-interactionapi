"""Add GIN trigram index on interaction.phone_number for ILIKE partial search.

pg_trgm extension is already enabled (migration 006).
Uses CONCURRENTLY to avoid locking the table.

Revision ID: 018_gin_phone_number
Revises: 017_tools_used_idx
Create Date: 2026-03-18
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "018_gin_phone_number"
down_revision: str | None = "017_tools_used_idx"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(sa.text("COMMIT"))
    op.execute(
        sa.text(
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_interaction_phone_number_gin "
            "ON interaction USING gin (phone_number gin_trgm_ops)"
        )
    )


def downgrade() -> None:
    op.execute(sa.text("COMMIT"))
    op.execute(sa.text("DROP INDEX CONCURRENTLY IF EXISTS ix_interaction_phone_number_gin"))
