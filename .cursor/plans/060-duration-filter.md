# Plan 060 — Add `duration_min` / `duration_max` filter (seconds)

**Task:** `.cursor/tasks/060-duration-filter.md` (AIPL-461)

## Scope

- Add optional `duration_min` and `duration_max` (`ge=0`) everywhere `dialog_length_min` / `dialog_length_max` exist: schemas, `apply_interaction_filters`, list/filter-options/export/dashboard query params, service and repository pass-through.
- SQL: `Interaction.duration >= duration_min`, `Interaction.duration <= duration_max` (nullable column: comparisons exclude NULL).
- No DB migration (indexes exist).

## Files

- `app/infra/db/repositories/filters.py` — filter clauses
- `app/schemas/interaction.py`, `app/schemas/export.py` — Pydantic fields
- `app/api/interactions.py`, `app/api/export.py`, `app/api/dashboard.py` — Query params and `_build_filter_kwargs` / dashboard dict
- `app/services/interaction.py`, `app/services/export.py` — explicit kwargs (dashboard already `**filter_kwargs`)

- `app/infra/db/repositories/interaction.py` — `get_list`, `get_total_count`, `get_for_export` signatures and `apply_interaction_filters` calls

## Tests

- `tests/test_interactions.py`: repo SQL tests for duration min/max/range; API forwarding and 400 on bad values; service forward + defaults; filter-options forwards `duration_min`/`duration_max`; `test_filter_options_includes_duration_with_duration_filter` (service receives scoped filters).
- `tests/test_dashboard.py`: parametrize `duration_min`, `duration_max` forwarding.
- `tests/test_export.py`: forward duration range to service; negative validation 400; default None in `test_export_dialogs_default_filters_none`.

## Verification

- `eval "$(poetry env activate)"` then: `ruff format --check .`, `ruff check .`, `mypy .`, `pytest`

## Risks / rollback

- Low risk: additive query params. Rollback: revert branch.

## Git

- Branch: `feat/060-duration-filter`
