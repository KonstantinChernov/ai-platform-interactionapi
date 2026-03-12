# Plan 037 — Add `tools_used` field to interactions (AIPL-327)

## Scope & Assumptions
- Add `tools_used` column (`TEXT[]`, non-nullable, default empty array) to `interaction` table.
- Expose field in both `InteractionShortResponse` and `InteractionDetailResponse`.
- No filtering by `tools_used` required (not mentioned in task).
- OpenAPI updates are automatic via FastAPI/Pydantic.

## Files to Change

| File | Change |
|------|--------|
| `alembic/versions/013_add_interaction_tools_used.py` | New migration: add `tools_used` TEXT[] column |
| `app/infra/db/models/interaction.py` | Add `tools_used: Mapped[list[str]]` field |
| `app/schemas/interaction.py` | Add `tools_used: list[str]` to `InteractionShortResponse` and `InteractionBaseDetailResponse` |
| `tests/test_interactions.py` | Update fixtures with `tools_used`, add tests for field presence and typing |

## Commands to Run
- `ruff format --check .`
- `ruff check .`
- `mypy app tests`
- `pytest`

## Risks / Rollback
- Additive change only — no breaking changes.
- Downgrade: `DROP COLUMN tools_used` from interaction table.
