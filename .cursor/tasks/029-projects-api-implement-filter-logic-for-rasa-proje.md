Task 029 - Interactions API: Implement Filter Logic for RASA Projects Collection

Jira Ticket: https://spaceneobank.atlassian.net/browse/AIPL-236

Goal
Implement comprehensive filtering logic for the /interactions API endpoint, specifically for RASA projects, to support various criteria including Date, Phone, Scenario, Duration, Hang Up By, Result, Score, and Annotator.

Scope
- The GET /interactions API endpoint (listing).
- The service layer logic responsible for applying interaction filters.
- The data layer (repository) responsible for constructing database queries based on filter parameters, potentially involving joins with interaction_quality_control.
- Pydantic schemas for request parameters to define the new filter fields.
- The OpenAPI specification for the GET /interactions endpoint.
- New or updated tests to cover the new filter functionality.

Requirements
- Date: Implement a range filter for interaction.start_time (from – to).
- Phone: Implement a single-select, searchable filter for interaction.phone_number.
- Scenario: Implement a single-select, searchable filter for interaction.aiph_scenario_path.
- Duration: Implement a range filter for interaction.dialog_length (number of phrases).
- Hang Up By: Implement a single-select filter for interaction.hangup_reason with options "User" and "Robot".
- Result: Implement a multi-select filter for interaction.result_call.
- Score: Implement filters for interaction_quality_control.tts_score, interaction_quality_control.asr_score, interaction_quality_control.script_score, and interaction_quality_control.ai_score. Each score filter should allow selecting "Good" (maps to 3), "Okay" (maps to 2), and "Bad" (maps to 1) as multi-select options.
- Annotator: Implement a multi-select, searchable filter for interaction_quality_control.reviewer_id.
- All implemented filters must be combinable.
- Adhere to the project's architectural guidelines (MVC, DI) as per docs/adr/0001-architecture-baseline.md and docs/agent/overview.md.
- All inbound data must be validated via Pydantic models, returning HTTP 400 for invalid parameters, consistent with docs/adr/0003-validation-and-error-policy.md and docs/api-guidelines.md.
- The OpenAPI specification must be updated to reflect all new filter parameters for the GET /interactions endpoint, as per docs/api-guidelines.md and .cursor/rules/30-api.mdc.
- New or updated unit/integration tests must cover the new filter functionality, including positive, negative, and corner cases, and data type validation, as per .cursor/rules/40-tests.mdc.
- Ensure correlation ID is propagated and included in logs for the modified API path, as described in docs/architecture/logging-and-tracing.md.

Deliverables
- Updated API route(s) for GET /interactions (e.g., app/api/routes/interaction.py).
- Updated Pydantic schemas for interaction listing request parameters to include all new filter fields (e.g., app/api/schemas/interaction.py).
- Modified service layer logic to process and apply the new filters (e.g., app/services/interaction.py).
- Modified data layer (repository) logic to construct and execute database queries with the new filters, including necessary joins (e.g., app/infra/db/repositories/interaction.py).
- New or updated tests covering the new filter functionality.
- Plan saved to .cursor/plans/029-rasa-projects-filter-logic.md before implementation.

Verification
- ruff format --check . passes
- ruff check . passes
- mypy . passes
- pytest passes, including new/updated tests for all implemented filters.
- The new filter parameters appear correctly in the OpenAPI documentation for GET /interactions.
- Manual testing confirms that all filters (Date, Phone, Scenario, Duration, Hang Up By, Result, Score, Annotator) work as expected, can be combined, and return accurate results.
- Manual testing confirms that invalid filter parameters return HTTP 400 errors with appropriate details.