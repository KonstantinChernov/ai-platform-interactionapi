"""Add btree indexes on interaction.created_at for default list ordering.

Mirrors ix_interaction_start_time / ix_interaction_project_start. Uses CONCURRENTLY
to avoid long locks on interaction.

Revision ID: 019_interaction_created_at_idx
Revises: 018_gin_phone_number
Create Date: 2026-03-25
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "019_interaction_created_at_idx"
down_revision: str | None = "018_gin_phone_number"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(sa.text("COMMIT"))
    op.execute(
        sa.text(
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_interaction_created_at "
            "ON interaction (created_at)"
        )
    )
    op.execute(sa.text("COMMIT"))
    op.execute(
        sa.text(
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_interaction_project_created_at "
            "ON interaction (project_id, created_at)"
        )
    )


def downgrade() -> None:
    op.execute(sa.text("COMMIT"))
    op.execute(sa.text("DROP INDEX CONCURRENTLY IF EXISTS ix_interaction_project_created_at"))
    op.execute(sa.text("COMMIT"))
    op.execute(sa.text("DROP INDEX CONCURRENTLY IF EXISTS ix_interaction_created_at"))
