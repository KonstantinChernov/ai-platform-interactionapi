# Plan 033: Project Feature Flags (has_quality_control / has_annotations)

## Jira: AIPL-310

## Scope & Assumptions
- Add computed (not stored) `has_quality_control` and `has_annotations` boolean fields to project responses.
- A project is a "collection project" if ANY channel name contains "collection" (case-insensitive substring).
- Both flags are `true` for collection projects, `false` otherwise.
- No DB migration needed since fields are dynamically computed from channel data.

## Files Changed
1. **app/schemas/project.py** - Added `has_quality_control` and `has_annotations` to `ProjectResponse`
2. **app/schemas/interaction.py** - Added flags to `ProjectShortResponse`
3. **app/services/project.py** - Added `_is_collection_project()` and `_to_response()` methods
4. **app/services/interaction.py** - Added `_is_collection_project()` and `_to_project_short_response()` methods
5. **app/infra/db/repositories/project.py** - Added `selectinload(channels)` to `get_by_id` and `get_list`
6. **app/infra/db/repositories/interaction.py** - Added `selectinload(project.channels)` to detail query
7. **tests/test_projects.py** - Added tests for collection detection, schema flags, API endpoint flags

## Verification Commands
- `ruff format --check .`
- `ruff check .`
- `mypy .`
- `pytest`

## Risks / Rollback
- Eager loading channels adds a query per project fetch; acceptable for current scale.
- No DB migration means rollback is simply reverting code changes.
