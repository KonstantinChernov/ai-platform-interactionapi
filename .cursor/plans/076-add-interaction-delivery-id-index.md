# Plan: add index for interaction.delivery_id

## Scope and assumptions
- Add a DB index for `interaction.delivery_id` to support search by delivery id.
- Keep schema/data backward compatible.
- Reflect index in ORM model metadata for consistency.

## Files to change
- `alembic/versions/026_add_interaction_delivery_id_index.py`
- `app/infra/db/models/interaction.py`

## Commands to run
- `python -m ruff format --check .`
- `python -m ruff check .`
- `python -m mypy .`
- `python -m pytest`
- `python -m alembic downgrade -1`
- `python -m alembic upgrade head`

## Risks and rollback
- Risk: duplicate index name if it already exists in DB.
- Mitigation: choose unique conventional name `ix_interaction_delivery_id`.
- Rollback: downgrade migration to drop the index.
