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

## Commands to run

1. `git checkout 251b9fc -- <8 files>`
2. Apply post-revert patch (manual edits)
3. `ruff format --check .`
4. `ruff check .`
5. `mypy app tests`
6. `pytest`
7. `git add && git commit`
8. `git push -u origin feat/047-revert-filter-options-to-251b9fc`
9. Create MR via `glab`

## Risks / Rollback

- Alembic migrations 014/015 remain — indexes exist in DB and model; this is consistent.
- The reverted `get_filter_options` uses slower `SELECT DISTINCT` pattern but is correct.
- Rollback: `git revert HEAD` on the branch.
