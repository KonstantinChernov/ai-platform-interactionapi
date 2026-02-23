Task 027 - Interactions API: Add dynamic response schema and filters/columns setting per project

Jira Ticket: TBD

Goal
Allow each project to define its own set of frontend filters and interaction list columns, so the frontend can dynamically render the correct filter controls and table columns per project. The GET /interactions list endpoint should return a trimmed InteractionShortResponse whose fields are dictated by the related project's response_columns setting.

Scope
- Add two new fields to the project table: filters (JSONB) and response_columns (text array).
- Create a new Alembic migration to add these columns.
- Update the SQLAlchemy model for Project to include the new fields.
- Update the Pydantic schemas for Project (ProjectBase, ProjectCreate, ProjectUpdate, ProjectResponse) to include the new fields.
- Modify the GET /interactions list endpoint so that the returned InteractionShortResponse objects only contain the fields specified in the related project's response_columns. If response_columns is null/empty, fall back to the full InteractionShortResponse (backward compatible). Since new projects default to the full field list, this fallback mainly covers legacy rows that were not backfilled.
- Expose the project's filters field via the existing GET /projects and GET /projects/{id} endpoints so the frontend can fetch the filter configuration.

Requirements
- project.filters must be of type JSONB. It stores an array of filter descriptors (e.g. [{"field": "status", "type": "select", "options": ["completed","failed"]}, ...]). The exact JSON structure is opaque to the backend; it is consumed by the frontend. The field should be nullable with a default of null.
- project.response_columns must be of type text[] (PostgreSQL array of text). It stores a list of InteractionShortResponse field names that should be included in the list response (e.g. ["id", "status", "phone_number", "start_time"]). The field should be nullable. The default value must be set to the full list of current InteractionShortResponse fields: ["id", "type", "source", "status", "start_time", "end_time", "duration", "dialog_length", "phone_number", "result_call", "rating", "feedback", "is_empty", "is_problem", "is_error", "is_transfered_to_operator", "language", "project_id", "channel_id", "created_at"]. The Alembic migration must set this default both as a column default and backfill existing rows.
- When response_columns is set on a project, the GET /interactions list endpoint must dynamically build a response that only includes the specified fields. Fields not present in InteractionShortResponse must be silently ignored (do not error). The id field must always be included regardless of the configuration.
- The Alembic migration must include both upgrade and downgrade logic.
- All SQLAlchemy model changes must adhere to SQLAlchemy 2.x style.
- Pydantic schemas must be updated to reflect the new fields, following docs/adr/0003-validation-and-error-policy.md.
- The OpenAPI specification must be updated to reflect the changes in the API contract for both Project and Interaction list endpoints.
- Add or update unit/integration tests to cover:
  - Project CRUD with the new filters and response_columns fields.
  - GET /interactions list returning a trimmed response when response_columns is configured on the project.
  - GET /interactions list returning the full InteractionShortResponse when response_columns is null/empty (backward compatibility).
  - Validation that invalid column names in response_columns are silently ignored.
  - Positive, negative, and corner cases including wrong data types for filters/response_columns.

Deliverables
- New Alembic migration file in alembic/versions/.
- Updated SQLAlchemy model for Project (app/infra/db/models/project.py).
- Updated Pydantic schemas for Project (app/schemas/project.py).
- Updated Pydantic schemas / response-building logic for InteractionShortResponse (app/schemas/interaction.py or app/services/interaction.py).
- Updated service layer logic to trim interaction response fields based on project.response_columns (app/services/interaction.py).
- Updated API route(s) for GET /interactions (app/api/routes/interaction.py).
- New or updated tests covering the new fields and dynamic response logic.
- Plan saved to .cursor/plans/027-dynamic-response-schema-filters-columns.md before implementation.

Verification
- ruff format --check . passes
- ruff check . passes
- mypy . passes
- pytest passes, including new/updated tests for the new fields and dynamic response.
- alembic upgrade head runs successfully, and alembic downgrade base also runs successfully.
- The new filters and response_columns fields appear in the OpenAPI documentation for Project endpoints.
- The GET /interactions list endpoint correctly trims response fields based on the project's response_columns setting.
- Manual testing confirms backward compatibility: projects without response_columns return the full InteractionShortResponse.
