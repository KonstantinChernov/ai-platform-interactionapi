"""Add partial index for non-empty tools_used to speed up DISTINCT unnest.

Most rows have empty tools_used arrays. This index covers only rows where
cardinality(tools_used) > 0, making the unnest query near-instant.

Revision ID: 017_tools_used_idx
Revises: 016_composite_filter_idx
Create Date: 2026-03-18
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "017_tools_used_idx"
down_revision: str | None = "016_composite_filter_idx"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(sa.text("COMMIT"))
    op.execute(
        sa.text(
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_interaction_proj_tools_nonempty "
            "ON interaction (project_id) "
            "WHERE is_empty = false AND dialog_length != 0 AND cardinality(tools_used) > 0"
        )
    )


def downgrade() -> None:
    op.execute(sa.text("COMMIT"))
    op.execute(sa.text("DROP INDEX CONCURRENTLY IF EXISTS ix_interaction_proj_tools_nonempty"))
