# 042 — Merge filter-option DISTINCT queries into one + add phone_number composite index

## Problem

`get_filter_options()` fires **~15 sequential queries** against the `interaction` table
(8 separate `SELECT DISTINCT <col>`, 3 range `min/max`, plus joined queries for QC, channels,
tools, feedback). On large projects this causes a 504 gateway timeout because every query does
its own full scan of the project's rows and latencies **sum**.

Additionally, `DISTINCT phone_number` filtered by `project_id` cannot use
`ix_interaction_phone_number` (single-column on `phone_number`) efficiently — it
needs `(project_id, phone_number)`.

## Scope & assumptions

- Merge the 8 multi-select `SELECT DISTINCT` queries **plus** the 3 range `min/max` queries
  on the `interaction` table into **one** aggregation query using
  `array_agg(DISTINCT ...) FILTER (WHERE ... IS NOT NULL)` and `min()`/`max()`.
- This reduces 11 sequential scans of `interaction` to **1 scan**.
- Remaining queries (QC ranges, reviewer, channel_name, tools_used, feedback) stay separate
  — they touch different tables and cannot be folded into the same scan.
- Add composite index `(project_id, phone_number)` to speed up the `phone_number`
  DISTINCT when scoped by project.
- No API contract change — the response shape is identical.

## Files to change

| File | Change |
|------|--------|
| `app/infra/db/repositories/interaction.py` | Rewrite `get_filter_options`: replace the 8-field loop + 3 range queries with a single `SELECT` that uses `array_agg(DISTINCT col) FILTER(...)`, `min()`, `max()`. |
| `app/infra/db/models/interaction.py` | Add `Index("ix_interaction_project_phone", "project_id", "phone_number")` to `__table_args__`. |
| `alembic/versions/014_merge_filter_queries_add_index.py` | New migration: create index `ix_interaction_project_phone` (CONCURRENTLY). Downgrade drops it. |
| `tests/test_interactions.py` | Update `_multi_execute_side_effect` and affected tests to match the new single-query structure (fewer `execute()` calls). Add test verifying the merged query returns same result shape. |

## Detailed design

### 1. Merged interaction aggregation query

```sql
SELECT
  array_agg(DISTINCT status)             FILTER (WHERE status IS NOT NULL),
  array_agg(DISTINCT source)             FILTER (WHERE source IS NOT NULL),
  array_agg(DISTINCT result_call)        FILTER (WHERE result_call IS NOT NULL),
  array_agg(DISTINCT language)           FILTER (WHERE language IS NOT NULL),
  array_agg(DISTINCT aiph_scenario_path) FILTER (WHERE aiph_scenario_path IS NOT NULL),
  array_agg(DISTINCT hangup_reason)      FILTER (WHERE hangup_reason IS NOT NULL),
  array_agg(DISTINCT channel_id)         FILTER (WHERE channel_id IS NOT NULL),
  array_agg(DISTINCT phone_number)       FILTER (WHERE phone_number IS NOT NULL),
  min(start_time),  max(start_time),
  min(dialog_length), max(dialog_length),
  min(duration), max(duration)
FROM interaction
WHERE project_id = :pid   -- omitted when project_id is NULL
```

One scan → 8 distinct arrays + 3 min/max pairs.

### 2. New index

```sql
CREATE INDEX CONCURRENTLY ix_interaction_project_phone
  ON interaction (project_id, phone_number);
```

Helps both the merged query (index-only scan for phone_number per project) and
the existing `_apply_common_filters` phone_number filter path.

### 3. Test updates

The existing `_multi_execute_side_effect` is ordered by call index (calls 0–7 = multi-select,
8–14 = ranges, 15+ = reviewer). After the merge, calls to `session.execute` change:

- **Call 0**: the merged aggregation query → returns a single row with 14 columns
- **Calls 1–4**: QC score ranges (unchanged)
- **Call 5**: reviewer_id distinct (unchanged)
- **Call 6**: channel_name distinct (unchanged)
- **Call 7**: tools_used distinct (unchanged)
- **Call 8**: feedback union (unchanged)

Update `_multi_execute_side_effect` accordingly and verify all existing assertions still pass.

## Commands to run

```bash
ruff format --check .
ruff check .
mypy app tests
pytest
alembic upgrade head   # verify migration applies
alembic downgrade -1   # verify downgrade works
```

## Risks / rollback

- `array_agg(DISTINCT ...)` on very high-cardinality columns (phone_number) builds a large
  array in memory. With a phone-per-interaction pattern this could be 100k+ elements.
  Acceptable for now; if it becomes a problem, phone_number can be excluded from the
  aggregation and served via a separate capped query or removed from filter options entirely.
- Migration uses `CONCURRENTLY` so it won't lock the table, but requires the migration to run
  outside a transaction block (`op.execute` with `postgresql_concurrently=True` or manual SQL).
- Rollback: drop the new index; revert `get_filter_options` to the sequential version.
