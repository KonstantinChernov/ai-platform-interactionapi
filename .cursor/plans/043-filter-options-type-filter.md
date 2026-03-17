# Plan 043 — Filter options accept all filters; add type filter

## Scope & Assumptions

- Add `type` (EntityType: VOICE/CHAT) filter across list, export, `_apply_common_filters`, and `get_filter_options`.
- Rewrite `get_filter_options` to accept all endpoint filters (not just `project_id`) via `_apply_common_filters` subquery.
- Add `type` and `dialog_type` to filter option return values.
- Extract `phone_number` from merged aggregation into separate `SELECT DISTINCT` query.
- No DB migration needed — `interaction.type` column and `ix_interaction_type` index already exist.

## Files to Change

| File | Change |
|------|--------|
| `app/schemas/interaction.py` | Add `type: EntityType \| None` to `InteractionFilterParamsFull` |
| `app/infra/db/repositories/interaction.py` | Add `type` to `_apply_common_filters`; rewrite `get_filter_options` to accept `**filter_kwargs`; add `type`/`dialog_type` to results; extract `phone_number` to separate query |
| `app/services/interaction.py` | Add `type` to `list_interactions`; change `get_filter_options` to accept `**filter_kwargs` |
| `app/services/export.py` | Add `type` to `export_dialogs_xlsx` |
| `app/api/interactions.py` | Add `type` query param |
| `app/api/export.py` | Add `type` query param |
| `tests/test_interactions.py` | Tests for `type` filter, filter_options scoping, new filter keys (`type`, `dialog_type`) |
| `tests/test_export.py` | Tests for `type` filter on export endpoint |

## Commands to Run

- `ruff format --check .`
- `ruff check .`
- `mypy .`
- `pytest`

## Risks / Rollback

- All changes additive (new optional param). Clean git revert, no migration.
- Subquery approach for `get_filter_options` should perform well with existing indexes.
- `phone_number` separate query adds 1 extra `session.execute` call but reduces memory.
