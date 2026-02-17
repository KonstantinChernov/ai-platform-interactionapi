# Plan 021 — Interactions API: Search by message content

**Task:** `.cursor/tasks/021-search-by-message-content.md`
**Jira:** AIPL-159
**Branch:** `feat/021-search-by-message-content`

## Scope & Assumptions

- Add `message_content_search` optional string query param to `GET /interactions`.
- When provided, filter interactions that have **any** message whose `content` matches the search string (case-insensitive, partial — `ILIKE`).
- Use an `EXISTS` subquery to avoid duplicating interactions with multiple matching messages.
- Add a GIN trigram index (`pg_trgm`) on `message.content` for performant `ILIKE` queries.
- No changes to response schema — only the filter input is affected.

## Files to Change

| File | Change |
|------|--------|
| `alembic/versions/006_add_gin_index_message_content.py` | New migration: enable `pg_trgm`, create GIN index on `message.content` |
| `app/schemas/interaction.py` | Add `message_content_search` field to `InteractionFilterParamsFull` |
| `app/infra/db/repositories/interaction.py` | Add `message_content_search` param to `get_list` + `get_total_count`; use `EXISTS` subquery with `ILIKE` |
| `app/services/interaction.py` | Forward `message_content_search` to repository methods |
| `app/api/interactions.py` | Add `message_content_search` query parameter to `list_interactions` |
| `tests/test_interactions.py` | Add tests: positive match, no match, empty string, special chars, case-insensitivity, default None, wrong type |

## Commands to Run

```bash
ruff format --check .
ruff check .
mypy .
pytest
```

## Risks / Rollback

- `pg_trgm` extension must be available in PostgreSQL. The migration creates it with `CREATE EXTENSION IF NOT EXISTS`.
- Downgrade drops the index and extension.
- The feature is additive (new optional param) — no breaking change.
