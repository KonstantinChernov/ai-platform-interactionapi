# Task 072 — Interaction API: normalize `loans` in bot message metadata

**Repo:** `ai.platform.interactionapi`  
**Jira:** [AIPL-518](https://spaceneobank.atlassian.net/browse/AIPL-518)

**Language:** Task description, commit messages, and MR must be in English.

## Objective

Expose **`loans`** in normalized **bot message** metadata the same way **`rag_tool`** is exposed today: when `messages[].meta_data` (list-shaped ingest attachments) contains an entry with **`type: "loans"`**, the normalizer must emit a top-level **`loans`** key with a parsed/structured value and include **`loans`** in **`tools_used`** (deterministic order).

This completes the end-to-end path after **LogCapture** writes `AttachmentEntry{Type: "loans", Data: payload.result, ...}` on support dialogs (see `ai.monitoring.logcapture` task 069 / `extractAgentToolCallLoans`).

## Problem statement

`app/services/metadata_normalizer.py` defines which attachment `type` values become explicit output keys and participate in **`tools_used`**:

```11:14:app/services/metadata_normalizer.py
_TOOL_TYPES = {"rag_tool", "operator", "censor"}
_METADATA_TYPES = {"links", "suggestions"}
_ALL_OUTPUT_TYPES = _TOOL_TYPES | _METADATA_TYPES
_TOOLS_USED_ORDER = ["rag_tool", "operator", "censor"]
```

`loans` is **not** in `_TOOL_TYPES`, so ingest data like:

```json
{ "type": "loans", "data": "{\"result\":[{\"loanId\":180012073}]}", "timestamp": "..." }
```

is either ignored for structured output or not grouped into **`tools_used`**, unlike **`rag_tool`**.

## Target behavior

- **`loans`:** Same rules as **`rag_tool`** for `data` handling: use `_try_parse_json` so JSON **strings** become structured objects/arrays where valid; otherwise keep the raw string (see existing **`rag_tool`** tests in `tests/test_metadata_normalizer.py`).
- **`tools_used`:** Extend **`_TOOLS_USED_ORDER`** to include **`loans`** in a **fixed position** relative to other tools. Proposed order (aligns with “data tools” before channel actions):  
  **`["rag_tool", "loans", "operator", "censor"]`**  
  If product prefers another order, document the choice in the MR; the important part is **determinism** and **parity** with how `rag_tool` is ordered today.
- **Docstring** at `normalize_llm_message_metadata`: update the list of possible keys to mention **`loans`**.
- **No** change to `tool_call` / `_RAG_TOOL_CALL_RE` unless a separate requirement appears (Loans is not invoked via `Action: rag_tool(...)` in those tests).

## Scope

**In scope**

1. **`metadata_normalizer.py`:** Add `"loans"` to `_TOOL_TYPES` and `_TOOLS_USED_ORDER`; ensure `_ALL_OUTPUT_TYPES` picks it up via `_TOOL_TYPES`.
2. **`tests/test_metadata_normalizer.py`:** Add tests mirroring **`rag_tool`** for **`loans`** (e.g. JSON string → parsed structure, already-structured `data`, malformed JSON → raw string preserved, **`loans`** appears in **`tools_used`** alone and combined with **`rag_tool`**, **`operator`**, **`censor`** as in existing combined cases).
3. **Optional (if covered elsewhere):** If there is an OpenAPI snippet or schema describing per-message metadata keys, extend the description to list **`loans`**. Do **not** invent fields; search the repo first (`rg` / `docs/`).

**Out of scope**

- **LogCapture** ingest (already handled in the other repo).
- **DB/interaction-level** `tools_used` array on the interaction row (that comes from LogCapture aggregation / distinct filters); this task is **per-message API shape** only unless you confirm the same string must appear in filter dropdowns — then coordinate with repo owners.

## Acceptance criteria

1. Normalized metadata for a bot message whose raw `meta_data` list includes `{ "type": "loans", "data": <...> }` contains **`loans`** with the same parsing semantics as **`rag_tool`** (`_try_parse_json`).
2. **`tools_used`** includes **`loans`** when a `loans` attachment is present, in the order defined by updated **`_TOOLS_USED_ORDER`**.
3. Existing **`rag_tool`**, **`operator`**, **`censor`**, **`links`**, **`suggestions`** tests remain green; add new tests without weakening existing assertions.

## Verification (repo rules)

- `ruff format --check .`
- `ruff check .`
- `mypy .` (or project convention)
- `pytest` (at least `tests/test_metadata_normalizer.py`; full suite preferred)

## References

- `app/services/metadata_normalizer.py` — `_TOOL_TYPES`, `_TOOLS_USED_ORDER`, main loop.
- `tests/test_metadata_normalizer.py` — `TestRagToolParsing`, `TestToolsUsed`, combined scenarios.
- `.cursor/tasks/056-lola-messages-metadata-serializer-shape.md` — original normalizer contract.
- **Upstream ingest:** `ai.monitoring.logcapture` — `internal/assembler/adapter_support.go` (`extractAgentToolCallLoans`, `pendingBotAttachments` with `Type: "loans"`).

## Notes for implementer

- Save an implementation plan to `.cursor/plans/<num>-072-<slug>.md` before coding (Core Rules).
- Prefer **TDD:** add failing tests for **`loans`**, then implement.
- Coordinate MR order with LogCapture 069 if QA needs both deployed to see **`loans`** in API responses.
