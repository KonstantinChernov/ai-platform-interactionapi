# Plan 038 – Remove dynamic response_columns and filters from Project

## Scope & Assumptions

- Remove `filters` (JSONB) and `response_columns` (TEXT[]) from `project` table, ORM model, and schemas.
- Remove all dynamic column trimming and project-driven filter-option fetching.
- `GET /interactions` always returns full `InteractionShortResponse` (no trimming).
- The `filter` field on `InteractionListResponse` is **kept** but populated with hardcoded filter options computed from DB.
- Filter options are scoped by `project_id` when provided, global when not.
- Integer/datetime filters → `{"from": min, "to": max}` ranges; string/enum/UUID → multi-select lists.

## Files to Change

| File | Action |
|------|--------|
| `alembic/versions/012_drop_project_filters_response_columns.py` | New migration: drop columns |
| `app/infra/db/models/project.py` | Remove `filters`, `response_columns` mapped columns |
| `app/schemas/project.py` | Remove `FilterType`, `FilterConfigItem`, `DEFAULT_COLUMNS`, `filters`/`response_columns` fields |
| `app/schemas/interaction.py` | Update `filter` field description |
| `app/services/project.py` | Remove `get_raw_filters`; remove `filters`/`response_columns` from `create_project` |
| `app/services/interaction.py` | Remove `_ALWAYS_INCLUDED_COLUMNS`, `trim_items`; rewrite `get_filter_options`; wire into `list_interactions` |
| `app/infra/db/repositories/interaction.py` | Remove `_resolve_source`; rewrite `get_filter_options` with hardcoded queries |
| `app/api/interactions.py` | Remove project trim block, `JSONResponse` import, `ProjectService` imports; simplify return type |
| `tests/test_projects.py` | Remove Task 027 sections; update remaining tests |
| `tests/test_interactions.py` | Remove `TestInteractionServiceTrimItems`, trim/filter tests; add new hardcoded filter tests |
| `.cursor/plans/027-dynamic-response-schema-filters-columns.md` | Mark obsolete |

## Commands to Run

```bash
# Activate venv
source $(poetry env info --path)/bin/activate

# Verification
ruff format --check .
ruff check .
mypy .
pytest

# Migration (requires DB)
alembic upgrade head
alembic downgrade -1
```

## Risks / Rollback

- **Breaking change**: clients relying on `response_columns` trimming will now get full responses. This is intentional per task spec.
- **Migration rollback**: downgrade re-adds columns as nullable with no data — safe.
- `seed_rasa_project_filters` migration (011) becomes a no-op after column drop; left as-is since column won't exist on fresh deploy. The 012 migration's downgrade re-adds the column, so 011 can still run on downgrade path.
