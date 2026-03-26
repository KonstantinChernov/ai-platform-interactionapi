"""Add composite partial indexes for dashboard aggregation queries.

ix_interaction_dashboard_base covers the most common dashboard WHERE clause
(project_id, start_time range, source) in a single B-tree scan.

ix_interaction_proj_type_active supports the new VOICE/CHAT entity type filter.

Both are partial indexes scoped to active interactions
(is_empty = false AND dialog_length != 0) to avoid impacting non-dashboard queries.

Uses CONCURRENTLY to avoid long locks on the interaction table.

Revision ID: 020_dashboard_composite_idx
Revises: 019_interaction_created_at_idx
Create Date: 2026-03-26
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "020_dashboard_composite_idx"
down_revision: str | None = "019_interaction_created_at_idx"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(sa.text("COMMIT"))
    op.execute(
        sa.text(
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_interaction_dashboard_base "
            "ON interaction (project_id, start_time, source) "
            "WHERE is_empty = false AND dialog_length != 0"
        )
    )
    op.execute(sa.text("COMMIT"))
    op.execute(
        sa.text(
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_interaction_proj_type_active "
            "ON interaction (project_id, type) "
            "WHERE is_empty = false AND dialog_length != 0"
        )
    )


def downgrade() -> None:
    op.execute(sa.text("COMMIT"))
    op.execute(sa.text("DROP INDEX CONCURRENTLY IF EXISTS ix_interaction_proj_type_active"))
    op.execute(sa.text("COMMIT"))
    op.execute(sa.text("DROP INDEX CONCURRENTLY IF EXISTS ix_interaction_dashboard_base"))
