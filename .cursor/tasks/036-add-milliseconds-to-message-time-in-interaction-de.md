Task 036 - Interactions API: Add milliseconds to message_time in interaction detail API response

Jira Ticket: https://spaceneobank.atlassian.net/browse/AIPL-325

1. Goal
Ensure the message_time field within the messages list in the GET /interactions/{id} API response includes millisecond precision, aligning with the precision stored in the database.

2. Scope
- Modify the GET /interactions/{id} endpoint's response for the message_time field.
- Update the Pydantic schema for MessageResponse to ensure message_time is serialized with milliseconds.
- Verify that the datetime objects retrieved from the database retain millisecond precision.

3. Requirements
- The message_time field in the MessageResponse Pydantic schema must be formatted to include milliseconds (e.g., YYYY-MM-DDTHH:MM:SS.mmmZ or YYYY-MM-DDTHH:MM:SS.mmm).
- The underlying datetime object from the database must retain its millisecond (or microsecond) precision when passed to the Pydantic model.
- No database schema changes are required as timestamptz already stores this precision.
- All inbound and outbound data must be validated via Pydantic models, consistent with docs/adr/0003-validation-and-error-policy.md and docs/api-guidelines.md.
- The OpenAPI specification must be updated to reflect the change in the message_time format (if necessary, e.g., by adding an example showing milliseconds).
- New or updated unit/integration tests must cover the message_time serialization, ensuring millisecond precision is present in the API response.
- No breaking changes for existing API consumers; this is an enhancement of precision.
- Ensure correlation ID is propagated and included in logs for the modified API path.

4. Deliverables
- Updated Pydantic schema for MessageResponse (likely in app/schemas/interaction.py). This may involve ensuring the field is typed as datetime or adding a field_serializer if default behavior is insufficient.
- New or updated tests covering the message_time serialization with millisecond precision.
- Updated OpenAPI specification (if the format string needs to be more explicit than generic date-time).
- Plan saved to .cursor/plans/036-add-milliseconds-to-message-time.md before implementation.

5. Verification
- ruff format --check . passes
- ruff check . passes
- mypy . passes
- pytest passes, including new/updated tests for message_time serialization.
- The message_time field in the OpenAPI documentation for MessageResponse (within InteractionDetailResponse) correctly indicates millisecond precision (e.g., string (date-time) with an example showing milliseconds).
- Manual testing confirms:
    - GET /interactions/{id} returns message_time fields in the messages list with millisecond precision (e.g., 2023-10-27T10:00:00.123456Z or 2023-10-27T10:00:00.123Z).
    - No breaking changes for existing API consumers.