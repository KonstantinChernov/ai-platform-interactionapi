# Plan 055: Dashboard endpoints — filter parity with /interactions

## Scope & Assumptions

Add all ~30 filter parameters that `/interactions` list supports to all three dashboard endpoints
(`campaign-statistics`, `funnel-statistics`, `result-statistics`).  
Reuse the filter-building logic from `InteractionRepository._apply_common_filters` via a shared module.

Assumptions:
- `project_id` remains **required** on dashboard endpoints (unlike optional on list)
- `start_date`/`end_date` remain as `date` type (dashboard operates on full days)
- `is_empty` defaults to `False` (current dashboard behavior)
- `result_call` on result-statistics changes from `str` to `list[str]` (backward-compatible)
- `channel_name` on result-statistics changes from `str` to `list[str]`

## Files to change

| File | Change |
|---|---|
| `app/infra/db/repositories/filters.py` | **NEW** — standalone `apply_interaction_filters()` extracted from `_apply_common_filters` |
| `app/infra/db/repositories/interaction.py` | Delegate `_apply_common_filters` to shared function |
| `app/api/dashboard.py` | Add all missing Query params via shared dependency function |
| `app/services/dashboard.py` | Accept `**filter_kwargs`, extract dashboard-specific params, forward to repo |
| `app/infra/db/repositories/dashboard.py` | Replace `_base_filters` with shared filter builder; accept `**filter_kwargs` |
| `app/schemas/dashboard.py` | `ResultStatsFilters.result_call` → `list[str] | None`, `.channel_name` → `list[str] | None` |
| `app/infra/db/models/interaction.py` | Add `ix_interaction_dashboard_base` + `ix_interaction_proj_type_active` indexes |
| `alembic/versions/020_dashboard_composite_index.py` | **NEW** — migration for new indexes |
| `tests/test_dashboard.py` | Extend tests for new filter parameters |

## Implementation steps

1. Extract shared filter builder (`filters.py`)
2. Delegate `InteractionRepository._apply_common_filters` to shared function (pure refactor)
3. Update dashboard API with all filter params (shared `Depends` function)
4. Update dashboard service to accept `**filter_kwargs`
5. Update dashboard repository: replace `_base_filters` with shared builder
6. Update dashboard schemas (`result_call` and `channel_name` type changes)
7. Add new indexes to interaction model
8. Create Alembic migration
9. Write/update tests
10. Verification: `ruff format --check .`, `ruff check .`, `mypy .`, `pytest`

## Risks

- Query plan regression if PostgreSQL chooses the wider composite index for non-dashboard queries.
  Mitigated by partial index scoping (`WHERE is_empty=false AND dialog_length!=0`).
- `result_call` type change on result-statistics: `str` → `list[str]`.
  Backward-compatible because FastAPI accepts `?result_call=X` as a single-element list.
- `channel_name` type change on result-statistics: `str` → `list[str]`.
  Same backward-compatibility rationale.

## Rollback

- Revert filter parameter additions (API, service, repo).
- Drop new indexes via `alembic downgrade`.
- The extracted shared filter module can stay as a pure refactor.
