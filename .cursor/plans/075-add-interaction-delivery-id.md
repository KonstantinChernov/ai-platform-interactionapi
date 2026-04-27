# Plan: add nullable delivery_id to interaction

## Scope and assumptions
- Add a new nullable string column `delivery_id` to DB table `interaction`.
- Keep API backward compatibility: existing responses remain valid; new field is optional.
- "Update all models" interpreted as ORM + response schemas + service mapping.

## Files to change
- `alembic/versions/025_add_interaction_delivery_id.py`
- `app/infra/db/models/interaction.py`
- `app/schemas/interaction.py`
- `app/services/interaction.py`
- `tests/test_interactions.py` (if needed for explicit coverage)

## Commands to run
- `ruff format --check .`
- `ruff check .`
- `mypy .`
- `pytest`
- `alembic upgrade head`
- (if feasible) `alembic downgrade -1 && alembic upgrade head`

## Risks and rollback
- Risk: missed mapping in service layer could hide field in API responses.
- Mitigation: add/update tests for response mapping.
- Rollback: downgrade migration to remove `delivery_id` column.
