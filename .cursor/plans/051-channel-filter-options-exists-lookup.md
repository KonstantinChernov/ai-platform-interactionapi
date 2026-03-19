# Plan 051 — Channel filter-options EXISTS lookup

## Scope & assumptions
- Replace the slow skip-scan CTE for `channel_id` in `get_filter_options` with a single
  `EXISTS` query against the small `channel` table (~9 rows).
- The same query returns both `channel_id` and `channel_name`, eliminating the post-task
  sequential lookup.
- No DB schema or migration changes required.
- No API contract changes (response shape unchanged).

## Files to change

| File | Change |
|------|--------|
| `app/infra/db/repositories/interaction.py` | Remove `channel_id` from `skip_scan_fields`. Add `_channel_task` using EXISTS subquery on `channel` table. Remove post-task `channel_name` lookup block. Unpack channel task result into `channel_id` and `channel_name` keys. |
| `tests/test_interactions.py` | Update `_multi_execute_side_effect` task_specs (remove `channel_id` skip-scan entry, add `channel` task type). Update `test_get_filter_options_uuid_stringified` to use new channel mock data. Add positive/negative tests for channel EXISTS query behavior. |

## Commands to run
1. `ruff format --check .`
2. `ruff check .`
3. `mypy .`
4. `pytest`

## Risks / rollback
- **Low risk**: simpler query, touches fewer rows than skip-scan.
- **Rollback**: `git revert` — no DB changes, no migrations.
