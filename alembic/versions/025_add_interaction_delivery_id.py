"""Add delivery_id column to interaction.

Revision ID: 025_add_interaction_delivery_id
Revises: 024_add_system_to_speaker_role
Create Date: 2026-04-23
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "025_add_interaction_delivery_id"
down_revision: str | None = "024_add_system_to_speaker_role"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {column["name"] for column in inspector.get_columns("interaction")}
    if "delivery_id" not in columns:
        op.add_column("interaction", sa.Column("delivery_id", sa.String(length=255), nullable=True))


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {column["name"] for column in inspector.get_columns("interaction")}
    if "delivery_id" in columns:
        op.drop_column("interaction", "delivery_id")
