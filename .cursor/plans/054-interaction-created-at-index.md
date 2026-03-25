# Plan: index `interaction.created_at` for default list ordering

## Scope

- `InteractionRepository.get_list` / `get_for_export` use `order_by(model.created_at.desc())` (`app/infra/db/repositories/interaction.py`).
- Add DB indexes aligned with existing `start_time` pattern: `ix_interaction_start_time` and `ix_interaction_project_start`.

## Changes

1. **`app/infra/db/models/interaction.py`**: declare `ix_interaction_created_at` on `created_at`, and `ix_interaction_project_created_at` on `(project_id, created_at)`.
2. **`alembic/versions/019_interaction_created_at_indexes.py`**: `CREATE INDEX CONCURRENTLY` for both (matches migrations 017–018 for `interaction`).

## Verification

- `ruff format --check .`, `ruff check .`, `mypy .`, `pytest`
- `alembic upgrade head` when a DB is available (optional locally if no Postgres).

## Risks / rollback

- Downgrade drops both indexes with `DROP INDEX CONCURRENTLY`.
- Extra index maintenance on insert/update; bounded to two btree indexes.
