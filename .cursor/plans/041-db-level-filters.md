# Plan 041 — DB-Level Filters for channel_name, tools_used, feedback

## Scope & Assumptions
- Add `channel_name`, `tools_used`, `feedback` query parameters to both
  `GET /interactions` and `GET /interactions/export/dialogs`.
- All filtering at SQL level — no post-fetch Python filtering.
- Additive change: new optional query params, no breaking changes.
- No new DB migrations needed (no schema changes, existing columns/tables used).

## Files to Change

| File | Change |
|------|--------|
| `app/schemas/interaction.py` | Add 3 fields to `InteractionFilterParamsFull` |
| `app/schemas/export.py` | Add 3 fields to `ExportDialogsFilterParams` |
| `app/api/interactions.py` | Add 3 `Query()` params, pass to service |
| `app/api/export.py` | Add 3 `Query()` params, pass to service |
| `app/services/interaction.py` | Accept & forward new params to repo |
| `app/services/export.py` | Accept & forward new params to repo |
| `app/infra/db/repositories/interaction.py` | Add params to `_apply_common_filters`, `get_list`, `get_total_count`, `get_for_export` |
| `tests/test_interactions.py` | Add repo-level filter tests |
| `tests/test_export.py` | Add export filter forwarding tests |
| `tests/test_filter_alignment.py` | Existing test auto-validates alignment |

## SQL Filter Logic

- **channel_name**: `EXISTS(SELECT 1 FROM channel WHERE channel.id = interaction.channel_id AND channel.name IN (:names))`
- **tools_used**: `interaction.tools_used && ARRAY[:values]` (PostgreSQL overlap, OR semantics)
- **feedback**: `interaction.feedback IN (:values) OR EXISTS(SELECT 1 FROM message WHERE message.interaction_id = interaction.id AND message.feedback IN (:values))`

## Commands to Run
- `ruff format --check .`
- `ruff check .`
- `mypy .`
- `pytest`

## Risks / Rollback
- Additive only — clean revert, no data migration.
- Feedback filter uses OR + subquery; mitigated by existing `ix_message_interaction_id` index.
- tools_used overlap benefits from GIN index (follow-up if perf issue).
