"""Add partial indexes for filter-options skip-scan.

Each index covers a single column with the common filter predicate
``is_empty = false AND dialog_length != 0``, enabling Index Only Scans
for the recursive CTE skip-scan used by ``get_filter_options``.

All indexes are created with ``CONCURRENTLY`` to avoid table-level locks.
This requires running outside of a transaction (COMMIT issued first).

Revision ID: 015_filter_partial_idx
Revises: 014_project_phone_idx
Create Date: 2026-03-17

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "015_filter_partial_idx"
down_revision: str | None = "014_project_phone_idx"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_PARTIAL_PREDICATE = "is_empty = false AND dialog_length != 0"

_INDEXES: list[tuple[str, str]] = [
    ("ix_interaction_status_active", "status"),
    ("ix_interaction_result_call_active", "result_call"),
    ("ix_interaction_scenario_active", "aiph_scenario_path"),
    ("ix_interaction_hangup_active", "hangup_reason"),
    ("ix_interaction_channel_id_active", "channel_id"),
    ("ix_interaction_start_time_active", "start_time"),
    ("ix_interaction_duration_active", "duration"),
    ("ix_interaction_dialog_len_active", "dialog_length"),
]


def upgrade() -> None:
    op.execute(sa.text("COMMIT"))
    for idx_name, column in _INDEXES:
        op.execute(
            sa.text(
                f"CREATE INDEX CONCURRENTLY IF NOT EXISTS {idx_name} "
                f"ON interaction ({column}) "
                f"WHERE {_PARTIAL_PREDICATE}"
            )
        )


def downgrade() -> None:
    op.execute(sa.text("COMMIT"))
    for idx_name, _ in _INDEXES:
        op.execute(sa.text(f"DROP INDEX CONCURRENTLY IF EXISTS {idx_name}"))
