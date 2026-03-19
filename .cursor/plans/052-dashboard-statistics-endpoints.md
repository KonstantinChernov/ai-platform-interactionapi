# Plan 052: Dashboard Statistics Endpoints

## Scope & Assumptions
- Re-implement 3 dashboard endpoints from old `ai.monitoring.backend` in `ai.platform.interactionapi`.
- No new tables/columns/migrations — existing `interaction` + `channel` models cover all fields.
- Campaign = `channel.name`. Active chat = `dialog_length >= 4` heuristic.
- Default date range = today. Long call threshold = client-provided, default 120s.
- `project_id` is always required. `source` filter is optional.

## Files to Create
1. `app/schemas/dashboard.py` — Pydantic request/response models for 3 endpoints
2. `app/infra/db/repositories/dashboard.py` — SQLAlchemy queries (campaign stats, funnel, result stats)
3. `app/services/dashboard.py` — `DashboardService` with business logic (pivoting, percentages, zero-div)
4. `app/api/dashboard.py` — FastAPI router with 3 GET endpoints under `/interactions/dashboard/`
5. `tests/test_dashboard.py` — Tests (API, service, edge cases)

## Files to Modify
1. `app/api/router.py` — Include dashboard router

## Endpoints
1. `GET /interactions/dashboard/campaign-statistics` — Campaign-level stats with result breakdown
2. `GET /interactions/dashboard/funnel-statistics` — Funnel metrics (start, active, link/phone) summary + daily
3. `GET /interactions/dashboard/result-statistics` — Result distribution with conversation presence breakdown

## Commands to Run
- `ruff format --check .`
- `ruff check .`
- `mypy .`
- `pytest`

## Risks / Rollback
- No DB schema changes — low risk.
- Rollback: revert MR / delete branch.
- Performance: queries use existing indexes on (project_id, start_time), (project_id, channel_id, start_time), result_call, duration.
