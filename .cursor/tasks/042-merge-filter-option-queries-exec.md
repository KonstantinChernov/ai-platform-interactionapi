# 042 — Merge filter-option DISTINCT queries (execution plan)

## Scope

Merge 11 sequential queries (8 `SELECT DISTINCT` + 3 range `min/max`) against the
`interaction` table into 1 aggregation query using `array_agg(DISTINCT ...) FILTER (WHERE ... IS NOT NULL)`
and `min()`/`max()`. Add composite index `(project_id, phone_number)`.

No API contract change.

## Files to change

| File | Change |
|------|--------|
| `tests/test_interactions.py` | Rewrite `_multi_execute_side_effect` for new single-query structure. Update existing tests. Add test verifying merged query returns same shape. |
| `app/infra/db/repositories/interaction.py` | Rewrite `get_filter_options`: replace 8-field loop + 3 range queries with single `SELECT` using `array_agg(DISTINCT ...)`. |
| `app/infra/db/models/interaction.py` | Add `Index("ix_interaction_project_phone", "project_id", "phone_number")` to `__table_args__`. |
| `alembic/versions/014_merge_filter_queries_add_index.py` | New migration: create index `ix_interaction_project_phone`. Downgrade drops it. |

## Commands to run

```bash
ruff format --check .
ruff check .
mypy app tests
pytest
```

## Risks / rollback

- `array_agg(DISTINCT ...)` on high-cardinality columns (phone_number) may consume memory.
  Acceptable for now; can exclude phone_number if needed.
- Rollback: drop index, revert `get_filter_options` to sequential version.
