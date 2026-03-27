# Task 057: Enrich BOT messages with `links`/`suggestions` from interaction events

## Context

Task 056 introduced the metadata normalizer that transforms raw `messages[].meta_data` into a structured format with keys like `thought`, `rag_tool`, `links`, `suggestions`, `censor`, `tools_used`.

However, `links` and `suggestions` are currently **missing** from BOT message `meta_data` in Lola support dialogs. The data exists in the interaction-level `events` JSONB array but does not make it into the per-message `meta_data` during ingestion.

This task adds a **read-time enrichment** in the InteractionAPI: when building the response for LLM interactions, cross-reference `interaction.events` with bot messages to find matching links/suggestions and inject them into the message's metadata before normalization.

## How links/suggestions appear in actual events data

All `"Action published"` events from `dialog-manager` use **camelCase** keys.
All `"ChatObject sent"` events from `transport-layer` use **snake_case** keys.
Both sources carry the same data linked by `reply_id`.

### Source 1 (preferred): `"ChatObject sent"` (transport-layer)

Links and suggestions are `ChatObject sent` events where `object_type == "reply_action"` and `type` is `"links"` or `"suggestions"`. The `payload` field is a JSON-encoded string. They share `reply_id` with the bot's `ai_message`.

```json
{
  "name": "ChatObject sent",
  "module": "transport-layer",
  "payload": {
    "chat_object": {
      "type": "links",
      "uuid": "5f259e90-8daf-4291-b5f9-fdba110ef96b",
      "payload": "{\"data\": [{\"title\": \"Заказать карту\", \"value\": \"tbcuz://space-order-cards\"}], \"version\": \"1\"}",
      "reply_id": "e6bef0a5-5bbc-4a8f-a440-d48708f4a9a0",
      "object_type": "reply_action"
    }
  }
}
```

### Source 2: `"Action published"` (dialog-manager, camelCase)

```json
{
  "name": "Action published",
  "module": "dialog-manager",
  "payload": {
    "action": {
      "replyId": { "value": "e6bef0a5-5bbc-4a8f-a440-d48708f4a9a0" },
      "replyAction": {
        "type": "links",
        "uuid": { "value": "5f259e90-8daf-4291-b5f9-fdba110ef96b" },
        "payload": "{\"data\": [...]}"
      }
    }
  }
}
```

### How they connect to bot messages

A bot message is a `"ChatObject sent"` event with `object_type: "ai_message"`. It shares the same `reply_id` with the links/suggestions events above:

```json
{
  "name": "ChatObject sent",
  "payload": {
    "chat_object": {
      "text": "Чтобы оформить карту TBC...",
      "uuid": "08a05972-34c4-4951-8e5b-2650436b8b31",
      "reply_id": "e6bef0a5-5bbc-4a8f-a440-d48708f4a9a0",
      "object_type": "ai_message"
    }
  }
}
```

The link chain is:
- `chat_object.uuid` on `ai_message` == `message.aiph_message_id` in the DB
- `chat_object.reply_id` on `ai_message` == `chat_object.reply_id` on `reply_action` (links/suggestions)

### Key observations from real data

- Not every bot message has links/suggestions (e.g. second bot message `"Вы можете заказать..."` has no reply_action events for its `reply_id`)
- A single `reply_id` can have both `links` AND `suggestions` (two separate events)
- Some bot messages have neither (just `ai_message` + `reply_end_marker`)
- `payload` inside `reply_action` is always a JSON string that needs parsing

## Goal

At read time (in `InteractionService._build_message_responses` or a helper), for LLM interactions:

1. Scan `interaction.events` to build a mapping: `reply_id → {links: ..., suggestions: ...}` from `ChatObject sent` events (`object_type == "reply_action"`) and `Action published` events (`replyAction`, camelCase)
2. Scan `interaction.events` to build a mapping: `uuid → reply_id` from `ChatObject sent` events (`object_type == "ai_message"`) and `Action published` events (`replyAiMessageToChat`, camelCase)
3. For each BOT message with an `aiph_message_id`, look up its `reply_id` via the uuid mapping, then look up links/suggestions for that `reply_id`
4. Merge found links/suggestions into the message's `meta_data` (as entries with `type: "links"` / `type: "suggestions"`) **before** passing to `normalize_llm_message_metadata`

## Additional enrichment: extract `rag_tool` request from `tool_call` entries

### Context

`tool_call` entries in per-message `meta_data` carry the raw invocation string. For `rag_tool` calls, this contains the user query that was sent to the knowledge base:

```json
{
  "data": "Action: rag_tool(\"что надо для открытия карты\")",
  "type": "tool_call",
  "timestamp": "2026-03-26T14:46:04.228864+00:00"
}
```

Currently the normalizer only uses `tool_call` entries for their **index** (to select the correct thought). The actual content is discarded. We need to parse the argument from `rag_tool(...)` and expose it as a top-level `request` field in the normalized metadata output.

### Parsing rule

Pattern in `tool_call` data: `Action: rag_tool("<query_text>")`

Extract `<query_text>` (the content between the parenthesized quotes). Use a regex like:
```python
_RAG_TOOL_CALL_RE = re.compile(r'Action:\s*rag_tool\("(.+?)"\)', re.DOTALL)
```

### Output structure change

The extracted query is added as a **root-level `request` key** in the normalized metadata dict. The `rag_tool` field stays unchanged (parsed response data only).

**Before:**
```json
{
  "thought": "User wants to know about cards.",
  "rag_tool": [{"question": "Q", "answer": "A"}],
  "tools_used": ["rag_tool"]
}
```

**After:**
```json
{
  "thought": "User wants to know about cards.",
  "request": "что надо для открытия карты",
  "rag_tool": [{"question": "Q", "answer": "A"}],
  "tools_used": ["rag_tool"]
}
```

If there is no `rag_tool(...)` call in any `tool_call` entry, no `request` key is added.

### Where to implement

This is a **metadata normalizer** change — affects `app/services/metadata_normalizer.py` and `tests/test_metadata_normalizer.py`.

In the normalizer loop, when processing `tool_call` entries, additionally check if the `data` matches the `rag_tool(...)` pattern and capture the request string. After the loop, if a request was captured, set `result["request"] = captured_request`.

## Scope

- Read-time enrichment only — no DB migration.
- Only for LLM (`dialog_type == "LLM"`) interactions.
- Only enrich BOT messages that have an `aiph_message_id`.
- Use both `"ChatObject sent"` (snake_case) and `"Action published"` (camelCase) events as sources. `ChatObject sent` data takes priority; `Action published` fills gaps when the transport-layer event is absent.
- If links/suggestions are already present in the message's `meta_data`, do NOT overwrite (avoid duplication if ingestion is fixed later).
- Extract `rag_tool` request from `tool_call` entries in the metadata normalizer.

## Affected files (expected)

| File | Action |
|------|--------|
| `app/services/interaction.py` | Add event-scanning helper; call it in `_build_message_responses` for LLM |
| `app/services/metadata_normalizer.py` | Parse `rag_tool(...)` from `tool_call` entries; add root-level `request` field to normalized output |
| `tests/test_interactions.py` | Add unit/integration tests for enrichment logic |
| `tests/test_metadata_normalizer.py` | Add tests for `rag_tool` request extraction from `tool_call` data |

## Algorithm sketch

```python
def _extract_reply_actions_from_events(
    events: list[dict] | None,
) -> dict[str, dict[str, Any]]:
    """Build aiph_message_id -> {links: parsed, suggestions: parsed} from events.

    Scans two event sources:
    1. "ChatObject sent" (transport-layer, snake_case keys):
       - object_type "ai_message": uuid -> reply_id mapping
       - object_type "reply_action" with type "links"/"suggestions": reply_id -> parsed payload
    2. "Action published" (dialog-manager, camelCase keys):
       - replyAction with type "links"/"suggestions": replyId -> parsed payload
       - replyAiMessageToChat: uuid -> replyId mapping

    ChatObject sent data takes priority; Action published fills gaps.
    """
    if not events:
        return {}

    reply_actions: dict[str, dict[str, Any]] = {}   # reply_id -> {links: ..., suggestions: ...}
    uuid_to_reply_id: dict[str, str] = {}            # ai_message uuid -> reply_id

    for evt in events:
        if not isinstance(evt, dict):
            continue
        name = evt.get("name", "")
        payload = evt.get("payload")
        if not isinstance(payload, dict):
            continue

        if name == "ChatObject sent":
            chat_obj = payload.get("chat_object")
            if not isinstance(chat_obj, dict):
                continue

            obj_type = chat_obj.get("object_type", "")
            reply_id = chat_obj.get("reply_id", "")

            if obj_type == "ai_message" and reply_id:
                uuid = chat_obj.get("uuid", "")
                if uuid:
                    uuid_to_reply_id[uuid] = reply_id

            elif obj_type == "reply_action" and reply_id:
                action_type = chat_obj.get("type", "")
                if action_type in ("links", "suggestions"):
                    raw_payload = chat_obj.get("payload", "")
                    parsed = _try_parse_json(raw_payload)
                    reply_actions.setdefault(reply_id, {})[action_type] = parsed

        elif name == "Action published":
            action = payload.get("action")
            if not isinstance(action, dict):
                continue

            reply_id_obj = action.get("replyId")
            reply_id = ""
            if isinstance(reply_id_obj, dict):
                reply_id = reply_id_obj.get("value", "")
            elif isinstance(reply_id_obj, str):
                reply_id = reply_id_obj

            if not reply_id:
                continue

            # replyAction → links/suggestions
            reply_action = action.get("replyAction")
            if isinstance(reply_action, dict):
                action_type = reply_action.get("type", "")
                if action_type in ("links", "suggestions"):
                    raw_payload = reply_action.get("payload", "")
                    parsed = _try_parse_json(raw_payload)
                    reply_actions.setdefault(reply_id, {}).setdefault(action_type, parsed)

            # replyAiMessageToChat → uuid-to-reply_id mapping
            ai_msg = action.get("replyAiMessageToChat")
            if isinstance(ai_msg, dict):
                uuid_obj = ai_msg.get("uuid")
                uuid = ""
                if isinstance(uuid_obj, dict):
                    uuid = uuid_obj.get("value", "")
                elif isinstance(uuid_obj, str):
                    uuid = uuid_obj
                if uuid:
                    uuid_to_reply_id.setdefault(uuid, reply_id)

    # Join: aiph_message_id (uuid) -> reply_id -> {links, suggestions}
    result: dict[str, dict[str, Any]] = {}
    for uuid, rid in uuid_to_reply_id.items():
        if rid in reply_actions:
            result[uuid] = reply_actions[rid]

    return result
```

Then in `_build_message_responses`, before normalization:

```python
enrichment = _extract_reply_actions_from_events(interaction.events)

for m in messages:
    raw_meta = m.meta_data
    if is_llm and m.role == SpeakerRole.BOT and m.aiph_message_id:
        extra = enrichment.get(m.aiph_message_id, {})
        if extra:
            if isinstance(raw_meta, list):
                existing_types = {e.get("type") for e in raw_meta if isinstance(e, dict)}
                for action_type, data in extra.items():
                    if action_type not in existing_types:
                        raw_meta.append({"type": action_type, "data": data})
            elif raw_meta is None:
                raw_meta = [{"type": k, "data": v} for k, v in extra.items()]
    normalized = normalize_llm_message_metadata(raw_meta)
```

## Acceptance criteria

1. BOT messages in LLM interaction responses include `links` and `suggestions` in `meta_data` when corresponding `reply_action` events exist in the interaction's events array.
2. Parsed payload is structured (not a raw JSON string).
3. No duplication: if links/suggestions are already in the message's stored `meta_data`, they are not added again.
4. USER and OPERATOR messages are not affected.
5. Non-LLM interactions are not affected.
6. Works correctly when `events` is `null`, empty, or has no `reply_action` entries.
7. Bot messages without a matching `reply_action` remain unchanged.
8. When a `tool_call` entry contains `Action: rag_tool("...")`, the extracted query appears as a root-level `request` key in the normalized metadata dict.
9. When no `rag_tool(...)` call is found in `tool_call` entries, no `request` key is added.

## Test requirements

- Unit test: BOT message with `aiph_message_id` matching a `reply_action` event → `links`/`suggestions` appear in normalized `meta_data`.
- Unit test: BOT message without `aiph_message_id` → no enrichment.
- Unit test: BOT message where links/suggestions already exist in stored `meta_data` → no duplication.
- Unit test: `events` is `None` or empty → no crash, messages unchanged.
- Unit test: Multiple bot messages with different `reply_id`s → each gets its own links/suggestions.
- Unit test: Only `links` present (no `suggestions`) → only `links` injected.
- Edge case: `reply_action` event with malformed JSON `payload` → graceful fallback (keep raw string).
- Unit test: `Action published` (camelCase) events as the only source → `links`/`suggestions` are still extracted correctly.
- Unit test: Both `ChatObject sent` and `Action published` present for the same `reply_id` → `ChatObject sent` data takes priority (no overwrite).
- Unit test: `tool_call` with `Action: rag_tool("query text")` → normalized output has `request: "query text"` at root level, `rag_tool` value unchanged.
- Unit test: `tool_call` without `rag_tool(...)` pattern (e.g. `"Action: operator()"`) → no `request` key.
- Unit test: No `tool_call` entries at all → no `request` key.
- Unit test: `tool_call` with `rag_tool(...)` but no `rag_tool` response entry → `request` is still extracted.
- Edge case: Malformed `rag_tool(` invocation (missing closing quote/paren) → no `request` extracted, no crash.

## Risks

- Performance: scanning `events` array (can be 50-100+ entries) on every detail request. Mitigated by single-pass O(n) scan and dict lookups.
- `events` field may not be eagerly loaded for all query paths — verify that `get_by_id_with_details` includes events.
- Future ingestion fix may cause duplication if both ingestion-time and read-time enrichment produce the same data — mitigated by the "already present" check.

## Rollback

- Remove the enrichment call in `_build_message_responses`.
- No DB changes to undo.

## Related

- Task 056: metadata normalizer (already implemented, handles `links`/`suggestions` types in normalizer).
