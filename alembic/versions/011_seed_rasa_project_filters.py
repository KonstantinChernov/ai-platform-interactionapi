"""Seed filters JSONB for RASA project.

Revision ID: 011_seed_rasa_filters
Revises: 010_unique_aiph_call_id
Create Date: 2026-02-27

"""

import json
from collections.abc import Sequence

from alembic import op

revision: str = "011_seed_rasa_filters"
down_revision: str | None = "010_unique_aiph_call_id"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

RASA_PROJECT_ID = "6d57c96a-7e83-486c-866a-fc9ad35e04ae"

RASA_FILTERS = [
    {"field": "Date", "type": "date-range", "source": "interaction.start_time"},
    {"field": "Phone", "type": "multi-select", "source": "interaction.phone_number"},
    {"field": "Scenario", "type": "multi-select", "source": "interaction.aiph_scenario_path"},
    {"field": "Duration", "type": "multi-select", "source": "interaction.dialog_length"},
    {"field": "Hung Up By", "type": "multi-select", "source": "interaction.hangup_reason"},
    {"field": "Result", "type": "multi-select", "source": "interaction.result_call"},
    {"field": "Score", "type": "multi-select", "source": "quality_control.tts_score"},
    {"field": "Annotators", "type": "multi-select", "source": "quality_control.reviewer_id"},
]


def upgrade() -> None:
    filters_json = json.dumps(RASA_FILTERS)
    op.execute(
        f"UPDATE project SET filters = '{filters_json}'::jsonb "
        f"WHERE id = '{RASA_PROJECT_ID}'"
    )


def downgrade() -> None:
    op.execute(
        f"UPDATE project SET filters = NULL "
        f"WHERE id = '{RASA_PROJECT_ID}'"
    )
