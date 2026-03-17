"""Add composite index (project_id, phone_number) on interaction table.

Uses CONCURRENTLY to avoid table-level locks.

Revision ID: 014_project_phone_idx
Revises: 013_add_tools_used
Create Date: 2026-03-17

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "014_project_phone_idx"
down_revision: str | None = "013_add_tools_used"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(sa.text("COMMIT"))
    op.execute(
        sa.text(
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_interaction_project_phone "
            "ON interaction (project_id, phone_number)"
        )
    )


def downgrade() -> None:
    op.execute(sa.text("COMMIT"))
    op.execute(sa.text("DROP INDEX CONCURRENTLY IF EXISTS ix_interaction_project_phone"))
