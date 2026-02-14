Task 018 - Interactions API: Expose Missing Data

Jira Ticket: https://spaceneobank.atlassian.net/browse/AIPL-152

Goal
Expose existing dialog_length (which maps to the duration field in the database), rating, feedback, is_empty, is_problem, and is_error fields in the Interactions API response for both listing and detail endpoints.

Scope
- The /interactions (listing) and /interactions/{id} (detail) API endpoints.
- The service layer logic responsible for retrieving and preparing interaction data.
- Pydantic schemas used for interaction API responses.
- No database schema changes or Alembic migrations are required, as these fields already exist in the interaction table per docs/architecture/data-model.md and Jira comments.

Requirements
- Update Pydantic response schemas (e.g., app/api/schemas/interaction.py) to include dialog_length (mapped from duration), rating, feedback, is_empty, is_problem, and is_error.
- Modify the service layer (e.g., app/services/interaction.py) to retrieve these fields from the interaction table and map them correctly to the API response DTOs.
- Ensure the API endpoints (app/api/routes/interaction.py) correctly return these fields in their responses for both listing and detail views.
- Adhere to docs/adr/0003-validation-and-error-policy.md for Pydantic schema usage.
- The OpenAPI specification must be updated to reflect the changes in the API contract for the interaction resource.
- Add or update unit/integration tests to verify that the new fields are correctly returned in the API responses and that their values are consistent with the database.

Deliverables
- Updated Pydantic schemas for interaction responses (e.g., app/api/schemas/interaction.py).
- Modified service layer logic for interaction retrieval (e.g., app/services/interaction.py).
- Updated API response for GET /interactions and GET /interactions/{id} (e.g., app/api/routes/interaction.py).
- New or updated tests covering the inclusion and correctness of these fields (e.g., tests/api/test_interaction.py, tests/services/test_interaction.py).
- Plan saved to .cursor/plans/018-expose-missing-interaction-data.md before implementation.

Verification
- ruff check . passes
- mypy . passes
- pytest passes, including new/updated tests for interaction responses.
- The new fields (dialog_length, rating, feedback, is_empty, is_problem, is_error) appear in the OpenAPI documentation for GET /interactions and GET /interactions/{id}.
- Manual testing confirms that these fields are present and correctly populated in the API responses for both listing and detail endpoints.