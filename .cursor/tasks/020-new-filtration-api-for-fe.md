Task 020 - Interactions API: New Filtration API for FE

Jira Ticket: https://spaceneobank.atlassian.net/browse/AIPL-99

Goal
Implement new filtration capabilities for the /interactions API endpoint by adding new database fields and corresponding API filters, as requested by the frontend.

Scope
- Modify the interaction table to add language and is_transfered_to_operator fields.
- Modify the llm_meta table to add an is_rag field.
- Create a new Alembic migration to apply these database schema changes.
- Update SQLAlchemy models for Interaction and LlmMeta to include the new fields.
- Update Pydantic schemas for interaction request (filters) and response to include the new fields.
- Extend the GET /interactions API endpoint to support filtering by language, dialog_length, is_rag, and is_transfered_to_operator.

Requirements
- The interaction.language field must be an ENUM type with values 'RU' and 'UZ'. It should be nullable.
- The interaction.is_transfered_to_operator field must be a BOOLEAN type with a default value of false.
- The llm_meta.is_rag field must be a BOOLEAN type with a default value of false.
- The Alembic migration must include both upgrade and downgrade logic, adhering to docs/agent/playbook.md and 20-db.mdc.
- All SQLAlchemy model changes must adhere to SQLAlchemy 2.x style, as per docs/agent/constraints.md and 20-db.mdc.
- Pydantic schemas must be updated to reflect the new fields for both request (filters) and response, following docs/adr/0003-validation-and-error-policy.md and 30-api.mdc.
- The GET /interactions API endpoint must be extended to accept language, dialog_length, is_rag, and is_transfered_to_operator as filter parameters.
    - The dialog_length field already exists in the interaction table (added in Task 014 and exposed in Task 018); this task focuses on adding filtering capability for it.
    - The is_rag filter should only be applied to interactions where the dialog_type (from the associated project table) is LLM.
- The OpenAPI specification must be updated to reflect the changes in the API contract for the GET /interactions endpoint, as per docs/api-guidelines.md and 30-api.mdc.
- Add or update unit/integration tests to cover the new fields and filtering logic, including positive, negative, and corner cases, and data type validation, as per 40-tests.mdc.

Deliverables
- New Alembic migration file in alembic/versions/.
- Updated SQLAlchemy models for Interaction (e.g., app/infra/db/models/interaction.py) and LlmMeta (e.g., app/infra/db/models/llm_meta.py).
- Updated Pydantic schemas for interaction request (filters) and response (e.g., app/api/schemas/interaction.py).
- Modified service layer logic to handle new filters (e.g., app/services/interaction.py).
- Modified data layer (repository) to query by new filters (e.g., app/infra/db/repositories/interaction.py).
- Updated API route(s) for GET /interactions (e.g., app/api/routes/interaction.py).
- New or updated tests covering the new fields and filtering logic.
- Plan saved to .cursor/plans/020-interactions-filtration-api.md before implementation.

Verification
- ruff check . passes
- mypy . passes
- pytest passes, including new/updated tests for the new fields and filtering.
- alembic upgrade head runs successfully, and alembic downgrade base also runs successfully.
- The new filter parameters (language, dialog_length, is_rag, is_transfered_to_operator) and response fields appear in the OpenAPI documentation for GET /interactions.
- Manual testing confirms that filtering the /interactions endpoint by these new parameters works correctly, including the conditional application of is_rag for LLM interactions.
- A manual check confirms the interaction and llm_meta tables in the database have the new columns with correct types and default values.