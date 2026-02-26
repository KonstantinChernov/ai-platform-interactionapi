# Plan 029 — RASA Projects Filter Logic

## Scope & Assumptions

Implement comprehensive filtering for GET `/interactions` endpoint (RASA projects focus):

- **Date**: range filter `start_time` (from–to) — already exists (`start_date`/`end_date`)
- **Phone**: exact match `phone_number` — already exists
- **Scenario**: new filter `aiph_scenario_path` (exact match, single-select)
- **Duration**: change `dialog_length` from exact match → range (`dialog_length_min`/`dialog_length_max`)
- **Hang Up By**: new filter `hangup_reason` (single-select)
- **Result**: change `result_call` from single ILIKE → multi-select (`list[str]`, IN query)
- **Score**: new filters `tts_score`, `asr_score`, `script_score`, `ai_score` (multi-select `list[int]`, values 1/2/3 mapping Good/Okay/Bad) — requires EXISTS subquery on `interaction_quality_control`
- **Annotator**: new filter `reviewer_id` (UUID exact match) — requires EXISTS subquery on `interaction_quality_control`

All filters are combinable. Export endpoint mirrors the same filter set.

## Files to Change

1. `app/schemas/interaction.py` — update `RasaInteractionFilterParams` and `InteractionFilterParamsFull`
2. `app/infra/db/repositories/interaction.py` — add filter logic to `get_list`, `get_total_count`, `get_for_export`
3. `app/services/interaction.py` — update `list_interactions` signature
4. `app/api/interactions.py` — add new query parameters
5. `app/api/export.py` — add new query parameters
6. `app/services/export.py` — update `export_dialogs_xlsx` signature
7. `alembic/versions/009_add_rasa_filter_indexes.py` — indexes for searchable fields
8. `app/infra/db/models/interaction.py` — add `aiph_scenario_path` and `dialog_length` to model indexes
9. `tests/test_interactions.py` — comprehensive tests

## Migration: new indexes

- `ix_interaction_aiph_scenario_path` on `interaction.aiph_scenario_path`
- `ix_interaction_dialog_length` on `interaction.dialog_length`
- `ix_interaction_result_call` on `interaction.result_call`
- `ix_interaction_qc_tts_score` on `interaction_quality_control.tts_score`
- `ix_interaction_qc_asr_score` on `interaction_quality_control.asr_score`
- `ix_interaction_qc_script_score` on `interaction_quality_control.script_score`
- `ix_interaction_qc_ai_score` on `interaction_quality_control.ai_score`

## Commands to Run

- `ruff format --check .`
- `ruff check .`
- `mypy .`
- `pytest`

## Risks / Rollback

- `result_call` filter changes from single ILIKE to multi-select IN — breaking change for existing API consumers
- `dialog_length` filter changes from exact match to range — breaking change
- Rollback: revert branch; no DB data changes (only index additions)
