Task 026 - Interactions API: Add new field for table deltam_meta

Jira Ticket: https://spaceneobank.atlassian.net/browse/AIPL-165

Goal
Add a new meta_data field of type jsonb to the deltam_meta table in the database and expose it via the Interactions API.

Scope
- Modify the SQLAlchemy model for the deltam_meta table.
- Create a new Alembic migration to add the meta_data column.
- Update the Pydantic schemas related to the deltam_meta table to include the new field.
- Update the GET /interactions/{id} API endpoint to return the new meta_data field when the associated project's CRM type is DELTAM.

Requirements
- The new field meta_data must be of type jsonb.
- The meta_data field should be nullable.
- The Alembic migration must include both upgrade and downgrade logic.
- All SQLAlchemy model changes must adhere to SQLAlchemy 2.x style.
- Pydantic schemas must be updated to reflect the new field, following docs/adr/0003-validation-and-error-policy.md.
- The OpenAPI specification must be updated to reflect the change in the API contract for the GET /interactions/{id} resource when deltam_meta is included.

Deliverables
- New Alembic migration file in alembic/versions/.
- Updated SQLAlchemy model for deltam_meta (e.g., app/infra/db/models/deltam_meta.py).
- Updated Pydantic schemas for deltam_meta (e.g., app/api/schemas/deltam_meta.py or app/api/schemas/interaction.py if nested).
- Updated API response for GET /interactions/{id} (e.g., app/api/routes/interaction.py).
- Plan saved to .cursor/plans/026-add-meta-data-to-deltam-meta.md before implementation.

Verification
- ruff check . passes
- mypy . passes
- pytest passes
- alembic upgrade head runs successfully, and alembic downgrade base also runs successfully.
- The new meta_data field appears in the OpenAPI documentation for GET /interactions/{id} within the deltam_meta response structure.
- A manual check confirms the deltam_meta table in the database has the new meta_data column with the correct type.
- Manual testing confirms that GET /interactions/{id} returns the meta_data field for interactions associated with DELTAM CRM projects.