"""Replace non-unique ix_interaction_aiph_call_id with unique partial index.

Revision ID: 010_unique_aiph_call_id
Revises: 009_rasa_filter_indexes
Create Date: 2026-02-26

"""

from collections.abc import Sequence

from alembic import op

revision: str = "010_unique_aiph_call_id"
down_revision: str | None = "009_rasa_filter_indexes"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_interaction_aiph_call_id")
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS ix_interaction_aiph_call_id_unique "
        "ON interaction (aiph_call_id) WHERE aiph_call_id IS NOT NULL"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_interaction_aiph_call_id_unique")
    op.create_index("ix_interaction_aiph_call_id", "interaction", ["aiph_call_id"])
