"""Add GIN trigram index on message.content for ILIKE search.

Revision ID: 006_gin_idx_message_content
Revises: 005_add_filtration_fields
Create Date: 2026-02-17

"""

from collections.abc import Sequence

from alembic import op

revision: str = "006_gin_idx_message_content"
down_revision: str | None = "005_add_filtration_fields"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.execute(
        "CREATE INDEX ix_message_content_gin ON message "
        "USING gin (content gin_trgm_ops)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_message_content_gin")
    op.execute("DROP EXTENSION IF EXISTS pg_trgm")
