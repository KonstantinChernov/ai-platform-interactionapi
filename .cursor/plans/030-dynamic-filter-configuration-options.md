# Plan 030 — Dynamic Filter Configuration & Options

**Task:** [AIPL-241](https://spaceneobank.atlassian.net/browse/AIPL-241)
**Branch:** `feat/030-dynamic-filter-options`

## Scope & Assumptions

- Projects endpoint: type the existing `filters` JSONB field with a `FilterConfigItem` schema (field + type) in the response.
- Interactions endpoint: add a `filter` field to `InteractionListResponse` containing dynamically-generated filter options driven by the project's `filters` JSONB configuration.
- Filter options logic is **generic** — works for any project with a `filters` JSONB, not hardcoded to RASA.
- Filter alignment: `GET /interactions` and `GET /interactions/export/dialogs` already share the same query parameters — add test to assert this and keep it so.
- Data migration: seed `filters` JSONB for RASA project `6d57c96a-7e83-486c-866a-fc9ad35e04ae`.

## Files to Change

| File | What changes |
|---|---|
| `app/schemas/project.py` | Add `FilterConfigItem`; override `filters` type in `ProjectResponse` |
| `app/schemas/interaction.py` | Add `filter: dict[str, Any] \| None` to `InteractionListResponse` |
| `app/infra/db/repositories/interaction.py` | Add `get_filter_options()` method |
| `app/services/interaction.py` | Add `get_filter_options()` orchestration |
| `app/api/interactions.py` | Populate `filter` in response when project has filters |
| `alembic/versions/011_seed_rasa_project_filters.py` | Data migration for RASA project |
| `tests/test_projects.py` | Tests for typed `FilterConfigItem` schema |
| `tests/test_interactions.py` | Tests for filter options in list response |
| `tests/test_filter_alignment.py` | Assert `/interactions` and `/interactions/export/dialogs` share identical filters |

## Commands to Run

```bash
ruff format --check .
ruff check .
mypy .
pytest
```

## Risks / Rollback

- Data migration is safe (only updates one row); downgrade sets `filters` back to NULL.
- Schema change for `ProjectResponse.filters` is backwards-compatible: callers already receive a list, now it's typed.
- `filter` field in `InteractionListResponse` is `None` by default — no breaking change for existing consumers.
