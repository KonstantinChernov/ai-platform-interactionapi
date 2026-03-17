"""Add composite index (project_id, phone_number) on interaction table.

Revision ID: 014_project_phone_idx
Revises: 013_add_tools_used
Create Date: 2026-03-17

"""

from collections.abc import Sequence

from alembic import op

revision: str = "014_project_phone_idx"
down_revision: str | None = "013_add_tools_used"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index(
        "ix_interaction_project_phone",
        "interaction",
        ["project_id", "phone_number"],
        if_not_exists=True,
    )


def downgrade() -> None:
    op.drop_index("ix_interaction_project_phone", table_name="interaction")
