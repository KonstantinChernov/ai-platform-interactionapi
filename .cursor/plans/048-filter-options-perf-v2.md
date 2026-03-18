# 048 — Filter-options performance optimisation v2

## Scope & Assumptions

- `get_filter_options` ran 17+ sequential queries doing Parallel Seq Scan on ~9.7M rows → 750s
- `get_total_count` took ~39s (COUNT over 9.7M rows)
- Existing partial indexes (task 046) were single-column and useless when project_id is in WHERE
- Fix via: composite partial indexes, recursive CTE skip-scan, hardcode enums,
  optimise feedback/tools_used/channel_name, concurrent execution, separate endpoint
- No breaking API contract change for existing endpoints; new `/interactions/filter-options` endpoint added

## Optimisations Applied

1. **Composite partial indexes** — replaced 8 single-column partial indexes with 11 composite
   `(project_id, col) WHERE is_empty = false AND dialog_length != 0` indexes (migration 016)
2. **Recursive CTE skip-scan** — `ORDER BY col LIMIT 1` pattern instead of `MIN(col)`, works
   for all ordered types including UUID; O(K * log N) where K = distinct values
3. **UUID skip-scan for channel_id** — `ORDER BY ... LIMIT 1` avoids `MIN(uuid)` which
   PostgreSQL does not support; reduced channel_id from 21.6s → 1.1s
4. **Hardcoded enums** — `source` and `language` returned from Python enums, no DB query
5. **Eliminated unnecessary project JOIN** — `get_total_count` and filter sub-queries skip
   `JOIN project` when `dialog_type` is not filtered
6. **tools_used partial index** — added `(project_id) WHERE cardinality(tools_used) > 0 AND
   is_empty = false AND dialog_length != 0` index (migration 017) + `cardinality() > 0`
   filter in the query; reduced tools_used from 26s → 2.3s
7. **Optimised feedback query** — UNION of interaction + message feedback leveraging
   `ix_interaction_proj_feedback_active` and `ix_message_interaction_feedback` indexes
8. **Concurrent execution** — all independent sub-queries run via `asyncio.gather()` with
   separate sessions from `async_session_factory`
9. **Separate endpoint** — new `GET /interactions/filter-options` for async frontend loading
10. **channel_name lookup** — queries the small `channel` table using already-computed
    `channel_id` values instead of scanning the full interaction table

## Files Changed

| # | File | Change |
|---|------|--------|
| 1 | `app/infra/db/repositories/interaction.py` | Rewrite `get_filter_options` with skip-scan CTEs (ORDER BY LIMIT 1), remove unnecessary project JOIN, hardcode enums, optimise feedback/channel_name/tools_used, concurrent execution |
| 2 | `app/infra/db/models/interaction.py` | Replace 8 single-column partial indexes with 11 composite `(project_id, col)` + 1 tools_used partial index |
| 3 | `app/infra/db/models/message.py` | Add index on `(interaction_id, feedback) WHERE feedback IS NOT NULL` |
| 4 | `alembic/versions/016_composite_filter_indexes.py` | Migration: create 11 composite indexes + message index CONCURRENTLY, drop old single-column indexes |
| 5 | `alembic/versions/017_tools_used_partial_index.py` | Migration: create tools_used partial index CONCURRENTLY |
| 6 | `app/services/interaction.py` | Add `get_filter_options` as separate method, pass `session_factory` to repo |
| 7 | `app/api/interactions.py` | Add `GET /interactions/filter-options` endpoint |
| 8 | `tests/test_interactions.py` | Update `_multi_execute_side_effect` helper for new task order |

## Commands to Run

- `ruff format --check .`
- `ruff check .`
- `mypy app`
- `pytest`
- `alembic upgrade head` (indexes created CONCURRENTLY)

## Performance Results

Tested with `project_id=6d57c96a-...&is_empty=false` (~9.7M rows):

| Metric | Before | After |
|--------|--------|-------|
| filter-options (warm) | ~750s | 3.9s |
| list_interactions total | ~797s | ~39s |

Per-task warm-cache breakdown (concurrent wall time = max):

| Task | Time |
|------|------|
| status, aiph_scenario_path, hangup_reason | 0.9–1.1s |
| channel_id, dialog_length, duration, start_date | 1.0–1.1s |
| result_call | 1.6s |
| tts_score, asr_score | 1.3–1.4s |
| feedback, tools_used | 2.3s |
| script_score, ai_score, reviewer_id | 2.7s |
| channel_name | 0.9s |

## Risks / Rollback

- 12 new indexes ≈ ~500MB–1GB additional disk (tools_used index is tiny)
- `CONCURRENTLY` avoids table locks but takes minutes on 10M rows
- Recursive CTE skip-scan assumes low cardinality per field
- Rollback: `git revert` + `alembic downgrade`
