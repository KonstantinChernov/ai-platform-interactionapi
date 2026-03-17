# 046 — Fix get_filter_options performance (v3): hardcode enums + skip-scan + partial indexes

## 1. Goal

Eliminate the 5+ minute response time on `GET /interactions` caused by
`get_filter_options` running 8 `SELECT DISTINCT col` queries that each do a
**Parallel Seq Scan** over 10.3M rows (14 GB table).

## 2. Problem

The `interaction` table has ~10.3M rows. The base predicate
`WHERE is_empty = false AND dialog_length != 0` matches 98.6% of them (10.1M),
so PostgreSQL always chooses a sequential scan. Each `SELECT DISTINCT col`
costs ~1.9M plan units and takes 30–60 seconds. With 8 such queries + ranges +
QC + channel_name + tools_used + feedback, the endpoint takes 5+ minutes and
can still `DiskFullError` on temp-file spill.

**Root cause**: existing per-column indexes (`ix_interaction_type`, etc.) are on
the column alone, while the WHERE clause filters on `(is_empty, dialog_length)`.
PostgreSQL cannot use them for the DISTINCT scan.

### Key data from production DB

| Column              | Distinct values | Notes                   |
|---------------------|-----------------|-------------------------|
| type                | 2               | Python enum EntityType  |
| source              | 2               | Python enum SourceType  |
| language            | 2               | Python enum LanguageType|
| channel_id          | 3               |                         |
| status              | 3               |                         |
| aiph_scenario_path  | 21              |                         |
| result_call         | 51              |                         |
| hangup_reason       | 0               | All NULL                |

Table: 14 GB data, 6.9 GB indexes, 29 GB total.

## 3. Fix — three-part approach

### Part A: Hardcode enum values (code-only, no DB query)

For columns backed by Python enums with fixed known values, return the enum
members directly. Eliminates 3 queries and 3 sequential scans instantly:

- `type` → `[e.value for e in EntityType]`
- `source` → `[e.value for e in SourceType]`
- `language` → `[e.value for e in LanguageType]`

### Part B: Partial indexes (Alembic migration, CONCURRENTLY)

Create partial indexes on the remaining DISTINCT columns with the common
WHERE predicate. These enable Index Only Scans and are required for the
recursive CTE skip-scan in Part C.

All indexes MUST be created with `CONCURRENTLY` to avoid locking the table.

```sql
CREATE INDEX CONCURRENTLY ix_interaction_status_active
    ON interaction (status)
    WHERE is_empty = false AND dialog_length != 0;

CREATE INDEX CONCURRENTLY ix_interaction_result_call_active
    ON interaction (result_call)
    WHERE is_empty = false AND dialog_length != 0;

CREATE INDEX CONCURRENTLY ix_interaction_scenario_active
    ON interaction (aiph_scenario_path)
    WHERE is_empty = false AND dialog_length != 0;

CREATE INDEX CONCURRENTLY ix_interaction_hangup_active
    ON interaction (hangup_reason)
    WHERE is_empty = false AND dialog_length != 0;

CREATE INDEX CONCURRENTLY ix_interaction_channel_id_active
    ON interaction (channel_id)
    WHERE is_empty = false AND dialog_length != 0;

CREATE INDEX CONCURRENTLY ix_interaction_start_time_active
    ON interaction (start_time)
    WHERE is_empty = false AND dialog_length != 0;

CREATE INDEX CONCURRENTLY ix_interaction_duration_active
    ON interaction (duration)
    WHERE is_empty = false AND dialog_length != 0;

CREATE INDEX CONCURRENTLY ix_interaction_dialog_len_active
    ON interaction (dialog_length)
    WHERE is_empty = false AND dialog_length != 0;
```

**Alembic note**: `CREATE INDEX CONCURRENTLY` cannot run inside a transaction.
The migration must use `op.execute()` with `autocommit` connection
(see `op.get_bind().execution_options(isolation_level="AUTOCOMMIT")`).

### Part C: Recursive CTE skip-scan for remaining DISTINCT columns

Replace `SELECT DISTINCT col FROM interaction WHERE ...` with a recursive CTE
that performs at most N+1 index lookups (N = number of distinct values):

```sql
WITH RECURSIVE distinct_vals AS (
    SELECT min(status) AS val
    FROM interaction
    WHERE is_empty = false AND dialog_length != 0
      AND status IS NOT NULL
  UNION ALL
    SELECT (
        SELECT min(status)
        FROM interaction
        WHERE is_empty = false AND dialog_length != 0
          AND status IS NOT NULL
          AND status > d.val
    )
    FROM distinct_vals d
    WHERE d.val IS NOT NULL
)
SELECT val FROM distinct_vals WHERE val IS NOT NULL;
```

With the partial index from Part B, each `min()` call is a single index lookup
(microseconds). For `status` with 3 distinct values → 4 index lookups total.
For `result_call` with 51 values → 52 lookups. All sub-millisecond.

Apply this pattern to: `status`, `result_call`, `aiph_scenario_path`,
`hangup_reason`, `channel_id`.

For min/max ranges (`start_time`, `dialog_length`, `duration`): the partial
indexes enable instant `min()`/`max()` via Index Scan → Limit, no change
needed in the query shape — PostgreSQL will pick up the partial index
automatically.

## 4. Files to Change

| # | File | Change |
|---|------|--------|
| 1 | `app/infra/db/models/interaction.py` | Add partial index definitions to `__table_args__` (8 indexes). |
| 2 | `alembic/versions/<new>_add_filter_partial_indexes.py` | Migration: `CREATE INDEX CONCURRENTLY` for 8 partial indexes. Downgrade: `DROP INDEX CONCURRENTLY`. Must run outside transaction (`AUTOCOMMIT`). |
| 3 | `app/infra/db/repositories/interaction.py` | `get_filter_options`: (a) hardcode enum values for type/source/language; (b) replace `SELECT DISTINCT col` with recursive CTE skip-scan for status/result_call/aiph_scenario_path/hangup_reason/channel_id. |
| 4 | `tests/test_interactions.py` | Update `_multi_execute_side_effect`, execute-count test, add tests for enum hardcoding and skip-scan behavior. |

## 5. Expected Query Count After Fix

| Query | Method | Time estimate |
|-------|--------|---------------|
| type, source, language | Hardcoded from Python enums | 0 ms (no DB) |
| status | Recursive CTE skip-scan | < 1 ms |
| result_call | Recursive CTE skip-scan | < 1 ms |
| aiph_scenario_path | Recursive CTE skip-scan | < 1 ms |
| hangup_reason | Recursive CTE skip-scan | < 1 ms |
| channel_id | Recursive CTE skip-scan | < 1 ms |
| start_time min/max | Index Scan → Limit (partial idx) | < 1 ms |
| dialog_length min/max | Index Scan → Limit (partial idx) | < 1 ms |
| duration min/max | Index Scan → Limit (partial idx) | < 1 ms |
| dialog_type | SELECT DISTINCT from project table (small) | < 10 ms |
| QC scores + reviewer | Aggregate on quality_control (smaller table) | < 100 ms |
| channel_name | SELECT DISTINCT from channel table (small) | < 10 ms |
| tools_used | SELECT DISTINCT unnest (interaction) | TBD |
| feedback | UNION (interaction + message) | TBD |

Total DB calls: 14 → 11 (3 enums hardcoded). Each remaining call sub-second.

## 6. Verification

- `ruff format --check .`
- `ruff check .`
- `mypy .`
- `pytest`
- `alembic upgrade head` (migration applies cleanly)
- `alembic downgrade -1` (downgrade drops indexes)
- Manual: `curl http://localhost:8000/interactions?limit=1` returns in < 5s

## 7. Risks / Rollback

- **Index creation**: `CONCURRENTLY` avoids table locks but takes longer to
  build (~minutes on 10M rows). Plan index creation during low-traffic window.
- **Disk usage**: 8 partial indexes on 10.1M rows ≈ ~500 MB additional disk
  (small columns). Current index footprint is 6.9 GB, so ~7% increase.
- **Rollback**: `git revert` + `alembic downgrade`. Code changes are
  backward-compatible (skip-scan produces identical results to DISTINCT).
- **Recursive CTE edge case**: if a column has a very large number of distinct
  values (1000+), the recursive CTE does 1001 index lookups — still fast but
  watch for `result_call` growth.
