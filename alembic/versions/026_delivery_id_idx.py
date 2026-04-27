"""Add index for interaction.delivery_id.

Revision ID: 026_delivery_id_idx
Revises: 025_add_interaction_delivery_id
Create Date: 2026-04-23
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "026_delivery_id_idx"
down_revision: str | None = "025_add_interaction_delivery_id"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    indexes = {index["name"] for index in inspector.get_indexes("interaction")}
    if "ix_interaction_delivery_id" not in indexes:
        op.create_index("ix_interaction_delivery_id", "interaction", ["delivery_id"])


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    indexes = {index["name"] for index in inspector.get_indexes("interaction")}
    if "ix_interaction_delivery_id" in indexes:
        op.drop_index("ix_interaction_delivery_id", table_name="interaction")
