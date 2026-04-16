# Plan 072 — Lola `loans` metadata normalizer parity (AIPL-518)

## Scope

- Treat attachment type `loans` like `rag_tool`: emit top-level `loans` via `_try_parse_json`, and include `loans` in `tools_used` with deterministic ordering.
- No changes to `tool_call` / `_RAG_TOOL_CALL_RE`.
- OpenAPI: `MessageResponse.meta_data` remains a generic JSON field; no separate spec file lists keys — skip schema text unless an existing keyed list is found (task optional).

## Files

- `app/services/metadata_normalizer.py` — add `"loans"` to `_TOOL_TYPES`; set `_TOOLS_USED_ORDER` to `["rag_tool", "loans", "operator", "censor"]`; update `normalize_llm_message_metadata` docstring.
- `tests/test_metadata_normalizer.py` — add `TestLoansParsing` (mirror `TestRagToolParsing`); extend `TestToolsUsed` / combined cases for order with `loans`.

## Verification

- `ruff format --check .`
- `ruff check .`
- `mypy .` (or repo convention)
- `pytest` (full suite; minimum `tests/test_metadata_normalizer.py`)

### Results (2026-04-16)

- `ruff format --check .` — pass (66 files)
- `ruff check .` — pass
- `mypy .` — pass (65 source files)
- `pytest` — 826 passed

## Risks / rollback

- Low risk: localized normalizer + tests. Rollback: revert commit.

## Branch

- `feat/072-lola-loans-metadata-normalizer-parity`
