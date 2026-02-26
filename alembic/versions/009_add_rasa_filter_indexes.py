"""Add indexes for RASA filter fields on interaction and interaction_quality_control.

Revision ID: 009_rasa_filter_indexes
Revises: 008_project_filters_columns
Create Date: 2026-02-26

"""

from collections.abc import Sequence

from alembic import op

revision: str = "009_rasa_filter_indexes"
down_revision: str | None = "008_project_filters_columns"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_INTERACTION_INDEXES = [
    ("ix_interaction_aiph_scenario_path", "interaction", ["aiph_scenario_path"]),
    ("ix_interaction_dialog_length", "interaction", ["dialog_length"]),
    ("ix_interaction_result_call", "interaction", ["result_call"]),
]

_QC_INDEXES = [
    ("ix_interaction_qc_tts_score", "interaction_quality_control", ["tts_score"]),
    ("ix_interaction_qc_asr_score", "interaction_quality_control", ["asr_score"]),
    ("ix_interaction_qc_script_score", "interaction_quality_control", ["script_score"]),
    ("ix_interaction_qc_ai_score", "interaction_quality_control", ["ai_score"]),
]


def upgrade() -> None:
    for name, table, cols in _INTERACTION_INDEXES + _QC_INDEXES:
        op.create_index(name, table, cols)


def downgrade() -> None:
    for name, table, _ in reversed(_INTERACTION_INDEXES + _QC_INDEXES):
        op.drop_index(name, table_name=table)
