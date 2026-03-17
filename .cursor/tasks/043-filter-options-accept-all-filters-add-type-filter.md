Task 043 — Filter options must accept all endpoint filters; add interaction.type filter

## 1. Goal

Four related gaps to close:

1. **`get_filter_options` accepts only `project_id`** — it must accept the same
   incoming filters as the list endpoint so that dropdown values cascade (selecting
   one filter narrows the options shown for other filters).
2. **Missing `interaction.type` (EntityType: VOICE/CHAT) filter** — neither the
   list endpoint, export endpoint, `_apply_common_filters`, nor `get_filter_options`
   support filtering by `interaction.type`.
3. **Export endpoint filter parity** — once (1) and (2) are done, the export
   endpoint must also accept the `type` filter so it stays in sync.
4. **`phone_number` in merged aggregation causes excessive DB memory usage** —
   `array_agg(DISTINCT phone_number)` is high-cardinality (100k+ values) and
   bloats the aggregation node's memory. Extract it into a separate
   `SELECT DISTINCT` query that can use an index-only scan.

## 2. Current State

- `GET /interactions` accepts ~25 filter query parameters but **not** `type`
  (EntityType).
- `GET /interactions/export/dialogs` mirrors the list filters but also lacks `type`.
- `InteractionService.get_filter_options(project_id)` only takes `project_id`;
  `InteractionRepository.get_filter_options(project_id)` scopes aggregations with a
  simple `WHERE interaction.project_id = :pid` helper — no other filters are applied.
- `_apply_common_filters` handles all current filters but has no `type` clause.
- `InteractionFilterParamsFull` schema has no `type` field.
- The `Interaction` model has `type: Mapped[EntityType]` (VOICE/CHAT) with an
  existing index `ix_interaction_type`.

## 3. Scope & Requirements

### 3.1 Add `type` filter everywhere

| Layer | Change |
|-------|--------|
| `app/api/interactions.py` | Add `type: EntityType \| None = Query(default=None, ...)` query param; pass to service. |
| `app/api/export.py` | Same query param; pass to `ExportService.export_dialogs_xlsx`. |
| `app/schemas/interaction.py` | Add `type` to `InteractionFilterParamsFull`. |
| `app/services/interaction.py` | Accept `type` in `list_interactions`; forward to repo methods and `get_filter_options`. |
| `app/services/export.py` | Accept `type` in `export_dialogs_xlsx`; forward to repo. |
| `app/infra/db/repositories/interaction.py` | Add `type` to `_apply_common_filters` (`query.where(model.type == type)`), `get_list`, `get_total_count`, `get_for_export` signatures. |

### 3.2 Make `get_filter_options` accept all filters

The idea: `get_filter_options` should apply the same `_apply_common_filters` logic so
that when a user selects e.g. `project_id=X` and `status=Y`, the returned option
values (channel names, tools, feedback values, etc.) reflect only the interactions
matching those active filters.

| Layer | Change |
|-------|--------|
| `app/services/interaction.py` | Change `get_filter_options(project_id)` → `get_filter_options(**filter_kwargs)` (accept the full filter dict, same as `list_interactions`). In `list_interactions`, pass `filter_kwargs` (already built) to `get_filter_options` instead of only `project_id`. |
| `app/infra/db/repositories/interaction.py` | Rewrite `get_filter_options` to accept the same kwargs as `_apply_common_filters`. Build the base aggregation queries on top of a CTE/subquery produced by `_apply_common_filters` so that all existing filter logic is reused. Replace the manual `_project_filter` helper with the shared filter. |

#### Implementation approach (repository)

```python
async def get_filter_options(self, **filter_kwargs: Any) -> dict[str, Any]:
    model = self._get_model()
    project_model = self._get_project_model()
    # Base filtered subquery
    base = (
        select(model.id)
        .join(project_model, model.project_id == project_model.id)
    )
    base = self._apply_common_filters(base, model, project_model, **filter_kwargs)
    filtered_ids = base.subquery()

    # Then all aggregation queries use:
    #   .where(interaction_model.id.in_(select(filtered_ids.c.id)))
    # instead of the old _project_filter helper.
    ...
```

This guarantees filter parity without duplicating WHERE logic.

### 3.3 Add `type` to filter option values

`get_filter_options` should return a `"type"` key with distinct non-null values
of `interaction.type` (list of EntityType strings, e.g. `["VOICE", "CHAT"]`),
scoped by the active filters.

Add to the merged aggregation query:
```python
func.array_agg(func.distinct(interaction_model.type)).filter(
    interaction_model.type.isnot(None)
)
```

### 3.4 Extract `phone_number` from merged aggregation into a separate query

`array_agg(DISTINCT phone_number)` is currently inside the merged aggregation
query alongside 7 low-cardinality columns. `phone_number` is a free-form
`String(50)` — effectively one unique value per interaction — so for a large
project this means 100k+ distinct values that PostgreSQL must hash, deduplicate,
and materialize as a single massive array *inside the same aggregation node* that
handles the other columns. This bloats memory by tens of MB per call.

**Fix**: remove `phone_number` from the merged `array_agg` and fetch it with a
standalone `SELECT DISTINCT` query that uses the same filtered subquery from 3.2,
so all active filters (project_id, status, date range, type, etc.) cascade into
the phone_number options just like every other filter:

```python
phone_query = (
    select(func.distinct(interaction_model.phone_number))
    .where(
        interaction_model.id.in_(select(filtered_ids.c.id)),
        interaction_model.phone_number.isnot(None),
    )
)
rows = await self._session.execute(phone_query)
result["phone_number"] = [v for (v,) in rows.all()]
```

When only `project_id` is active (common case), the planner can use
`ix_interaction_project_phone(project_id, phone_number)` for an index-only scan.
The merged aggregation drops to 7 low-cardinality columns with negligible memory
overhead.

Cost: one extra `session.execute()` call. Benefit: aggregation memory drops from
~10 MB to ~1 KB for the hash sets.

### 3.5 Add `dialog_type` to filter option values

While at it, `dialog_type` (from project) is a filter param but not returned in
filter options. Add it similarly by joining project:
```python
func.array_agg(func.distinct(project_model.dialog_type)).filter(
    project_model.dialog_type.isnot(None)
)
```
This requires the merged aggregation query to also join project (which the
subquery approach above already provides).

## 4. Files to Change

| File | Change |
|------|--------|
| `app/api/interactions.py` | Add `type` query param. |
| `app/api/export.py` | Add `type` query param. |
| `app/schemas/interaction.py` | Add `type` to `InteractionFilterParamsFull`. |
| `app/services/interaction.py` | Add `type` to `list_interactions`; change `get_filter_options` signature. |
| `app/services/export.py` | Add `type` to `export_dialogs_xlsx`. |
| `app/infra/db/repositories/interaction.py` | Add `type` to `_apply_common_filters`, `get_list`, `get_total_count`, `get_for_export`; rewrite `get_filter_options` to accept all filters via subquery; extract `phone_number` from merged aggregation into a separate `SELECT DISTINCT` query. |
| `tests/test_interactions.py` | Tests for `type` filter on list/export; tests confirming filter options are scoped by active filters; verify phone_number returned correctly from separate query. |

## 5. Test Plan

### type filter
- Filter `type=VOICE` → only VOICE interactions returned.
- Filter `type=CHAT` → only CHAT interactions returned.
- `type=None` → both types returned.
- `type` combined with existing filters (e.g. `project_id + type`) → intersection.
- Export endpoint with `type` filter → only matching interactions exported.
- filter options include `type` key with correct distinct values.

### filter_options scoped by active filters
- Call list with `project_id=X` → filter options contain only values from
  project X's interactions (already the case but verify).
- Call list with `status=Y` → filter options for `channel_name`, `tools_used`,
  etc. contain only values from interactions with that status.
- Call list with `type=VOICE` → filter options reflect only VOICE interactions.
- Empty result set → all option lists are empty, ranges are null.

### dialog_type in filter options
- filter options include `dialog_type` key with `["RASA"]`, `["LLM"]`, or both.

### phone_number separate query
- filter options include `phone_number` key with correct distinct values.
- `phone_number` values are scoped by all active filters (e.g. `status=X` narrows
  the returned phone numbers to only those appearing in interactions with that status).
- Combining multiple filters (e.g. `project_id + type + status`) correctly
  intersects — only phone numbers from matching interactions are returned.
- Large cardinality does not inflate merged aggregation memory.

### Negative / edge cases
- Invalid `type` enum value → 422.
- No interactions match filters → filter options all empty.
- `type` filter with `is_empty=True` → includes empty interactions of that type.

## 6. Verification

- [ ] `ruff format --check .`
- [ ] `ruff check .`
- [ ] `mypy .`
- [ ] `pytest` — all existing + new tests pass
- [ ] OpenAPI docs show `type` query parameter on both endpoints
- [ ] Filter options respond with `type` and `dialog_type` keys

## 7. Risks / Rollback

- **Performance**: Using a subquery (filtered interaction IDs) as the base for all
  aggregation queries is an N+1 risk if the subquery is expensive. Mitigate by
  ensuring the subquery uses indexed columns. The existing indexes
  (`ix_interaction_type`, `ix_interaction_project_id`, etc.) should keep this fast.
  Monitor query plans if filter-option latency increases.
- **phone_number cardinality**: Even as a separate query, returning 100k+ phone
  numbers in the filter options JSON is heavy. If this becomes a UX/bandwidth
  problem, a follow-up could replace the flat list with a paginated typeahead
  search endpoint. For now, the separate query eliminates the DB-side memory
  bloat which is the immediate concern.
- **Rollback**: All changes are additive (new optional query parameter, wider
  signature). Reverting is a clean git revert with no data migration.
