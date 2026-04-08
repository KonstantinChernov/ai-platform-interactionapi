## Scope & assumptions
- Optimize only rating-related funnel SQL (`like/dislike/rated_calls_count`).
- Keep response schema and metric semantics unchanged.
- Preserve current split-query architecture and async fetch approach.

## Files to change
- `app/infra/db/repositories/dashboard.py`
- `app/services/dashboard.py` (only if needed)

## Commands to run
- `python -m pytest tests/test_dashboard.py`
- `python -m app.benchmarks.funnel_statistics_benchmark --project-id 4376dbf1-6eac-4290-b901-75fc5153277f --start-date 2026-03-01T00:00:00+04:00 --end-date 2026-03-15T23:59:59+04:00 --is-empty false --runs 1 --warmup 0 --timeout 180`
- `python -m ruff format --check .`
- `python -m ruff check .`
- `python -m mypy .`
- `python -m pytest --cov`

## Risks / rollback
- Risk: lateral/correlated rating aggregation may be slower on very large interaction windows.
- Risk: accidental drift in `rated_calls_count` semantics.
- Rollback: restore previous rating query blocks in repository if benchmark regresses.
