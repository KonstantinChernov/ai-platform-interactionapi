# Plan 026 — Add `meta_data` JSONB field to `deltam_meta` table

**Task**: [026-add-new-filed-for-table-deltam-meta.md](../.cursor/tasks/026-add-new-filed-for-table-deltam-meta.md)
**Jira**: AIPL-165

## Scope & Assumptions

- Add a new nullable `meta_data` column of type `JSONB` to the `deltam_meta` table.
- The field is nullable — existing rows will have `NULL` by default.
- No new API endpoints; the field is exposed through the existing `GET /interactions/{id}` response when `deltam_meta` is included.
- No business logic changes — the field is purely data-carrying.

## Files to Change

| # | File | Change |
|---|------|--------|
| 1 | `app/infra/db/models/deltam_meta.py` | Add `meta_data: Mapped[dict[str, Any] \| None]` column (JSONB) |
| 2 | `app/schemas/interaction.py` | Add `meta_data` field to `DeltamMetaResponse` |
| 3 | `alembic/versions/007_add_deltam_meta_meta_data.py` | New migration: `ADD COLUMN meta_data JSONB` + downgrade |
| 4 | `docs/architecture/data-model.md` | Add `meta_data jsonb` to `deltam_meta` table definition |
| 5 | `tests/test_interactions.py` | Add tests for the new field (schema validation, API response) |

## Implementation Order (TDD)

1. Write tests first (schema validation + API response tests).
2. Update `DeltamMetaResponse` Pydantic schema.
3. Update `DeltamMeta` SQLAlchemy model.
4. Create Alembic migration.
5. Update `data-model.md`.

## Commands to Run

- `ruff format --check .`
- `ruff check .`
- `mypy .`
- `pytest`

## Risks / Rollback

- Migration is additive (nullable column), so rollback is safe — `DROP COLUMN`.
- No data loss on rollback since field is new and nullable.
