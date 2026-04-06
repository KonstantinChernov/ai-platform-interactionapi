# Plan 059 — `result_call` filter-options: DISTINCT instead of skip-scan

## Scope & assumptions

- `result_call` has high cardinality on large projects, making the recursive CTE
  skip-scan (`_skip_scan_distinct`) a performance bottleneck (60–120 s vs < 1 s
  for a plain `SELECT DISTINCT`).
- The composite partial index `ix_interaction_proj_result_call_active` already
  exists, so no migration is needed.
- Other skip-scan columns (`status`, `aiph_scenario_path`, `hangup_reason`)
  remain unchanged — they benefit from skip-scan at low cardinality.

## Files to change

| File | Change |
|------|--------|
| `app/infra/db/repositories/interaction.py` | Add `_distinct_ordered_column` helper; remove `result_call` from `skip_scan_fields`; add a dedicated task using `_distinct_ordered_column`; update `get_filter_options` docstring. |
| `tests/test_interactions.py` | Update `_multi_execute_side_effect` task order (result_call moves from skip-scan pos 1 → after hangup_reason pos 3); add test verifying `result_call` SQL uses `DISTINCT` and not recursive CTE. |

## Implementation details

1. **`_distinct_ordered_column`** method on `InteractionRepository`:
   - `SELECT DISTINCT <column> FROM interaction [JOIN project ...] WHERE <common_filters> AND <column> IS NOT NULL ORDER BY <column>`
   - Same `_apply_common_filters` / project JOIN logic.
   - Returns `list[Any]`.

2. **Wire in `get_filter_options`**:
   - Remove `("result_call", interaction_model.result_call)` from `skip_scan_fields`.
   - After the skip-scan loop, add a new async task that calls `_distinct_ordered_column` for `result_call`.
   - Insert it before the `start_date` task so task order becomes:
     `status(0) → aiph_scenario_path(1) → hangup_reason(2) → result_call(3) → start_date(4) → …`

3. **Test: `test_get_filter_options_result_call_uses_distinct_not_skip_scan`**:
   - Exercise `get_filter_options` with `session_factory=None` (sequential execution).
   - Capture the SQL statement from `session.execute` call at position 3 (result_call).
   - Compile to string and assert `"DISTINCT"` present and `"skip"` / `RECURSIVE` absent.

## Commands to run

```bash
ruff format --check .
ruff check .
mypy .
pytest
```

## Risks / rollback

- **Risk:** Task position change breaks existing test side-effects.
  **Mitigation:** Update `_multi_execute_side_effect` task_specs to match new order.
- **Rollback:** Revert the single commit; no migration involved.
