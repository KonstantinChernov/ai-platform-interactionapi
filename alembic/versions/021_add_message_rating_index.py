"""Add partial index for message.rating.

Revision ID: 021_add_message_rating_idx
Revises: 020_dashboard_composite_idx
Create Date: 2026-04-01
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "021_add_message_rating_idx"
down_revision: str | None = "020_dashboard_composite_idx"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(sa.text("COMMIT"))
    op.execute(
        sa.text(
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_message_rating "
            "ON message (rating) "
            "WHERE rating IS NOT NULL"
        )
    )


def downgrade() -> None:
    op.execute(sa.text("COMMIT"))
    op.execute(sa.text("DROP INDEX CONCURRENTLY IF EXISTS ix_message_rating"))
