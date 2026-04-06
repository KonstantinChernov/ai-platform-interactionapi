# Task 059 — `result_call` filter-options: DISTINCT instead of skip-scan

## 1. Problem

`GET /interactions/filter-options` can hang or run for **minutes** when `get_filter_options` runs the recursive CTE skip-scan (`_skip_scan_distinct`) for **`result_call`**.

On large projects, PostgreSQL often chooses index **`ix_interaction_result_call`** (`result_call` only) and applies **`project_id` / `is_empty` / `dialog_length` as filters**, not as leading index columns. Each recursive step then scans and discards on the order of **hundreds of thousands of rows** per distinct value. With dozens of distinct `result_call` values, wall time grows to **tens of seconds per request** (dominates `asyncio.gather` because it is the slowest sub-query).

`EXPLAIN (ANALYZE)` on the same pattern shows execution time on the order of **60–120+ seconds** for one column, while a plain `SELECT DISTINCT result_call ... WHERE project_id = ...` completes in **under one second** using the composite partial index **`ix_interaction_proj_result_call_active`**.

Other skip-scan columns (`status`, `aiph_scenario_path`, `hangup_reason`) remain cheap for typical cardinalities; **`result_call`** is the outlier.

## 2. Solution

Keep skip-scan for `status`, `aiph_scenario_path`, and `hangup_reason`.

For **`result_call` only**, replace `_skip_scan_distinct` with a single query:

- `SELECT DISTINCT interaction.result_call FROM interaction ...`
- Same `_apply_common_filters` / project `JOIN` rules as today (`needs_project_join` when `dialog_type` is filtered).
- `WHERE result_call IS NOT NULL` (equivalent to current skip-scan predicate).
- `ORDER BY result_call` so the returned list stays sorted like skip-scan.

Implement as a small helper (e.g. `_distinct_ordered_column`) next to `_skip_scan_distinct` in `app/infra/db/repositories/interaction.py`, and wire the `result_call` task in `get_filter_options` to call it.

Update the docstring in `get_filter_options` to state that `result_call` uses DISTINCT, not skip-scan.

## 3. Acceptance criteria

- [ ] `/interactions/filter-options?project_id=<large-project>` returns **within normal API latency** (same order of magnitude as other endpoints), verified manually or against staging DB with a heavy project.
- [ ] Response JSON shape unchanged: `result_call` is still a **list of strings**, sorted.
- [ ] Unit tests: existing `get_filter_options` tests still pass; add at least one test that the **`result_call` path issues SQL containing `DISTINCT`** and **does not** use the recursive `skip` CTE (compile statement strings from mocked `session.execute`, sequential execution without `session_factory`).
- [ ] `ruff format --check .`, `ruff check .`, `mypy .`, `pytest` pass.

## 4. Out of scope

- No migration (indexes already exist).
- No OpenAPI change.
- Changing skip-scan for columns other than `result_call` unless profiling shows the same planner failure.

## 5. References

- Repository: `app/infra/db/repositories/interaction.py` — `_skip_scan_distinct`, `get_filter_options`.
- Partial index: `ix_interaction_proj_result_call_active` on `interaction` model.
- Plan (optional): `.cursor/plans/059-filter-options-result-call-distinct.md` if present.
