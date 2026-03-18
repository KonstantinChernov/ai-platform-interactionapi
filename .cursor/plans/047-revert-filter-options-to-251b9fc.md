# Plan 047: Revert filter-options code to commit 251b9fc

## Scope & Assumptions

- Revert 8 code/test files to their state at commit `251b9fc` (the merge-to-main baseline).
- **Keep untouched**: Alembic migrations (014, 015), model file with indexes (`app/infra/db/models/interaction.py`), `.cursor/` files.
- After revert, apply a post-revert patch to remove `phone_number` from filter options (it was present at 251b9fc but is no longer wanted).

## Files to change

| File | Action |
|------|--------|
| `app/api/export.py` | Revert to 251b9fc |
| `app/api/interactions.py` | Revert to 251b9fc |
| `app/infra/db/repositories/interaction.py` | Revert to 251b9fc |
| `app/schemas/interaction.py` | Revert to 251b9fc |
| `app/services/export.py` | Revert to 251b9fc |
| `app/services/interaction.py` | Revert to 251b9fc |
| `tests/test_export.py` | Revert to 251b9fc |
| `tests/test_interactions.py` | Revert to 251b9fc |

### Post-revert patch (remove phone_number)

| File | Action |
|------|--------|
| `app/infra/db/repositories/interaction.py` | Remove `("phone_number", ...)` from `multi_select_interaction_fields` |
| `tests/test_interactions.py` | Remove `"phone_number"` from `EXPECTED_FILTER_KEYS`, remove phone_number tests, update `_multi_execute_side_effect` |

### Enhancement: filter options accept all filters (not only project_id)

Make `get_filter_options` apply the same filters as `_apply_common_filters` so filter-option
values reflect only the rows matching the currently active filters.

**Approach**: Each filter-option query joins `project_model` and calls `_apply_common_filters(**filter_kwargs)`.
No subquery-IDs pattern — filters are applied directly on each query via WHERE/EXISTS/JOIN clauses.

| File | Action |
|------|--------|
| `app/infra/db/repositories/interaction.py` | Change `get_filter_options(project_id)` → `get_filter_options(**filter_kwargs)`. Replace `_project_filter()` with `_filtered()` that wraps `_apply_common_filters`. Each query adds `.select_from(interaction_model).join(project_model, ...)` before `_filtered()`. |
| `app/services/interaction.py` | Change `get_filter_options(project_id)` → `get_filter_options(**filter_kwargs)`. In `list_interactions`, pass `**filter_kwargs` instead of just `project_id`. |
| `tests/test_interactions.py` | Update repo test calls from `get_filter_options(uuid4())` → `get_filter_options(project_id=uuid4())`. Add test verifying filters are forwarded to `get_filter_options`. |

## Commands to run

1. `git checkout 251b9fc -- <8 files>`
2. Apply post-revert patch (manual edits)
3. Apply filter-options enhancement
4. `ruff format --check .`
5. `ruff check .`
6. `mypy app tests`
7. `pytest`
8. `git add && git commit`
9. `git push -u origin feat/047-revert-filter-options-to-251b9fc`
10. Create MR via `glab`

## Risks / Rollback

- Alembic migrations 014/015 remain — indexes exist in DB and model; this is consistent.
- The reverted `get_filter_options` uses `SELECT DISTINCT` pattern but is correct.
- Filter-option queries now join project table and apply all filters — slightly more complex SQL but no subquery IDs overhead.
- Rollback: `git revert HEAD` on the branch.
