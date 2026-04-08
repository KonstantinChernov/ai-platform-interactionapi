## Scope & assumptions
- Split heavy funnel SQL into smaller queries:
  - base funnel counts from `interaction`
  - like/dislike/rated counts from `message` joined to filtered interactions
- Keep endpoint response shape unchanged.
- Attempt async parallel execution for summary and daily fetch in service layer.

## Files to change
- `app/infra/db/repositories/dashboard.py`
- `app/services/dashboard.py`
- `tests/test_dashboard.py` (only if needed for behavior-preserving changes)

## Commands to run
- `python -m pytest tests/test_dashboard.py`
- `python -m app.benchmarks.funnel_statistics_benchmark --project-id 4376dbf1-6eac-4290-b901-75fc5153277f --start-date 2026-03-01T00:00:00+04:00 --end-date 2026-03-15T23:59:59+04:00 --is-empty false --runs 1 --warmup 0 --timeout 180`
- `python -m ruff format --check .`
- `python -m ruff check .`
- `python -m mypy .`
- `python -m pytest --cov`

## Risks / rollback
- Async parallel DB access on one session may conflict with SQLAlchemy session lifecycle.
- Splitting aggregates can introduce metric drift if merge logic is wrong.
- Rollback: restore previous repository/service methods if regression or no gain.
