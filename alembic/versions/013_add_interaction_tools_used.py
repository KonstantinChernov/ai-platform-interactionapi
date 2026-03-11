"""Add tools_used column to interaction table.

Revision ID: 013_add_tools_used
Revises: 012_drop_filters_cols
Create Date: 2026-03-11

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "013_add_tools_used"
down_revision: str | None = "012_drop_filters_cols"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "interaction",
        sa.Column(
            "tools_used",
            sa.ARRAY(sa.Text),
            nullable=False,
            server_default=sa.text("ARRAY[]::TEXT[]"),
        ),
    )


def downgrade() -> None:
    op.drop_column("interaction", "tools_used")
