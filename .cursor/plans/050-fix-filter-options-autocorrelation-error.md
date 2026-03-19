# Plan 050 — Fix SQLAlchemy auto-correlation error in filter-options

## Scope & Assumptions

- Fix `InvalidRequestError: Select statement returned no FROM clauses due to auto-correlation`
  when calling `/filter-options` with `message_content_search`, `feedback`, or `channel_name`.
- Root cause: `exists()` subqueries in `_apply_common_filters` auto-correlate tables
  that also appear in the outer FROM of `_feedback_task`'s `message_q`.
- Fix: add `.correlate(model)` to all three `exists()` calls so only the interaction
  model is correlated, preventing SQLAlchemy from stripping other tables from subquery FROM.
- No DB changes, no migrations.

## Files to Change

| File | Change |
|------|--------|
| `app/infra/db/repositories/interaction.py` | Add `.correlate(model)` to 3 `exists()` calls in `_apply_common_filters` |
| `tests/test_interactions.py` | Add tests: `_apply_common_filters` with `message_content_search`, `feedback`, `channel_name` produces valid SQL when outer FROM already contains `message_model` |

## Commands to Run

- `ruff format --check .`
- `ruff check .`
- `mypy .`
- `pytest`

## Test Plan (TDD)

1. Test `_apply_common_filters` with `message_content_search` produces `.correlate(model)` — query compiles without error when `message_model` is in outer FROM.
2. Test `_apply_common_filters` with `feedback` filter — query compiles when `message_model` is in outer FROM.
3. Test `_apply_common_filters` with `channel_name` filter — query compiles when `channel_model` is in outer FROM.
4. Test all three combined.
5. Test `get_filter_options` with `message_content_search` that matches nothing — no error.
6. Regression: all existing tests pass.

## Risks / Rollback

- **Low risk**: `.correlate(model)` is the explicit version of what SQLAlchemy already does
  when only `model` is in the outer FROM. Adding it is a no-op for all callers except
  `_feedback_task` where it fixes the bug.
- **Rollback**: `git revert` — no DB changes.
