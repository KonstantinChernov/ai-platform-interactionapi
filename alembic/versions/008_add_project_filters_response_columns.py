"""Add filters (JSONB) and response_columns (text[]) to project table.

Revision ID: 008_project_filters_columns
Revises: 007_deltam_meta_meta_data
Create Date: 2026-02-23

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import ARRAY, JSONB

revision: str = "008_project_filters_columns"
down_revision: str | None = "007_deltam_meta_meta_data"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_DEFAULT_RESPONSE_COLUMNS = [
    "id",
    "type",
    "source",
    "status",
    "start_time",
    "end_time",
    "duration",
    "dialog_length",
    "phone_number",
    "result_call",
    "rating",
    "feedback",
    "is_empty",
    "is_problem",
    "is_error",
    "is_transfered_to_operator",
    "language",
    "project_id",
    "channel_id",
    "created_at",
]

_PG_ARRAY_DEFAULT = "{" + ",".join(_DEFAULT_RESPONSE_COLUMNS) + "}"


def upgrade() -> None:
    op.add_column("project", sa.Column("filters", JSONB, nullable=True))
    op.add_column(
        "project",
        sa.Column(
            "response_columns",
            ARRAY(sa.Text),
            nullable=True,
            server_default=sa.text(f"'{_PG_ARRAY_DEFAULT}'"),
        ),
    )
    op.execute(f"UPDATE project SET response_columns = '{_PG_ARRAY_DEFAULT}' WHERE response_columns IS NULL")


def downgrade() -> None:
    op.drop_column("project", "response_columns")
    op.drop_column("project", "filters")
