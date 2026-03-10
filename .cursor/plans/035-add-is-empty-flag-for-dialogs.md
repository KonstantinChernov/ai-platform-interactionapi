# Plan 035 — Add `is_empty` flag to GET /interactions

**Jira:** AIPL-316

## Scope & Assumptions

Wire the existing `is_empty` repository filtering logic through the API layer so callers can control whether empty dialogs are included in results.

- Repository layer already implements `is_empty` filtering in `_apply_common_filters()` (lines 89-94), `get_list()`, `get_total_count()`, and `get_for_export()`.
- Service layer already accepts and forwards `is_empty` in `list_interactions()` (line 101).
- **Missing:** API endpoint query parameter and schema definition.

## Files to Change

| File | Change |
|------|--------|
| `app/api/interactions.py` | Add `is_empty: bool` query param; pass to service |
| `app/schemas/interaction.py` | Add `is_empty` to `InteractionFilterParamsFull` |
| `tests/test_interactions.py` | Add tests for `is_empty` filtering |

## Verification

```bash
ruff format --check .
ruff check .
mypy app tests
pytest
```

## Risks / Rollback

- Purely additive — default `is_empty=False` preserves existing behavior.
- No DB migration needed; `is_empty` column and index already exist.
- Rollback: revert the commit.
