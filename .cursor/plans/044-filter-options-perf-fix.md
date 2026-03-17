# Plan 044 — Fix get_filter_options disk-full / performance issue

## Problem

`get_filter_options` uses `WHERE interaction.id IN (SELECT id FROM ...)` subquery pattern.
When no selective filters are provided, PostgreSQL materializes millions of IDs into temp files,
causing `DiskFullError: No space left on device`.

## Root Cause

The `_in_filtered` helper wraps every aggregation/distinct query with
`WHERE id IN (SELECT id FROM interaction JOIN project WHERE <filters>)`.
The inner subquery returns essentially the whole table when filters are sparse,
and the IN clause forces materialization of all matching IDs.

## Fix — Apply Filters Directly

Eliminate the `filtered_ids` subquery and `_in_filtered` helper.
Instead, apply `_apply_common_filters` directly to each query with the
appropriate joins. This lets PostgreSQL optimize each query independently
without temp-file materialization.

### Affected queries inside `get_filter_options`:
1. Merged aggregation (array_agg + min/max) — add project join + direct filters
2. phone_number distinct — add project join + direct filters
3. dialog_type distinct — already has project join, apply filters directly
4. qc_range_fields (tts/asr/script/ai scores) — add project join + direct filters
5. reviewer_id distinct — add project join + direct filters
6. channel_name distinct — add project join + direct filters
7. tools_used distinct — add project join + direct filters
8. feedback union — add project join + direct filters to both sub-queries

## Files to Change

| File | Change |
|------|--------|
| `app/infra/db/repositories/interaction.py` | Rewrite `get_filter_options` to apply filters directly |

## Commands to Run

- `ruff format --check .`
- `ruff check .`
- `mypy .`
- `pytest`

## Risks / Rollback

- Pure query-plan optimization, no schema/API changes.
- Same SQL semantics, just different query structure.
- Clean git revert if needed.
