"""Add language, is_transfered_to_operator to interaction and is_rag to llm_meta.

Revision ID: 005_add_filtration_fields
Revises: 004_dialog_length
Create Date: 2026-02-17

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "005_add_filtration_fields"
down_revision: str | None = "004_dialog_length"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

language_type_enum = sa.Enum("RU", "UZ", name="language_type")


def upgrade() -> None:
    language_type_enum.create(op.get_bind(), checkfirst=True)

    op.add_column(
        "interaction",
        sa.Column("language", language_type_enum, nullable=True),
    )
    op.add_column(
        "interaction",
        sa.Column("is_transfered_to_operator", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )
    op.add_column(
        "llm_meta",
        sa.Column("is_rag", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )

    op.create_index("ix_interaction_language", "interaction", ["language"])
    op.create_index("ix_interaction_is_transfered_to_operator", "interaction", ["is_transfered_to_operator"])
    op.create_index("ix_llm_meta_is_rag", "llm_meta", ["is_rag"])


def downgrade() -> None:
    op.drop_index("ix_llm_meta_is_rag", table_name="llm_meta")
    op.drop_index("ix_interaction_is_transfered_to_operator", table_name="interaction")
    op.drop_index("ix_interaction_language", table_name="interaction")

    op.drop_column("llm_meta", "is_rag")
    op.drop_column("interaction", "is_transfered_to_operator")
    op.drop_column("interaction", "language")

    language_type_enum.drop(op.get_bind(), checkfirst=True)
