# Plan 053: Interactions List Bugfixes (AIPL-384)

## Scope & Assumptions

Three bugs in the interactions list / filter-options endpoints. No DB migrations needed.

- **Bug 1**: Default ordering uses `start_time` (nullable external timestamp) instead of `created_at` (server-generated, always populated). Fix: change `order_by` in `get_list` and `get_for_export`.
- **Bug 2**: When `start_date == end_date`, the `<=` comparison returns only exact-midnight matches. Fix: change to half-open interval `[start_date, end_date + 1 day)` using `< end_date + timedelta(days=1)`.
- **Bug 3**: QC score `exists()` subquery in `_apply_common_filters` lacks `.correlate(model)`, causing `InvalidRequestError` when `get_filter_options` has `qc_model` in the outer FROM. Fix: add `.correlate(model)`.

## Files to Change

| File | Changes |
|------|---------|
| `app/infra/db/repositories/interaction.py` | Bug 1: line 392, 758 — `order_by(model.created_at.desc())` |
| `app/infra/db/repositories/interaction.py` | Bug 2: line 185-186 — `< end_date + timedelta(days=1)` |
| `app/infra/db/repositories/interaction.py` | Bug 3: line 279 — `.correlate(model)` |
| `app/schemas/interaction.py` | Update `end_date` field description |
| `tests/test_interactions.py` | Add tests for all three fixes |

## Commands to Run

- `ruff format --check .`
- `ruff check .`
- `mypy .`
- `pytest`

## Risks / Rollback

- **Bug 1**: Low risk — ordering change. No DB migration needed.
- **Bug 2**: Medium risk — behavioral change for `end_date`. All known callers use date-level precision.
- **Bug 3**: Low risk — `.correlate(model)` is a no-op for existing callers except filter-options QC tasks.
- **Rollback**: `git revert` — no DB changes.
