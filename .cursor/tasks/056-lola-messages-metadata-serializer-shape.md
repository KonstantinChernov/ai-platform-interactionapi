# Task 055: Lola `messages.meta_data` serializer normalization

**Jira**: [AIPL-385](https://spaceneobank.atlassian.net/browse/AIPL-385?atlOrigin=eyJpIjoiNWE3NTE2MmJmZjVhNDU3N2FhNzA1OTk4ZjQwNTFjYzQiLCJwIjoiaiJ9)

## Context

Current `messages[].meta_data` in interactions response contains raw event-like entries where `type` and `data` are returned as-is.  
For Lola, consumers need a normalized and compact structure in serializer output.

Reference interaction example:
- `GET /interactions/{id}` for `ae6fceb3-fd29-41e0-88fa-b7ab80ba4855`

## Goal

At serializer level, transform `messages[].meta_data` for Lola into a normalized object with stable keys:

- `thought`
- `rag_tool`
- `links`
- `suggestions`
- `censor`

And expose tool usage list:

- `tools_used`: `["rag_tool", "operator", "censor"]` (only tools actually used in the message, deduplicated, deterministic order).

## Required transformation rules

### 1) `thought`

- Do not return all thoughts.
- If raw metadata has no `tool_call` entries: take the earliest thought.
- If raw metadata has one or more `tool_call` entries: take the thought that is the closest one before each `tool_call`; if multiple candidates exist for output, use deterministic rule:
  - primary: nearest thought before first relevant `tool_call` in raw metadata;
  - fallback: earliest thought.
- Note: `tool_call` entries are used only as a signal for thought selection; they are **not** included in the normalized output.
- **Strip the `"Thought: "` prefix** from the `data` value if present (raw entries are stored as `"Thought: <actual text>"`; the normalized output should contain only the actual text without the prefix).

### 2) `rag_tool`

- Parse/return RAG documents as structured value under `rag_tool`.
- Keep raw JSON string out of final public shape if parsing succeeds.

### 3) `links` and `suggestions`

- Expose as dedicated keys (`links`, `suggestions`) instead of generic list items.
- Parse payload JSON where applicable; return structured data.

### 4) `censor`

- Expose under dedicated key `censor`.
- Return parsed `data` structure (labels/probabilities/is_valid), not opaque string.

### 5) Remove raw `data` envelope leakage

- Normalize away transport/event envelope patterns where `data` is a generic string field.
- Final response should expose meaningful typed keys listed above.

## Scope boundaries

- Serializer/output mapping only.
- No DB migration expected.
- Do not change existing message ordering or core message fields (`id`, `role`, `content`, `message_time`).

## Affected areas (expected)

- Message response schema/DTO (`meta_data` contract).
- Mapper/serializer that builds `messages` payload for interactions.
- Tests covering interactions response serialization for Lola.

## Acceptance criteria

1. For Lola interaction responses, `messages[].meta_data` is returned in normalized key-based structure.
2. Raw repeated `thought`/`action` traces are not exposed as unbounded list entries.
3. `thought` selection follows deterministic rule defined above.
4. `rag_tool`, `links`, `suggestions`, `censor` are exposed as explicit keys when present.
5. `rag_tool`, `links`, `suggestions`, `censor` contain parsed structured payload (not only raw JSON strings).
6. `tools_used` contains only actually used tools and matches expected values for sample dialogs (`rag_tool`, `operator`, `censor` where applicable).
7. Backward compatibility decision is explicit:
   - either full switch for Lola only, or
   - feature-flagged rollout; decision documented in implementation PR.

## Examples of new `messages[].meta_data`

### Example A: BOT message with `rag_tool`, `links`, `suggestions`

```json
{
  "thought": "User wants to buy a car but has no money; explain credit options.",
  "rag_tool": [
    {
      "question": "На какие сроки выдаются кредиты",
      "answer": "Срок кредита в TBC Bank — от 3 месяцев до 3 лет."
    },
    {
      "question": "Какие проценты по кредиту",
      "answer": "Процентная ставка по кредиту — от 28 до 49% годовых."
    }
  ],
  "links": {
    "data": [
      {
        "title": "Оставить заявку на кредит",
        "value": "tbcuz://space-loan"
      }
    ],
    "version": "1"
  },
  "suggestions": {
    "data": [
      {
        "value": "Как банк определяет процентную ставку по кредиту?"
      }
    ],
    "version": "1"
  },
  "tools_used": ["rag_tool"]
}
```

### Example B: USER message with `censor`

```json
{
  "censor": {
    "is_valid": true,
    "reasons": [
      {
        "label": "Harassment & Psychological Abuse",
        "is_valid": true,
        "probability": 0.003598226001486182
      },
      {
        "label": "prompt_injection",
        "is_valid": true,
        "probability": 0.003027981845661998
      }
    ]
  },
  "tools_used": ["censor"]
}
```

### Example C: BOT message with operator handoff

```json
{
  "thought": "User confirmed they want to be connected to a human operator.",
  "operator": {
    "data": [
      {
        "name": "Ismoilbek"
      }
    ],
    "version": 1
  },
  "tools_used": ["operator"]
}
```

## Test requirements (for implementation)

- Unit tests for metadata normalization function:
  - thought without tool_call;
  - multiple thoughts + tool_call;
  - malformed JSON in metadata payload (graceful fallback);
  - links/suggestions parsing;
  - censor parsing;
  - operator tool event mapping.
- Integration/API test for `GET /interactions/{id}` with fixture similar to reference dialog.

## Risks

- Ambiguity in selecting a single `thought` when multiple tool calls exist.
- Inconsistent historical payload formats (`meta_data` can be list/object/null).
- Consumer expectations for old raw format.

## Rollback

- Revert serializer mapping changes.
- Keep previous raw `meta_data` output format until contract is re-agreed.
