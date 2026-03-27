# Plan 057: Enrich BOT messages with links/suggestions from interaction events

## Scope & Assumptions

- Read-time enrichment only (no DB migration)
- Only LLM interactions, only BOT messages with `aiph_message_id`
- Two event sources: "ChatObject sent" (snake_case, priority) and "Action published" (camelCase, fallback)
- Additionally: extract `rag_tool("...")` request from `tool_call` entries in metadata normalizer

## Files to Change

| File | Action |
|------|--------|
| `app/services/metadata_normalizer.py` | Add `_RAG_TOOL_CALL_RE` regex; extract `request` from `tool_call` entries |
| `app/services/interaction.py` | Add `_extract_reply_actions_from_events()`; update `_build_message_responses()` to accept events and enrich BOT messages |
| `tests/test_metadata_normalizer.py` | Add `TestRagToolRequestExtraction` class |
| `tests/test_interactions.py` | Add `TestExtractReplyActionsFromEvents` and `TestBuildMessageResponsesEnrichment` classes |

## Commands to Run

- `ruff format --check .`
- `ruff check .`
- `mypy app tests`
- `pytest`

## Algorithm

### Part 1: Event enrichment (`interaction.py`)

1. `_extract_reply_actions_from_events(events)` scans events in single pass O(n):
   - From "ChatObject sent": build uuid->reply_id map (ai_message) and reply_id->{links,suggestions} (reply_action)
   - From "Action published": fill gaps from camelCase events (setdefault, no overwrite)
   - Join: aiph_message_id (uuid) -> reply_id -> {links, suggestions}
2. `_build_message_responses(messages, is_llm, events)`:
   - Call enrichment function once
   - For each BOT message with aiph_message_id: inject missing links/suggestions into raw meta_data before normalization
   - Skip if already present (avoid duplication)
3. `_to_detail_response()`: pass `i.events` to `_build_message_responses()`

### Part 2: Rag tool request extraction (`metadata_normalizer.py`)

1. Compile regex `_RAG_TOOL_CALL_RE = re.compile(r'Action:\s*rag_tool\("(.+?)"\)', re.DOTALL)`
2. In normalizer loop, when processing `tool_call` entries, try regex match on data
3. If matched, capture request string
4. After loop, if request captured, set `result["request"] = captured_request`

## Risks

- Performance: scanning events array (50-100+ entries) on every detail request. Mitigated by single-pass O(n).
- Future ingestion fix may cause duplication — mitigated by "already present" check.

## Rollback

- Remove enrichment call in `_build_message_responses`. No DB changes.
