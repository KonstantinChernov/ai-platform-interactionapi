# Plan 039 – Add `phone_number` to interaction filter options

## Scope & Assumptions

- `phone_number` is a standard `String(50)` column on `Interaction` model (already exists, indexed).
- It must appear as a **multi-select** filter option (list of distinct non-null values) in `GET /interactions` response `filter` dict.
- No DB migration needed — column and index already exist.
- No API contract change beyond adding a new key to the existing `filter` dict.

## Files to Change

| File | Change |
|---|---|
| `app/infra/db/repositories/interaction.py` | Add `("phone_number", interaction_model.phone_number)` to `multi_select_interaction_fields` in `get_filter_options()` |
| `tests/test_interactions.py` | 1. Add `"phone_number"` to `EXPECTED_FILTER_KEYS` set. 2. Update `_multi_execute_side_effect` helper (8 multi-select fields instead of 7, adjust index boundaries). 3. Add dedicated test for `phone_number` returning distinct values. |

## Commands to Run

1. `ruff format --check .`
2. `ruff check .`
3. `mypy .`
4. `pytest`

## Risks / Rollback

- Minimal risk: adding one entry to a list of multi-select fields.
- Rollback: revert the single line in the repository and the test updates.
