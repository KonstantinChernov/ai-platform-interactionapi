# 046 — Fix filter options DiskFullError (v3 — split queries)

## Problem

Previous attempts (v1: conditional JOIN, v2: merge queries) still fail with
`DiskFullError` because the single merged query uses 8 `array_agg(distinct(...))`
aggregations over millions of rows. PostgreSQL must sort/hash ALL 8 columns'
values simultaneously, causing temp-file spills that exceed disk capacity.

The root cause: cramming all distinct-value aggregations into one query forces
PostgreSQL to maintain large intermediate state for all columns at once.

## Fix — split into per-column `SELECT DISTINCT` queries

1. **Remove the single merged aggregation query** that does 8 `array_agg(distinct(...))`
   + 6 `min/max` in one shot.
2. **Replace with 8 individual `SELECT DISTINCT col`** queries — each one only
   hashes/sorts a single column, so temp files stay tiny (especially for
   low-cardinality enum columns like status, source, language, type).
3. **Keep one lightweight min/max-only aggregate** for ranges (start_time,
   dialog_length, duration) — no DISTINCT needed, no temp files.
4. Other queries (dialog_type, QC scores, channel_name, tools_used, feedback)
   stay unchanged.
5. `phone_number` stays excluded (1M+ distinct values).

Total execute calls: 6 → 14, but each query is drastically simpler and cannot
overflow temp disk.

## Files to Change

| File | Change |
|------|--------|
| `app/infra/db/repositories/interaction.py` | Split merged query into per-column DISTINCT + ranges aggregate. |
| `tests/test_interactions.py` | Update `_multi_execute_side_effect` for 14-call pattern, update execute-count test. |

## Verification

- `ruff format --check .`
- `ruff check .`
- `mypy .`
- `pytest`
