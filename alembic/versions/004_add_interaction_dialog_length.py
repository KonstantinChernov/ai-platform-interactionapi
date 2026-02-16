"""Add dialog_length to interaction table.

Revision ID: 004_dialog_length
Revises: 003_move_dialog_type_to_project
Create Date: 2026-02-16

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "004_dialog_length"
down_revision: str | None = "003_move_dialog_type_to_project"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "interaction",
        sa.Column("dialog_length", sa.Integer(), nullable=False, server_default=sa.text("0")),
    )


def downgrade() -> None:
    op.drop_column("interaction", "dialog_length")
