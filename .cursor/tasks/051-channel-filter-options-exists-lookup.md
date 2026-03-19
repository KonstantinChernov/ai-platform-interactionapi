Task 051 — Speed up channel_id/channel_name filter-options via EXISTS on channel table

## 1. Problem

The `channel_id` skip-scan CTE in `get_filter_options` is the single biggest bottleneck
of the `/filter-options` endpoint — **31 seconds** out of a 32-second total wall time
(all tasks run concurrently so total ≈ slowest task).

The current approach runs a recursive CTE skip-scan on the large `interaction` table
to collect distinct `channel_id` values, then does a second sequential lookup on
the `channel` table to resolve names. The skip-scan is slow because:

- The composite partial index `ix_interaction_proj_channel_id_active` is
  `(project_id, channel_id) WHERE is_empty = false AND dialog_length != 0`.
  When no `project_id` filter is active the `project_id` prefix makes the index
  unusable for a bare `ORDER BY channel_id` scan.
- UUIDs are randomly distributed, making ordering and comparison expensive.
- The interaction table is large; even O(K * log N) is expensive per iteration.

Meanwhile the `channel` table itself is tiny (~9 rows).

## 2. Solution

Replace the skip-scan CTE on `interaction` + sequential `channel_name` lookup with a
**single query on the `channel` table using `EXISTS` against `interaction`**.

This inverts the lookup: iterate the small `channel` table (~9 rows) and for each
channel check whether at least one matching interaction exists. The `EXISTS` probe
uses the FK index `ix_interaction_project_channel_start (project_id, channel_id, start_time)`
or the partial index `ix_interaction_proj_channel_id_active` — a single index seek per
channel row, so total cost is O(K) index probes where K ≈ 9.

Both `channel_id` and `channel_name` are returned from the same query, eliminating
the separate sequential `channel_name` lookup.

### Approach

Replace the `channel_id` entry in `skip_scan_fields` and the post-task `channel_name`
lookup with a single concurrent task `_channel_task` that:

```python
async def _channel_task(session: AsyncSession) -> tuple[list[str], list[str]]:
    channel_model = self._get_channel_model()

    exists_q = (
        select(literal(1))
        .select_from(interaction_model)
    )
    if needs_project_join:
        exists_q = exists_q.join(project_model, interaction_model.project_id == project_model.id)
    exists_q = self._apply_common_filters(
        exists_q, interaction_model, project_model, **filter_kwargs
    )
    exists_q = exists_q.where(
        interaction_model.channel_id == channel_model.id
    ).correlate(channel_model)

    q = (
        select(channel_model.id, channel_model.name)
        .where(exists_q.exists())
    )
    rows = await session.execute(q)
    channel_ids: list[str] = []
    channel_names: list[str] = []
    for cid, cname in rows.all():
        channel_ids.append(str(cid))
        if cname is not None:
            channel_names.append(cname)
    return channel_ids, channel_names
```

The task returns both lists; after execution, set `result["channel_id"]` and
`result["channel_name"]` from the tuple — no separate post-task lookup needed.

### Expected performance

- Before: `channel_id` skip-scan ≈ 31,000 ms + `channel_name` lookup ≈ 1,000 ms
- After: single `EXISTS` query ≈ few ms (9 index probes)
- Total endpoint wall time drops from ~32s to ~16s (next bottleneck: `tts_score` at ~16s)

## 3. Files to Change

| File | Change summary |
|------|----------------|
| `app/infra/db/repositories/interaction.py` | Remove `channel_id` from `skip_scan_fields`. Add `_channel_task` that queries `channel` table with `EXISTS` subquery against `interaction`, returns both `channel_id` and `channel_name` lists. Remove the post-task `channel_name` sequential lookup block. |
| `tests/test_interactions.py` | Add/update tests for `get_filter_options`: verify `channel_id` and `channel_name` are returned correctly, verify they are scoped by active filters (e.g. `project_id` filter narrows returned channels). |

## 4. Constraints

- Filter-options must only show channels with **at least one matching interaction**
  given the incoming filters — not all channels from the `channel` table.
- The `_apply_common_filters` call inside the `EXISTS` subquery must include all
  incoming `filter_kwargs` so the channel list narrows when the user applies filters.
- Use `.correlate(channel_model)` on the `EXISTS` subquery to prevent SQLAlchemy
  auto-correlation issues (same pattern as task 050).

## 5. Test Plan

### Positive cases
- `get_filter_options(is_empty=False)` with no other filters — returns all channels
  that have at least one non-empty interaction.
- `get_filter_options(project_id=<uuid>)` — returns only channels belonging to that
  project's interactions.
- `get_filter_options(dialog_type=DialogType.LLM)` — returns only channels with LLM
  interactions.
- `channel_name` list matches names of returned `channel_id` values.

### Negative / edge cases
- `get_filter_options(project_id=<non-existent-uuid>)` — returns empty `channel_id`
  and `channel_name` lists.
- A channel that exists in the `channel` table but has zero matching interactions
  is NOT returned.

### Performance
- Measure wall time of `channel_id`+`channel_name` task; should be < 100ms.

### Regression
- All existing filter-options tests pass unchanged.
- `list_interactions` with `channel_id` and `channel_name` filters still works.

## 6. Verification

- [ ] `ruff format --check .`
- [ ] `ruff check .`
- [ ] `mypy .`
- [ ] `pytest` — all existing + new tests pass
- [ ] Manual test: `GET /interactions/filter-options?is_empty=false` returns correct
      `channel_id` and `channel_name` lists
- [ ] Compare timing logs: `channel_id` task < 100ms (was 31,000ms)

## 7. Risks / Rollback

- **Low risk**: The query is simpler and touches fewer rows than the current skip-scan.
  The `EXISTS` pattern is well-understood and index-friendly.
- **Rollback**: `git revert` — no DB changes, no migrations.
