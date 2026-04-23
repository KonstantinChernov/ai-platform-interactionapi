# Plan: Expand `speaker_role` enum with `SYSTEM`

## Scope & assumptions
- Add a new Alembic migration that extends PostgreSQL enum `speaker_role` used by `message.role`.
- Keep migration minimal and safe for existing data.
- Update Python enum model to keep ORM and DB schema in sync.

## Files to change
- `alembic/versions/024_add_system_to_speaker_role_enum.py` (new)
- `app/infra/db/models/enums.py`

## Commands to run
- `alembic upgrade head`
- `alembic downgrade -1`
- `alembic upgrade head`
- `ruff format --check .`
- `ruff check .`
- `mypy .`
- `pytest`

## Risks / rollback
- PostgreSQL enum values are append-only for safe forward migration.
- Downgrade will rebuild enum without `SYSTEM` and cast `message.role`; rows with `SYSTEM` must be remapped to avoid downgrade failure.
- Rollback path is implemented in migration downgrade logic.
