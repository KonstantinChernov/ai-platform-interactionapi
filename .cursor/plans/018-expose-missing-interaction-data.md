# Plan 018: Expose Missing Interaction Data in API

## Scope & Assumptions

- **Scope**: GET `/interactions` (listing) and GET `/interactions/{id}` (detail). Expose existing DB fields `dialog_length`, `rating`, `feedback`, `is_empty`, `is_problem`, `is_error` in API responses.
- **Assumptions**:
  - No DB schema or Alembic migrations: fields already exist on `interaction` table (docs/architecture/data-model.md; app/infra/db/models/interaction.py).
  - Detail response (InteractionBaseDetailResponse) already includes all six fields; listing response (InteractionShortResponse) has `dialog_length` but is missing `rating`, `feedback`, `is_empty`, `is_problem`, `is_error`.
  - Service list path uses `InteractionShortResponse.model_validate(i)`; repo returns full `Interaction` model, so adding fields to the schema is sufficient for listing.
  - OpenAPI is generated from FastAPI response_model; updating Pydantic schemas updates the contract.

## Files to Change

- `app/schemas/interaction.py` – add `rating`, `feedback`, `is_empty`, `is_problem`, `is_error` to `InteractionShortResponse`.
- `app/services/interaction.py` – no change (detail already maps all fields; list uses model_validate).
- `app/api/interactions.py` – no change (response models drive serialization).
- `tests/test_interactions.py` – update `mock_interaction_short_response` and any inline `InteractionShortResponse` constructions to include new fields; add test(s) that list and detail responses include `rating`, `feedback`, `is_empty`, `is_problem`, `is_error`.

## Implementation Steps

1. **TDD – tests first**:
   - Extend test that list response items include the new fields (e.g. extend `test_list_interactions_response_includes_dialog_length` or add `test_list_interactions_response_includes_rating_feedback_flags`).
   - Add or extend test that detail response includes `rating`, `feedback`, `is_empty`, `is_problem`, `is_error` (detail schema already has them; test ensures they appear in JSON).
   - Update fixtures: `mock_interaction_short_response` and any `InteractionShortResponse(...)` in tests to pass the new fields (or rely on schema defaults).

2. **Schema**:
   - In `InteractionShortResponse`: add `rating: str | None = Field(default=None, ...)`, `feedback: str | None = Field(default=None, ...)`, `is_empty: bool = Field(default=False, ...)`, `is_problem: bool = Field(default=False, ...)`, `is_error: bool = Field(default=False, ...)`.

3. **OpenAPI**: No separate file edit; FastAPI will regenerate from response models.

## Commands to Run

- `ruff check .`
- `mypy .`
- `pytest` (including new/updated interaction tests)
- No migrations; no `alembic` steps.

## Risks / Rollback

- Low risk: additive schema and response only.
- Rollback: revert commits; no DB or migration impact.
