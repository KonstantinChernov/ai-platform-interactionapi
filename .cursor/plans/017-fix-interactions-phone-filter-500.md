# Plan 017: Fix 500 Server Error When Filtering by Phone Number

## Scope & Assumptions

- **Scope**: `/interactions` list endpoint; phone_number filter handling; service and repository layers.
- **Assumptions**:
  - 500 occurs when filtering with `phone_number=1111` (e.g. `GET /interactions?phone_number=1111`).
  - Root cause may be: (a) unhandled DB/asyncpg exception, (b) type coercion (e.g. "1111" treated as int), or (c) route confusion (user calling `/interactions/1111` instead of query param).
  - Per ADR-0003, invalid client params → HTTP 400; unexpected server errors → HTTP 500.
  - "1111" is a valid phone_number string value (no format restriction).

## Files to Change

- `app/api/interactions.py` – ensure list route ordering; add error handling if needed.
- `app/services/interaction.py` – optional: catch repo exceptions and map to 400/500.
- `app/infra/db/repositories/interaction.py` – ensure phone_number is passed as `str`; explicit binding if needed.
- `tests/test_interactions.py` – add tests for `phone_number=1111` (list with filter; ensure 200 or 400, never 500).

## Root Cause Hypothesis

1. **asyncpg/type mismatch**: If `phone_number` were ever coerced to `int` (e.g. 1111), asyncpg could raise `DataError` when comparing with `varchar`, causing 500.
2. **Unhandled DB exception**: Any uncaught SQLAlchemy/asyncpg exception propagates as 500.
3. **Route confusion**: `GET /interactions/1111` would be interpreted as `interaction_id=1111`; invalid UUID raises validation → 400 (already correct).

## Implementation Steps

1. **TDD – add tests first**:
   - `test_list_interactions_phone_number_1111_returns_200`: list with `phone_number=1111`, mocked service → 200.
   - `test_list_interactions_phone_number_1111_forwarded_to_service`: verify `phone_number="1111"` is forwarded as string.
   - Optionally: integration-style test with mocked DB session that executes query with `phone_number="1111"`.

2. **Fix (if tests reveal issues)**:
   - Ensure `phone_number` is never coerced to int: keep `str | None` throughout; in repo, use `str(phone_number)` before binding if defensive.
   - Add explicit handling for `asyncpg.exceptions.DataError` / `SQLAlchemy` DB errors in service or API: map DataError → 400, other DB errors → 500 (or log and re-raise for 500).
   - Verify route order: list (`""`) before detail (`/{interaction_id}`) – already correct.

3. **OpenAPI**: No schema changes expected; phone_number remains `str | None` with max_length=50.

## Commands to Run

- `ruff check .`
- `mypy .`
- `pytest`
- No migrations.

## Risks / Rollback

- Low risk: defensive typing and error handling.
- Rollback: revert commits; no DB changes.
