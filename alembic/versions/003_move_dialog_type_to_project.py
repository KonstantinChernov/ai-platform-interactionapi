"""Move dialog_type from interaction to project.

Revision ID: 003_move_dialog_type_to_project
Revises: 002_add_message_aiph_message_id
Create Date: 2026-02-11

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "003_move_dialog_type_to_project"
down_revision: str | None = "002_add_message_aiph_message_id"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Add dialog_type to project
    op.add_column(
        "project",
        sa.Column(
            "dialog_type",
            postgresql.ENUM("RASA", "LLM", name="dialog_type", create_type=False),
            nullable=True,
        ),
    )
    op.create_index("ix_project_dialog_type", "project", ["dialog_type"])

    # Migrate data: set project.dialog_type from first non-null interaction.dialog_type per project
    op.execute("""
        UPDATE project p
        SET dialog_type = (
            SELECT i.dialog_type
            FROM interaction i
            WHERE i.project_id = p.id AND i.dialog_type IS NOT NULL
            LIMIT 1
        )
    """)

    # Drop dialog_type from interaction
    op.drop_column("interaction", "dialog_type")


def downgrade() -> None:
    # Add dialog_type back to interaction
    op.add_column(
        "interaction",
        sa.Column(
            "dialog_type",
            postgresql.ENUM("RASA", "LLM", name="dialog_type", create_type=False),
            nullable=True,
        ),
    )

    # Migrate data back: set interaction.dialog_type from project.dialog_type
    op.execute("""
        UPDATE interaction i
        SET dialog_type = p.dialog_type
        FROM project p
        WHERE i.project_id = p.id AND p.dialog_type IS NOT NULL
    """)

    # Drop dialog_type from project
    op.drop_index("ix_project_dialog_type", table_name="project")
    op.drop_column("project", "dialog_type")
