Task 041 - Implement DB-Level Filtering for channel_name, tools_used, and feedback

Parent task: 040 (AIPL-324)

1. Goal
Add actual filtering (query parameter acceptance + database-level WHERE clauses) for three
filter dimensions whose **option values** are already returned in the list response but
cannot yet be used to narrow results: `channel_name`, `tools_used`, and `feedback`.
All filtering must happen at the SQL query level — no post-fetch Python filtering.

2. Scope
- Add `channel_name`, `tools_used`, and `feedback` query parameters to `GET /interactions`.
- Add the same three query parameters to `GET /interactions/export/dialogs` so the export
  endpoint applies identical filters as the list endpoint.
- Propagate the new parameters through router → service → repository for both endpoints.
- Implement the SQL-level filtering in `InteractionRepository._apply_common_filters`.
- Update the `InteractionFilterParamsFull` schema.
- Update the OpenAPI spec description / annotations where applicable.
- Write comprehensive tests (unit + integration).

3. Current State
- `get_filter_options()` already returns distinct values for `channel_name`,
  `tools_used`, and `feedback` (lines 478-510 of `app/infra/db/repositories/interaction.py`).
- `InteractionShortResponse` already surfaces `channel_name`, `tools_used`, and `feedback` fields.
- There are **no** corresponding query parameters on the `GET /interactions` endpoint,
  and `_apply_common_filters` has no clauses for them.
- The `InteractionFilterParamsFull` Pydantic model has no fields for these filters.

4. Requirements

4.1 `channel_name` filter (multi-select, list[str])
- Accept `channel_name: list[str] | None` as a query parameter.
- At the DB level: JOIN `channel` on `interaction.channel_id = channel.id` and
  filter `WHERE channel.name IN (:names)`.
- The JOIN on `channel` already happens in `get_list` via `joinedload(model.channel)`;
  ensure no duplicate join issues — use `exists()` subquery or conditional join.

4.2 `tools_used` filter (multi-select, list[str])
- Accept `tools_used: list[str] | None` as a query parameter.
- At the DB level: filter interactions where the `tools_used` ARRAY column
  overlaps with the provided list. Use PostgreSQL `&&` (overlap) operator
  via SQLAlchemy `interaction.tools_used.overlap(values)` or equivalent
  `func.array_cat` / `any()` approach.
- Semantics: return interactions that used **any** of the specified tools
  (OR semantics, not AND).

4.3 `feedback` filter (multi-select, list[str])
- Accept `feedback: list[str] | None` as a query parameter.
- At the DB level: return interactions where `interaction.feedback IN (:values)`
  **OR** there exists a message with `message.feedback IN (:values)`.
- Use an OR of two conditions:
  1. `interaction.feedback.in_(values)`
  2. `exists(select(1).where(message.interaction_id == interaction.id, message.feedback.in_(values)))`
- This matches the semantics of the filter-option union already computed in
  `get_filter_options`.

5. Files to Change

| File | Change |
|------|--------|
| `app/schemas/interaction.py` | Add `channel_name: list[str] \| None`, `tools_used: list[str] \| None`, `feedback: list[str] \| None` to `InteractionFilterParamsFull`. |
| `app/api/interactions.py` | Add three new `Query()` parameters; pass them to the service. |
| `app/api/export.py` | Add the same three new `Query()` parameters; pass them to `ExportService.export_dialogs_xlsx`. |
| `app/services/interaction.py` | Accept and forward the new filter params to repository methods (`get_list`, `get_total_count`, `get_for_export`). |
| `app/services/export.py` | Accept and forward the new filter params to `InteractionRepository.get_for_export`. |
| `app/infra/db/repositories/interaction.py` | Add the three filter params to `_apply_common_filters`, `get_list`, `get_total_count`, and `get_for_export`. Implement SQL clauses. |
| `tests/` | Add/update unit and integration tests (including export endpoint). |

6. Implementation Notes

6.1 `_apply_common_filters` additions (pseudo-code)

```python
# channel_name
if channel_name is not None:
    channel_model = self._get_channel_model()
    query = query.where(
        exists().where(
            channel_model.id == model.channel_id,
            channel_model.name.in_(channel_name),
        )
    )

# tools_used (overlap — any match)
if tools_used is not None:
    query = query.where(model.tools_used.overlap(tools_used))

# feedback (interaction OR message level)
if feedback is not None:
    message_model = self._get_message_model()
    query = query.where(
        model.feedback.in_(feedback)
        | exists().where(
            message_model.interaction_id == model.id,
            message_model.feedback.in_(feedback),
        )
    )
```

6.2 Query parameter signature addition (router)

```python
channel_name: list[str] | None = Query(
    default=None,
    description="Filter by channel name (multi-select, exact match against channel.name)",
)
tools_used: list[str] | None = Query(
    default=None,
    description="Filter by tools used (multi-select, interactions using ANY of the specified tools)",
)
feedback: list[str] | None = Query(
    default=None,
    description="Filter by feedback value (multi-select, matches interaction.feedback OR message.feedback)",
)
```

7. Test Plan

- **Positive cases**:
  - Filter by a single `channel_name` → only interactions linked to that channel returned.
  - Filter by multiple `channel_name` values → union of matching interactions.
  - Filter by a single `tools_used` → only interactions whose `tools_used` array contains that tool.
  - Filter by multiple `tools_used` → interactions containing any of the tools (OR).
  - Filter by `feedback` present on `interaction.feedback` → matched.
  - Filter by `feedback` present only on `message.feedback` → matched.
  - Combined filters (e.g., `channel_name` + `tools_used`) → intersection.
- **Negative cases**:
  - Non-existent `channel_name` value → empty result.
  - Non-existent `tools_used` value → empty result.
  - Non-existent `feedback` value → empty result.
  - `tools_used=[]` / `channel_name=[]` edge case handling (should return all or none, decide and document).
- **Edge cases**:
  - Interaction with `tools_used = []` (empty array) is excluded when filtering by a tool.
  - Interaction with `feedback = NULL` and no messages with feedback → excluded from feedback filter.
  - `channel_name` filter when interaction has `channel_id = NULL` → excluded.
- **Count consistency**:
  - `get_total_count` returns correct count matching `get_list` with the same filters.
- **Export consistency**:
  - `get_for_export` applies the same filters correctly.

8. Verification
- [ ] `ruff format --check .` passes
- [ ] `ruff check .` passes
- [ ] `mypy .` passes
- [ ] `pytest` passes, including all new tests
- [ ] OpenAPI docs show the three new query parameters on `GET /interactions`
- [ ] OpenAPI docs show the three new query parameters on `GET /interactions/export/dialogs`
- [ ] Manual testing confirms filtering works at the DB level (check SQL logs or query plans)

9. Risks / Rollback
- **Performance**: The `feedback` filter uses an OR with a subquery on the `message` table,
  which could be slow on large datasets. Mitigate with the existing index
  `ix_message_interaction_id`. Consider adding an index on `message.feedback` if performance
  is insufficient.
- **tools_used overlap**: The `&&` operator on `ARRAY` columns benefits from a GIN index.
  If `interaction.tools_used` is queried frequently, consider adding
  `Index('ix_interaction_tools_used_gin', interaction.tools_used, postgresql_using='gin')`.
  This is a separate follow-up task — do not add the index in this task unless benchmarks
  show it is needed.
- **Rollback**: All changes are additive (new optional query parameters). Removing them
  is a clean revert with no data migration needed.
