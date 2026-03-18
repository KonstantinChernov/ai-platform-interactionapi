"""Replace single-column partial indexes with composite (project_id, col) partial indexes.

The old indexes (task 046) only had the filter column, so PostgreSQL could
not efficiently use them when the query also filtered by project_id.
The new indexes have ``(project_id, <col>)`` which enables recursive CTE
skip-scan per project in O(K * log N) instead of a full index scan.

Also adds ``message(interaction_id, feedback) WHERE feedback IS NOT NULL``.

All indexes are created with CONCURRENTLY to avoid table-level locks.

Revision ID: 016_composite_filter_idx
Revises: 015_filter_partial_idx
Create Date: 2026-03-18
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "016_composite_filter_idx"
down_revision: str | None = "015_filter_partial_idx"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_PARTIAL = "is_empty = false AND dialog_length != 0"

_OLD_INDEXES = [
    "ix_interaction_status_active",
    "ix_interaction_result_call_active",
    "ix_interaction_scenario_active",
    "ix_interaction_hangup_active",
    "ix_interaction_channel_id_active",
    "ix_interaction_start_time_active",
    "ix_interaction_duration_active",
    "ix_interaction_dialog_len_active",
]

_NEW_INDEXES: list[tuple[str, str, str]] = [
    ("ix_interaction_proj_status_active", "project_id, status", _PARTIAL),
    ("ix_interaction_proj_result_call_active", "project_id, result_call", _PARTIAL),
    ("ix_interaction_proj_scenario_active", "project_id, aiph_scenario_path", _PARTIAL),
    ("ix_interaction_proj_hangup_active", "project_id, hangup_reason", _PARTIAL),
    ("ix_interaction_proj_channel_id_active", "project_id, channel_id", _PARTIAL),
    ("ix_interaction_proj_start_time_active", "project_id, start_time", _PARTIAL),
    ("ix_interaction_proj_duration_active", "project_id, duration", _PARTIAL),
    ("ix_interaction_proj_dialog_len_active", "project_id, dialog_length", _PARTIAL),
    ("ix_interaction_proj_source_active", "project_id, source", _PARTIAL),
    ("ix_interaction_proj_language_active", "project_id, language", _PARTIAL),
    ("ix_interaction_proj_feedback_active", "project_id, feedback", _PARTIAL),
]


def upgrade() -> None:
    op.execute(sa.text("COMMIT"))

    for old_name in _OLD_INDEXES:
        op.execute(sa.text(f"DROP INDEX CONCURRENTLY IF EXISTS {old_name}"))

    for idx_name, columns, predicate in _NEW_INDEXES:
        op.execute(
            sa.text(
                f"CREATE INDEX CONCURRENTLY IF NOT EXISTS {idx_name} "
                f"ON interaction ({columns}) "
                f"WHERE {predicate}"
            )
        )

    op.execute(
        sa.text(
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_message_interaction_feedback "
            "ON message (interaction_id, feedback) "
            "WHERE feedback IS NOT NULL"
        )
    )


def downgrade() -> None:
    op.execute(sa.text("COMMIT"))

    op.execute(sa.text("DROP INDEX CONCURRENTLY IF EXISTS ix_message_interaction_feedback"))

    for idx_name, _, _ in _NEW_INDEXES:
        op.execute(sa.text(f"DROP INDEX CONCURRENTLY IF EXISTS {idx_name}"))

    for old_name, column in zip(
        _OLD_INDEXES,
        ["status", "result_call", "aiph_scenario_path", "hangup_reason",
         "channel_id", "start_time", "duration", "dialog_length"],
        strict=True,
    ):
        op.execute(
            sa.text(
                f"CREATE INDEX CONCURRENTLY IF NOT EXISTS {old_name} "
                f"ON interaction ({column}) "
                f"WHERE {_PARTIAL}"
            )
        )
