# Plan 056: Lola messages metadata serializer normalization

**Task:** `.cursor/tasks/056-lola-messages-metadata-serializer-shape.md`
**Jira:** [AIPL-385](https://spaceneobank.atlassian.net/browse/AIPL-385)

## Scope & assumptions

- Serializer/output mapping only — no DB migration.
- Applied to all LLM dialog_type projects (Lola = LLM).
- Full switch for LLM: all LLM interaction detail responses get normalized `messages[].meta_data`.
- RASA interactions remain unchanged.
- Raw `meta_data` for LLM messages is a `list[dict]` where each entry has `type` (str) and `data` (str | structured) keys.
- No core message fields (id, role, content, message_time) are modified.

## Backward compatibility decision

Full switch for LLM only. RASA message metadata stays raw (list/dict passthrough with snake_case conversion as before). Documented in MR description.

## Files to change

| File | Action |
|------|--------|
| `app/services/metadata_normalizer.py` | **New** — pure-function normalizer for LLM message metadata |
| `app/services/interaction.py` | Modify `_to_detail_response` to apply normalizer for LLM interactions |
| `tests/test_metadata_normalizer.py` | **New** — unit tests for normalizer (thought selection, rag_tool, links, suggestions, censor, operator, tools_used, edge cases) |
| `tests/test_interactions.py` | Add integration-level tests for LLM detail response with normalized metadata |

## Transformation rules (summary)

1. **thought**: earliest thought if no tool_calls; nearest thought before first tool_call otherwise; strip `"Thought: "` prefix.
2. **rag_tool**: parse JSON string into structured list of documents.
3. **links / suggestions**: parse JSON payload; expose as dedicated keys (not tools).
4. **censor**: parse into structured object with `is_valid`, `reasons`.
5. **operator**: parse into structured object; included as tool.
6. **tools_used**: deduplicated list from `[rag_tool, operator, censor]` in deterministic order; only actually-present tools.
7. **tool_call / thought (internal)**: not exposed in output.

## Commands to run

- `ruff format --check .`
- `ruff check .`
- `mypy app tests`
- `pytest --cov`

## Risks

- Ambiguity in raw `meta_data` formats across historical data (list vs dict vs null).
- Consumer expectations for old raw format — mitigated by LLM-only switch.

## Rollback

- Revert normalizer integration in `interaction.py` (one-line change to restore `model_validate(m)`).
- No DB changes to undo.
