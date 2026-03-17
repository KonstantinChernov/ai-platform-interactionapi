# 045 — Remove phone_number from filter options

## Scope & Assumptions

- Remove `phone_number` distinct-values aggregation from `get_filter_options` in `InteractionRepository`.
- The `phone_number` **query parameter** (filter-by) remains untouched.
- No DB migration needed — only a Python code change.
- No test changes needed — all existing phone_number tests verify the filter parameter, not the filter options dropdown.

## Files to Change

| File | Change |
|------|--------|
| `app/infra/db/repositories/interaction.py` | Delete the `phone_query` block (lines 532-538) and update the docstring (line 442-443). |

## Files NOT Changed

- All filter parameter / response field / model references to `phone_number` — unchanged per task spec.
- `tests/test_interactions.py` — existing phone_number tests cover the filter param, not filter options.
- `tests/test_export.py` — same: export filter param tests stay.

## Commands to Run

1. `ruff format --check .`
2. `ruff check .`
3. `mypy .`
4. `pytest`

## Risks / Rollback

- Frontend may rely on `filter.phone_number` for dropdown rendering — coordinate with FE.
- Clean `git revert`, no migration involved.
- Performance: net positive — removes high-cardinality DISTINCT query.
