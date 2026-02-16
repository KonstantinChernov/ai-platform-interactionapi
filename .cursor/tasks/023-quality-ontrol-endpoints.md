Jira Ticket: https://spaceneobank.atlassian.net/browse/AIPL-132

Task 023 - Interactions API: Quality Control Endpoints

Goal
Implement CRUD operations for interaction_quality_control records and integrate these records into the detailed interaction view.

Scope
- The interaction_quality_control table in the database.
- New API endpoints for creating, updating, and deleting individual interaction_quality_control records.
- The existing GET /interactions/{id} API endpoint to include associated quality control records.
- Modifications to SQLAlchemy models, Pydantic schemas, service layer logic, and API routes.

Requirements
- New Endpoints:
    - POST /interactions/{interaction_id}/quality-control: Create a new quality control record for a specific interaction. The request body should contain the fields for interaction_quality_control (excluding id, interaction_id, created_at, updated_at). reviewer_id should be provided in the request body.
    - PUT /interactions/{interaction_id}/quality-control/{qc_id}: Update an existing quality control record identified by qc_id for a specific interaction. The request body should contain the fields to be updated.
    - DELETE /interactions/{interaction_id}/quality-control/{qc_id}: Delete a specific quality control record identified by qc_id for a specific interaction.
- Detailed Interaction Endpoint Update:
    - The GET /interactions/{id} endpoint must be updated to include a list of all associated interaction_quality_control records in its response. This list should be an array of InteractionQualityControl response objects.
- Data Model: Utilize the interaction_quality_control table structure as defined in docs/architecture/data-model.md. Note that multiple quality control records can exist for a single interaction.
- Validation: All inbound and outbound data must be validated via Pydantic models. Invalid client parameters must return HTTP 400, consistent with docs/adr/0003-validation-and-error-policy.md and docs/api-guidelines.md.
- Architecture: Adhere to the MVC-style layering (Presentation, Service, Data) and Dependency Injection principles outlined in docs/adr/0001-architecture-baseline.md and docs/agent/overview.md.
- OpenAPI: The Swagger/OpenAPI documentation must be updated for all new and modified endpoints, including accurate request/response schemas and possible error models (400, 500), as per docs/api-guidelines.md and .cursor/rules/30-api.mdc.
- Tests: New behavior must include comprehensive unit and/or integration tests. Tests should cover positive, negative, and corner cases, including data type validation, as per .cursor/rules/40-tests.mdc.
- Correlation ID: Ensure the correlation ID is correctly extracted, propagated, and included in logs for all new and modified API paths, as described in docs/architecture/logging-and-tracing.md.

Deliverables
- New API routes:
    - POST /interactions/{interaction_id}/quality-control
    - PUT /interactions/{interaction_id}/quality-control/{qc_id}
    - DELETE /interactions/{interaction_id}/quality-control/{qc_id}
- Updated API route: GET /interactions/{id} to include a list of interaction_quality_control records.
- New Pydantic schemas for InteractionQualityControl request and response bodies (e.g., app/api/schemas/quality_control.py).
- Updated Pydantic schema for Interaction response (e.g., app/api/schemas/interaction.py) to include the list of quality control records.
- New repository methods for interaction_quality_control CRUD operations (e.g., app/infra/db/repositories/quality_control.py).
- New service methods for interaction_quality_control CRUD operations and for enriching Interaction data with quality control records (e.g., app/services/quality_control.py, app/services/interaction.py).
- Updated SQLAlchemy models if necessary (e.g., app/infra/db/models/quality_control.py).
- New or updated tests covering the new endpoints and the updated GET /interactions/{id} endpoint.
- Plan saved to .cursor/plans/023-interaction-quality-control-api.md before implementation.

Verification
- ruff check . passes
- mypy . passes
- pytest passes, including new tests for interaction_quality_control CRUD and the updated GET /interactions/{id} endpoint.
- The new interaction_quality_control endpoints and the updated GET /interactions/{id} response schema appear correctly in the Swagger/OpenAPI documentation.
- Manual testing confirms:
    - POST /interactions/{interaction_id}/quality-control successfully creates new records.
    - PUT /interactions/{interaction_id}/quality-control/{qc_id} successfully updates existing records.
    - DELETE /interactions/{interaction_id}/quality-control/{qc_id} successfully deletes records.
    - GET /interactions/{id} returns the interaction details along with all associated quality control records.
    - Invalid inputs to the new endpoints return HTTP 400 errors with appropriate details.