"""Add SYSTEM value to speaker_role enum.

Revision ID: 024_add_system_to_speaker_role
Revises: 023_interaction_rating_idx
Create Date: 2026-04-17
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "024_add_system_to_speaker_role"
down_revision: str | None = "023_interaction_rating_idx"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(sa.text("COMMIT"))
    op.execute(sa.text("ALTER TYPE speaker_role ADD VALUE IF NOT EXISTS 'SYSTEM'"))


def downgrade() -> None:
    op.execute(sa.text("COMMIT"))
    op.execute(sa.text("DROP TYPE IF EXISTS speaker_role_new"))
    op.execute(sa.text("CREATE TYPE speaker_role_new AS ENUM ('USER', 'BOT', 'OPERATOR')"))
    op.execute(sa.text("UPDATE message SET role = 'OPERATOR' WHERE role = 'SYSTEM'"))
    op.execute(
        sa.text("ALTER TABLE message ALTER COLUMN role TYPE speaker_role_new USING role::text::speaker_role_new")
    )
    op.execute(sa.text("DROP TYPE speaker_role"))
    op.execute(sa.text("ALTER TYPE speaker_role_new RENAME TO speaker_role"))
