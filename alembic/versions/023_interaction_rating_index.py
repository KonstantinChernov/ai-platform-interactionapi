"""Partial index on interaction.rating for filter equality lookups.

Revision ID: 023_interaction_rating_idx
Revises: 022_feedback_options
Create Date: 2026-04-17
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "023_interaction_rating_idx"
down_revision: str | None = "022_feedback_options"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(sa.text("COMMIT"))
    op.execute(
        sa.text(
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_interaction_rating_not_null "
            "ON interaction (rating) "
            "WHERE rating IS NOT NULL"
        )
    )


def downgrade() -> None:
    op.execute(sa.text("COMMIT"))
    op.execute(sa.text("DROP INDEX CONCURRENTLY IF EXISTS ix_interaction_rating_not_null"))
