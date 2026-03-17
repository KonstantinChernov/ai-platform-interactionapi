# 044 — Fix get_filter_options disk-full / performance issue

## 1. Goal

Eliminate `DiskFullError` caused by `get_filter_options` materializing millions of
interaction IDs into PostgreSQL temp files when no selective filters are active.

## 2. Problem

`get_filter_options` (introduced in 042, refined in 043) used a two-step pattern:

1. Build a `filtered_ids` subquery: `SELECT id FROM interaction JOIN project WHERE <filters>`
2. For every aggregation/distinct query, filter via `WHERE interaction.id IN (SELECT id FROM filtered_ids)`

When filters are sparse (e.g. no `project_id`), the subquery returns the entire
table. PostgreSQL materializes all matching IDs into temp files for the `IN` hash
join, filling the disk:

```
sqlalchemy.exc.DBAPIError: ... DiskFullError:
could not write to file "base/pgsql_tmp/..." : No space left on device
```

## 3. Fix Applied

Replaced the `filtered_ids` subquery + `_in_filtered` helper with a `_filtered()`
helper that applies `_apply_common_filters` **directly** to each query (adding the
project JOIN inline). This lets PostgreSQL optimize each query independently
without temp-file materialization.

### Before (old pattern)

```python
base = select(interaction_model.id).join(project_model, ...)
base = self._apply_common_filters(base, ...)
filtered_ids = base.subquery()

def _in_filtered(q):
    return q.where(interaction_model.id.in_(select(filtered_ids.c.id)))

merged_query = _in_filtered(select(array_agg(...), ...))
phone_query  = select(distinct(phone)).where(id.in_(select(filtered_ids.c.id)), ...)
# ... same for dialog_type, qc scores, reviewer, channel_name, tools_used, feedback
```

### After (direct filter application)

```python
def _filtered(q, *, has_project_join=False):
    if not has_project_join:
        q = q.join(project_model, interaction_model.project_id == project_model.id)
    return self._apply_common_filters(q, interaction_model, project_model, **filter_kwargs)

merged_query = _filtered(select(array_agg(...), ...))
phone_query  = _filtered(select(distinct(phone)).where(phone.isnot(None)))
# ... same for all sub-queries
```

Generated SQL changes from:
```sql
SELECT array_agg(...) FROM interaction
WHERE interaction.id IN (SELECT id FROM interaction JOIN project WHERE ...)
```
to:
```sql
SELECT array_agg(...) FROM interaction JOIN project WHERE ...
```

## 4. Files Changed

| File | Change |
|------|--------|
| `app/infra/db/repositories/interaction.py` | Rewrote `get_filter_options`: removed `filtered_ids` subquery and `_in_filtered` helper; introduced `_filtered()` closure that applies project JOIN + `_apply_common_filters` directly to each query. |

## 5. Verification

- [x] `ruff format --check .` — clean
- [x] `ruff check .` — clean
- [x] `mypy .` — `Success: no issues found in 52 source files`
- [x] `pytest` — 582 passed

## 6. Risks / Rollback

- **Semantics**: Identical — same filter conditions, same result shape. Only the
  query plan changes (no intermediate ID materialization).
- **Rollback**: Clean `git revert`, no migration involved.
- **Monitoring**: If any sub-query hits a new edge case with multiple JOINs from
  `_apply_common_filters` (e.g. `llm_meta` JOIN + `qc` EXISTS), monitor query
  plans after deploy. All existing tests pass with the new structure.
