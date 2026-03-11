# Plan 027 — Dynamic response schema and filters/columns per project (OBSOLETE — superseded by Plan 038)

**Task**: [027-dynamic-response-schema-and-filters-per-project.md](../../.cursor/tasks/027-dynamic-response-schema-and-filters-per-project.md)
**Jira**: AIPL-177

## Scope & Assumptions

- Add two new nullable columns to the `project` table: `filters` (JSONB) and `response_columns` (text[]).
- `filters` is opaque JSON consumed by the frontend; backend only stores/returns it.
- `response_columns` stores field names from `InteractionShortResponse`; default = all current fields.
- `GET /interactions` list endpoint trims items based on the project's `response_columns` when `project_id` filter is provided.
- When `project_id` is not provided (multi-project listing), full response is returned.
- `id` is always included in trimmed responses. Invalid column names are silently ignored.
- Backward compatible: null/empty `response_columns` → full `InteractionShortResponse`.

## Files to Change

| # | File | Change |
|---|------|--------|
| 1 | `alembic/versions/008_add_project_filters_response_columns.py` | New migration: add `filters` JSONB + `response_columns` text[] with default + backfill |
| 2 | `app/infra/db/models/project.py` | Add `filters` (JSONB) and `response_columns` (ARRAY(Text)) mapped columns |
| 3 | `app/schemas/project.py` | Add fields to ProjectBase, ProjectUpdate, ProjectResponse |
| 4 | `app/services/project.py` | Update `create_project` to pass new fields to model |
| 5 | `app/services/interaction.py` | Add `INTERACTION_SHORT_RESPONSE_ALL_FIELDS` constant + `trim_items()` static method |
| 6 | `app/api/interactions.py` | Fetch project.response_columns when project_id is set; return JSONResponse with trimmed items |
| 7 | `tests/test_projects.py` | Tests for CRUD with new fields + validation (positive/negative/corner) |
| 8 | `tests/test_interactions.py` | Tests for trimmed response, backward compat, invalid columns, id always present |

## Design: Response Trimming

1. **Service layer** (`InteractionService`):
   - Static method `trim_items(items, response_columns)` → `list[dict]`
   - Validates columns against `InteractionShortResponse.model_fields`
   - Always includes `id`
   - Calls `item.model_dump(mode="json", include=valid_set)` per item

2. **API layer** (`GET /interactions`):
   - When `project_id` is provided, fetches project via `ProjectService`
   - If project has `response_columns`, calls `InteractionService.trim_items()`
   - Returns `JSONResponse` with trimmed data (bypasses FastAPI response_model validation)
   - Otherwise returns `InteractionListResponse` as before

## Implementation Order (TDD)

1. Write tests first (schema validation + API response + service trimming).
2. Update Pydantic schemas (`ProjectBase`, `ProjectUpdate`, `ProjectResponse`).
3. Update SQLAlchemy model (`Project`).
4. Create Alembic migration.
5. Update `ProjectService.create_project` for new fields.
6. Add `trim_items` to `InteractionService`.
7. Update `GET /interactions` route to use trimming.

## Commands to Run

- `ruff format --check .`
- `ruff check .`
- `mypy .`
- `pytest`

## Risks / Rollback

- Migration is additive (nullable columns), so rollback is safe — `DROP COLUMN`.
- `response_columns` has a server_default + backfill, so existing rows are populated.
- `JSONResponse` bypass for trimmed responses means OpenAPI shows full schema but runtime may return subset. This is acceptable per task requirements.
- No data loss on rollback since both fields are new.
