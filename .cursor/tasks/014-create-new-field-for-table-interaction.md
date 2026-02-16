Task 014 - Interactions API: Add dialog_length field to interaction table

Goal
Add a new dialog_length field to the interaction table in the database and expose it via the Interactions API.

Scope
- Modify the SQLAlchemy model for the interaction table.
- Create a new Alembic migration to add the dialog_length column with a default value.
- Update the Pydantic schemas related to the interaction table to include the new field.
- Update the GET /interactions/{id} API endpoint to return the new dialog_length field in its response.

Requirements
- The new field dialog_length must be an integer type.
- The dialog_length field must have a default value of 0.
- The Alembic migration must include both upgrade and downgrade logic.
- All SQLAlchemy model changes must adhere to SQLAlchemy 2.x style.
- Pydantic schemas must be updated to reflect the new field, following docs/adr/0003-validation-and-error-policy.md.
- The OpenAPI specification must be updated to reflect the change in the API contract for the interaction resource.

Deliverables
- New Alembic migration file in alembic/versions/.
- Updated SQLAlchemy model for interaction (e.g., app/infra/db/models/interaction.py).
- Updated Pydantic schemas for interaction (e.g., app/api/schemas/interaction.py).
- Updated API response for GET /interactions/{id} (e.g., app/api/routes/interaction.py).
- Plan saved to .cursor/plans/014-add-dialog-length-to-interaction.md before implementation.

Verification
- ruff check . passes
- mypy . passes
- pytest passes
- alembic upgrade head runs successfully, and alembic downgrade base also runs successfully.
- The new dialog_length field appears in the OpenAPI documentation for GET /interactions/{id}.
- A manual check confirms the interaction table in the database has the new dialog_length column with the correct type and default value.

Jira Ticket: https://spaceneobank.atlassian.net/browse/AIPL-153