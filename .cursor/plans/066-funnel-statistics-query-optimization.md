## Scope & assumptions
- Optimize SQL in `funnel-statistics` without changing API schema or metrics semantics.
- Keep filters behavior unchanged (`apply_interaction_filters` remains source of truth).
- Main target: avoid full/parallel sequential scan amplification on `message` during aggregation.

## Files to change
- `app/infra/db/repositories/dashboard.py`
- `tests/test_dashboard.py` (only if a regression assertion is needed for preserved metric semantics)

## Commands to run
- `python -m pytest tests/test_dashboard.py`
- `python -m app.benchmarks.funnel_statistics_benchmark --project-id 4376dbf1-6eac-4290-b901-75fc5153277f --start-date 2026-03-01T00:00:00+04:00 --end-date 2026-03-15T23:59:59+04:00 --is-empty false --runs 1 --warmup 0 --timeout 180`
- `python -m ruff format --check .`
- `python -m ruff check .`
- `python -m mypy .`
- `python -m pytest --cov`

## Risks / rollback
- Risk: subtle metric drift if message aggregation semantics differ from previous `LEFT JOIN + COUNT` behavior.
- Risk: query planner may still choose a non-optimal path for specific projects/date ranges.
- Rollback: revert repository query refactor in one commit if metrics mismatch or regressions appear.
