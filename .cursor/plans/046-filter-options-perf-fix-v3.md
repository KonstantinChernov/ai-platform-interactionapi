# 046 — Fix get_filter_options performance (v3)

## Scope & Assumptions

- `get_filter_options` runs 8 `SELECT DISTINCT` queries that each do Parallel Seq Scan on 10.3M rows
- Endpoint takes 5+ minutes; fix via: hardcode enums, partial indexes, recursive CTE skip-scan
- No API contract change (response shape identical)
- Partial indexes created with `CONCURRENTLY` to avoid table locks

## Files to Change

| # | File | Change |
|---|------|--------|
| 1 | `app/infra/db/models/interaction.py` | Add 8 partial index definitions to `__table_args__` |
| 2 | `alembic/versions/015_add_filter_partial_indexes.py` | Migration: `CREATE INDEX CONCURRENTLY` (AUTOCOMMIT). Downgrade: `DROP INDEX CONCURRENTLY` |
| 3 | `app/infra/db/repositories/interaction.py` | `get_filter_options`: hardcode type/source/language from enums; replace `SELECT DISTINCT` with recursive CTE skip-scan for status/result_call/aiph_scenario_path/hangup_reason/channel_id |
| 4 | `tests/test_interactions.py` | Update `_multi_execute_side_effect` (11 calls instead of 14), update execute-count assertion, add tests for enum hardcoding and skip-scan |

## Commands to Run

- `ruff format --check .`
- `ruff check .`
- `mypy .`
- `pytest`
- `alembic upgrade head` + `alembic downgrade -1` (if DB available)

## Risks / Rollback

- `CONCURRENTLY` avoids table locks but takes longer (~minutes on 10M rows)
- 8 partial indexes ≈ ~500 MB additional disk (~7% of current index footprint)
- Rollback: `git revert` + `alembic downgrade`
- Code changes are backward-compatible (skip-scan produces identical results)
