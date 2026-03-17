# 046 — Fix filter options DiskFullError (v2)

## Problem

Task 044 replaced the `IN (subquery)` pattern with direct filter application,
but the `DiskFullError` persists because:

1. **Every sub-query unconditionally JOINs the `project` table** via `_filtered()`,
   even when no `dialog_type` filter is active. The only filter that needs the
   project table is `dialog_type`. Removing the unnecessary JOIN eliminates a
   hash-join that creates temp files.

2. **4 separate QC score queries + 1 reviewer query** each do a full
   `qc → interaction → project` join chain. Merging them into a single query
   reduces 5 full scans to 1.

## Fix

1. Make the project JOIN in `_filtered()` conditional — only add it when
   `dialog_type` is present in `filter_kwargs`.
2. Merge the 4 QC range queries + reviewer distinct query into one merged query.

Total queries: 12 → 8, project JOINs removed from most queries when
`dialog_type` is not filtered.

## Files to Change

| File | Change |
|------|--------|
| `app/infra/db/repositories/interaction.py` | Conditional project JOIN in `_filtered()`; merge QC + reviewer queries. |

## Verification

- `ruff format --check .`
- `ruff check .`
- `mypy .`
- `pytest`
