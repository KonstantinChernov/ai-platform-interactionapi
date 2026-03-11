Task 037 - Interactions API: Add migration for new "tools_used" field

Jira Ticket: https://spaceneobank.atlassian.net/browse/AIPL-327

1. Goal
Add a new tools_used field to the interaction table to store an array of strings representing tools used during an interaction, and expose this field in the InteractionShortResponse and InteractionDetailResponse API schemas.

2. Scope
- Add a new tools_used column of type TEXT[] (array of strings) to the interaction table.
- Create an Alembic migration script for the database schema change, including both upgrade() and downgrade() logic.
- Update the SQLAlchemy ORM model for Interaction to include the new tools_used field.
- Update Pydantic response schemas (InteractionShortResponse and InteractionDetailResponse) to include the tools_used field.
- Ensure the API endpoints GET /interactions (list) and GET /interactions/{id} (detail) return the new field.
- Update the OpenAPI specification to reflect the new field.
- Add or update unit/integration tests to cover the database migration and API responses.

3. Requirements
- The tools_used column must be added to the interaction table as a TEXT[] (array of strings) type.
- The column should have a default value of an empty array (ARRAY[]::TEXT[]) and be non-nullable.
- An Alembic migration must be created in alembic/versions/ with both upgrade() and downgrade() logic.
- The SQLAlchemy Interaction model (app/infra/db/models/interaction.py) must be updated to include tools_used as Mapped[list[str]].
- Pydantic schemas (app/schemas/interaction.py) for InteractionShortResponse and InteractionDetailResponse must include tools_used: list[str].
- The tools_used field must be present in the JSON responses for GET /interactions and GET /interactions/{id}.
- All inbound and outbound data must be validated via Pydantic models, consistent with docs/adr/0003-validation-and-error-policy.md.
- The OpenAPI specification must be updated to reflect the new tools_used field in the API contract for interaction responses.
- Add or update unit/integration tests to cover:
    - Successful Alembic migration (upgrade and downgrade).
    - tools_used field is present and correctly typed in API responses.
    - Default value (empty array) is handled correctly for newly created interactions.
- No breaking changes for existing API consumers; the new field is additive.

4. Deliverables
- New Alembic migration file in alembic/versions/.
- Updated SQLAlchemy model for Interaction (app/infra/db/models/interaction.py).
- Updated Pydantic schemas for InteractionShortResponse and InteractionDetailResponse (app/schemas/interaction.py).
- Updated API routes for GET /interactions and GET /interactions/{id} (if explicit field addition is needed, otherwise implicit via schema update).
- New or updated tests covering the database migration and API response content.
- Updated OpenAPI specification.
- Plan saved to .cursor/plans/037-add-tools-used-field-to-interactions.md before implementation.

5. Verification
- ruff format --check . passes
- ruff check . passes
- mypy . passes
- pytest passes, including new/updated tests for the tools_used field.
- alembic upgrade head runs successfully, and alembic downgrade base also runs successfully.
- The new tools_used field appears correctly in the OpenAPI documentation for InteractionShortResponse and InteractionDetailResponse.
- Manual testing confirms:
    - GET /interactions/{id} returns the tools_used field as a list of strings (or an empty list).
    - GET /interactions returns the tools_used field in InteractionShortResponse (if applicable) as a list of strings (or an empty list).
    - Newly created interactions in the database have an empty array [] as the default for tools_used.
    - No breaking changes for existing API consumers.