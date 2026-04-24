# Plan: keep delivery_id in DB only, remove from API

## Scope and assumptions
- Keep `interaction.delivery_id` column and DB index as-is.
- Remove `delivery_id` from public API response schemas and response mapping.
- Ensure tests reflect that API does not return `delivery_id`.

## Files to change
- `app/schemas/interaction.py`
- `app/services/interaction.py`
- `tests/test_interactions.py`

## Commands to run
- `python -m ruff format --check .`
- `python -m ruff check .`
- `python -m mypy .`
- `python -m pytest`

## Risks and rollback
- Risk: stale tests expecting `delivery_id` in responses.
- Mitigation: remove/update those tests and run full suite.
- Rollback: revert this change-set while keeping DB migrations untouched.
