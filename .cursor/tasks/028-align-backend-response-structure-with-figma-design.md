Task 028 - Interactions API: Align Backend Response Structure with Figma Design

Jira Ticket: https://spaceneobank.atlassian.net/browse/AIPL-233

Goal
Align the backend response for interaction listing and detail endpoints with the Figma design, specifically for the fields: Start Date, Phone Number, Scenario Name, Duration (phrase count and duration in seconds), Hang Up By, Result, Score (individual scores), and Annotator (reviewer ID).

Scope
- The GET /interactions (listing) and GET /interactions/{id} (detail) API endpoints.
- Update Pydantic response schemas for InteractionShortResponse and InteractionResponse.
- Modify the service layer to correctly map and structure the data from interaction and interaction_quality_control tables.
- Ensure interaction_quality_control.reviewer_id is exposed for the "Annotator" field, and interaction_quality_control.tts_score, asr_score, script_score are exposed for "Score".
- No database schema changes are required.

Requirements
- Start Date: Map from interaction.start_time.
- Phone Number: Map from interaction.phone_number.
- Scenario Name: Map from interaction.aiph_scenario_path.
- Duration:
    - Combine interaction.dialog_length (for phrase count) and interaction.duration (for duration in seconds) into a single structured object (e.g., {"phrase_count": ..., "duration_seconds": ...}) within the API response.
- Hang Up By: Map from interaction.hangup_reason. The values "User" or "Robot" are expected.
- Result: Map from interaction.result_call.
- Score:
    - Expose interaction_quality_control.tts_score, interaction_quality_control.asr_score, and interaction_quality_control.script_score as a structured object (e.g., {"tts": ..., "asr": ..., "script": ...}) within the API response.
    - These fields should be nullable if no associated quality control record exists.
- Annotator:
    - Expose interaction_quality_control.reviewer_id (UUID) in the API response. The backend will not resolve this ID to a name; frontend will handle name resolution via an external Users service.
    - This field should be nullable if no associated quality control record exists.
- Pydantic Schemas: Update InteractionShortResponse and InteractionResponse to reflect the new structure and fields.
- OpenAPI: Update the OpenAPI specification for GET /interactions and GET /interactions/{id} to reflect the changes in the API contract.
- Tests: Add or update unit/integration tests to verify the correct mapping and structuring of all new/modified fields in the API responses.

Deliverables
- Updated Pydantic schemas for interaction responses (e.g., app/api/schemas/interaction.py).
- Modified service layer logic for interaction retrieval and data mapping (e.g., app/services/interaction.py).
- Updated API response for GET /interactions and GET /interactions/{id} (e.g., app/api/routes/interaction.py).
- New or updated tests covering the inclusion and correctness of these fields.
- Plan saved to .cursor/plans/028-align-interaction-response-with-figma.md before implementation.

Verification
- ruff check . passes
- mypy . passes
- pytest passes, including new/updated tests for interaction responses.
- The updated fields (Start Date, Phone Number, Scenario Name, Duration, Hang Up By, Result, Score, Annotator) appear in the OpenAPI documentation for GET /interactions and GET /interactions/{id} with their new structure.
- Manual testing confirms that the API responses for both listing and detail endpoints include the specified fields with correct data mapping and structure, including the combined Duration, the structured Score, and the reviewer_id for Annotator.