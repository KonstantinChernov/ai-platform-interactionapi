"""Drop filters and response_columns from project table.

Revision ID: 012_drop_filters_cols
Revises: 011_seed_rasa_filters
Create Date: 2026-03-11

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from alembic import op

revision: str = "012_drop_filters_cols"
down_revision: str | None = "011_seed_rasa_filters"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_column("project", "filters")
    op.drop_column("project", "response_columns")


def downgrade() -> None:
    op.add_column("project", sa.Column("response_columns", sa.ARRAY(sa.Text), nullable=True))
    op.add_column("project", sa.Column("filters", JSONB, nullable=True))
