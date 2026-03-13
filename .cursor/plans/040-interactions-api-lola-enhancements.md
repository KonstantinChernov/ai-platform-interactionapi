# Plan 040 – Interactions API: Enhance Interaction Responses and Filter Options

## Scope & Assumptions
- Add `likes_count`, `dislikes_count`, `question` to `InteractionShortResponse` and `InteractionBaseDetailResponse`.
- Replace `ChannelShortResponse` with full `ChannelResponse` in `InteractionBaseDetailResponse.channel`.
- Fix `tools_used` not being passed through in service layer mapping.
- Add `channel_name`, `tools_used` (unnested), and `feedback` (union of interaction + message) to filter options.
- No DB migration needed: all new fields are computed from existing data.
- No breaking changes: all additions are additive.

## Files to Change
1. `app/schemas/interaction.py` – add new fields to schemas, import `ChannelResponse`
2. `app/infra/db/repositories/interaction.py` – add `get_interaction_stats()`, add `_get_channel_model()`, extend `get_filter_options()`
3. `app/services/interaction.py` – populate new fields, fix `tools_used` passthrough
4. `tests/test_interactions.py` – tests for new fields, filter options, edge cases

## Implementation Details

### Repository
- `get_interaction_stats(interaction_ids)` – batch query for likes/dislikes counts (COUNT FILTER WHERE rating='LIKE'/'DISLIKE') and question (DISTINCT ON first USER message) per interaction.
- `get_filter_options` additions:
  - `channel_name`: JOIN channel table, DISTINCT non-null names
  - `tools_used`: SELECT DISTINCT unnest(tools_used)
  - `feedback`: UNION of interaction.feedback and message.feedback

### Service
- `list_interactions` → call `get_interaction_stats` after `get_list`, merge results
- `_to_short_response` → add `likes_count`, `dislikes_count`, `question`, `tools_used`
- `_to_detail_response` → compute likes/dislikes/question from loaded messages, use `ChannelResponse`, add `tools_used`

## Commands
- `poetry run ruff format --check .`
- `poetry run ruff check .`
- `poetry run mypy .`
- `poetry run pytest`

## Risks / Rollback
- All changes additive; rollback = revert branch.
- Performance: batch stats query uses indexed interaction_id; unnest is lightweight.
