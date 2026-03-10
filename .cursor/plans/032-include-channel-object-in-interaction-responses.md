# Plan 032 — Include channel object in interaction responses (AIPL-311)

## Scope & Assumptions

- **Detail endpoint** (`GET /interactions/{id}`) already returns `channel: ChannelShortResponse | None` (id + name) via `joinedload(model.channel)`. No changes needed.
- **List endpoint** (`GET /interactions`) currently returns only `channel_id: UUID | None` — the gap.
- Add `channel_name: str | None` to `InteractionShortResponse` so list consumers get channel name without a separate lookup.
- No DB migration required — we only eagerly load an existing FK relationship.
- No breaking changes — the new field is additive and defaults to `None`.

## Files to Change

| File | Change |
|------|--------|
| `app/schemas/interaction.py` | Add `channel_name: str \| None = None` to `InteractionShortResponse` |
| `app/infra/db/repositories/interaction.py` | Add `joinedload(model.channel)` to `get_list()` query options |
| `app/services/interaction.py` | Populate `channel_name` from `interaction.channel.name` in `_to_short_response()` |
| `tests/test_interactions.py` | Add tests for `channel_name` in short response (present/null/missing channel) |

## Verification

- `ruff format --check .`
- `ruff check .`
- `mypy .`
- `pytest`

## Risks / Rollback

- Minimal risk — additive field, existing relationship, no schema migration.
- Rollback: revert the commit.
