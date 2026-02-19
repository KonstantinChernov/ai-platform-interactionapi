Task 025 - Interactions API: Export Dialogs

Goal
Implement a new backend API endpoint to export dialog data (interactions and messages) to an XLSX file, applying standard filters.

Scope
- Create a new API endpoint for dialog export.
- Implement data retrieval logic from interaction, message, and interaction_quality_control tables.
- Process message.meta_data to extract Suggest, Link, and dynamic tool# / tool#_responce fields.
- Map data to the specified XLSX format (columns: timestamp, sender_id, dialog ID, sender, pharse, Censor, Suggest, Link, tool1, tool1_responce, ..., tool5, tool5_responce, thougts, Feedback, Feedback text).
- Generate and return an XLSX file.

Requirements
- Endpoint: A new GET endpoint, e.g., /interactions/export/dialogs, which accepts standard filtering parameters (e.g., project, channel, date range, phone number, status, source, result_call, etc., similar to /interactions listing endpoint).
- Output Format: XLSX file.
- Data Mapping:
    - timestamp: message.message_time
    - sender_id:
        - For speaker_role = USER or BOT: interaction.meta_data->>'user_id' if present, else interaction.id.
        - For speaker_role = OPERATOR: message.meta_data->>'operator_id' (if absent, NULL).
    - dialog ID: interaction.id
    - sender: message.role (enum value, e.g., 'USER', 'BOT', 'OPERATOR')
    - pharse: message.content
    - Censor: Leave empty (as per clarification).
    - Suggest: Extract from message.meta_data where type = "suggestions". Decode the data field (which is a JSON string containing a data array of objects with value keys) and format as list[value1/value2]. Handle potential \u unicode escapes.
    - Link: Extract from message.meta_data where type = "links". Decode the data field (which is a JSON string containing a data array of objects with title and value keys) and format as JSON. Handle potential \u unicode escapes.
    - tool# / tool#_responce:
        - Extract from message.meta_data where type is not "suggestions" or "links".
        - Up to 5 pairs (tool1 to tool5).
        - tool# column should contain the type value (e.g., "rag_tool", "call_operator").
        - tool#_responce column should contain the data field of the corresponding tool object. Decode the data field if it's a JSON string. Handle potential \u unicode escapes.
        - Tools should be numbered sequentially based on their order of appearance in message.meta_data. If more than 5 tools are present, only the first 5 should be exported.
    - thougts: interaction_quality_control.ai_reasoning (if not present, NULL).
    - Feedback: message.rating
    - Feedback text: message.feedback
- Filtering: The export endpoint should support the same filtering parameters as the existing GET /interactions listing endpoint (e.g., project_id, channel_id, start_time, end_time, phone_number, status, source, result_call, language, dialog_length, is_rag, is_transfered_to_operator, message_content_search).
- Architecture: Adhere to MVC-style layering and Dependency Injection (docs/adr/0001-architecture-baseline.md, docs/agent/overview.md).
- Validation: All inbound data validated via Pydantic models; invalid parameters return HTTP 400 (docs/adr/0003-validation-and-error-policy.md, docs/api-guidelines.md).
- OpenAPI: Swagger/OpenAPI documentation must be updated for the new endpoint, including accurate request parameters, response type (file download), and possible error models (400, 500) (docs/api-guidelines.md, .cursor/rules/30-api.mdc).
- Tests: Comprehensive unit and/or integration tests covering data extraction, mapping, filtering, and file generation (positive, negative, corner cases, data type validation) (.cursor/rules/40-tests.mdc).
- Correlation ID: Ensure correlation ID is extracted, propagated, and included in logs (docs/architecture/logging-and-tracing.md).
- Unicode Handling: Ensure correct decoding of \u escaped characters in JSONB fields for Suggest, Link, and tool#_responce.

Deliverables
- New API route(s) for dialog export (e.g., app/api/routes/export.py).
- New service layer logic for data retrieval, processing, and XLSX generation (e.g., app/services/export.py).
- New repository methods or extensions to existing ones for efficient data fetching.
- Pydantic schemas for export request parameters.
- New or updated tests covering the export functionality.
- Plan saved to .cursor/plans/025-export-dialogs.md before implementation.

Verification
- ruff check . passes
- mypy . passes
- pytest passes, including new tests for the export endpoint.
- The new export endpoint appears in the Swagger/OpenAPI documentation with correct parameters and response type.
- Manual testing confirms:
    - The export endpoint successfully generates an XLSX file.
    - The generated XLSX file contains all specified columns and correctly mapped data.
    - Filtering parameters are applied correctly to the exported data.
    - Suggest, Link, and tool# / tool#_responce fields are correctly extracted, decoded, and formatted.
    - Invalid filter parameters return HTTP 400.

Jira Ticket: https://spaceneobank.atlassian.net/browse/AIPL-102