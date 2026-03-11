# Plan 036 — Add milliseconds to message_time (AIPL-325)

## Scope & Assumptions
- **Goal**: Ensure `message_time` in the interaction detail API response always includes
  millisecond precision (e.g., `2024-01-01T10:00:00.000+00:00` instead of `2024-01-01T10:00:00+00:00`).
- Python's `datetime.isoformat()` omits fractional seconds when microseconds are 0.
  Pydantic v2 uses the same behavior by default.
- The fix: add a `field_serializer` on `MessageResponse.message_time` that formats with
  millisecond precision (`%Y-%m-%dT%H:%M:%S.%f` truncated to 3 decimal places, plus timezone).
- No DB migration needed — PostgreSQL `DateTime(timezone=True)` already stores microsecond precision.
- Only `MessageResponse.message_time` is affected (per task scope).

## Files to Change
| File | Change |
|------|--------|
| `app/schemas/interaction.py` | Add `field_serializer("message_time")` to `MessageResponse` |
| `tests/test_interactions.py` | Add tests verifying millisecond format in serialized output |

## Commands to Run
```
ruff format --check .
ruff check .
mypy app tests
pytest
```

## Risks / Rollback
- **API contract change**: responses that previously omitted fractional seconds will now
  always include `.000`. This is additive/non-breaking for ISO 8601 parsers.
- Rollback: revert the `field_serializer` addition.
