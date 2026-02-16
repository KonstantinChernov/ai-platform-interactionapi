Task 017 - Interactions API: Fix 500 Server Error When Filtering by Phone Number

Jira Ticket: https://spaceneobank.atlassian.net/browse/AIPL-151

Goal
Resolve the 500 Internal Server Error that occurs when filtering the /interactions API endpoint by phone_number with the value "1111". Ensure that valid phone_number inputs are processed correctly and that any truly invalid client-provided parameters result in an HTTP 400 error, as per project validation policies.

Scope
- The /interactions API endpoint (listing).
- The service layer logic responsible for handling interaction filtering.
- The data layer (repository) responsible for querying interactions by phone_number.
- Relevant Pydantic schemas for request validation.
- Existing tests for the /interactions endpoint.

Requirements
- Identify the root cause of the 500 Internal Server Error when phone_number="1111" is used as a filter. This likely involves an unhandled exception in the service or data layer.
- Implement a fix to correctly handle the phone_number filter.
- Ensure that if the phone_number filter value is syntactically valid but semantically incorrect (e.g., a format that causes a database error), it is either handled gracefully or results in an HTTP 400 Bad Request response with appropriate error details, consistent with ADR-0003 and API Guidelines.
- If "1111" (or similar values) are valid inputs for the phone_number field, the API should return the correct filtered results without error.
- Add or update unit/integration tests to cover the phone_number filtering logic, specifically including the problematic "1111" value, and verify correct error handling (either 200 OK with results or 400 Bad Request).
- The OpenAPI specification should be reviewed and updated if any changes to request schemas or error responses are introduced.

Deliverables
- Modified code in the API controller, service, and/or data layers (e.g., app/api/routes/interaction.py, app/services/interaction.py, app/infra/db/repositories/interaction.py).
- Updated Pydantic schemas for interaction filtering if validation logic needs adjustment (e.g., app/api/schemas/interaction.py).
- New or updated tests covering the phone_number filter and its error handling (e.g., tests/api/test_interaction.py, tests/services/test_interaction.py).
- Plan saved to .cursor/plans/017-fix-interactions-phone-filter-500.md before implementation.

Verification
- ruff check . passes
- mypy . passes
- pytest passes, including new/updated tests for phone_number filtering.
- Manual testing confirms that filtering the /interactions endpoint by phone_number="1111" no longer returns a 500 error.
- Verify that the API returns correct results for valid phone_number filters.
- Verify that if "1111" (or similar problematic values) are considered invalid, the API returns an HTTP 400 with a clear, consistent error message.
- The OpenAPI documentation accurately reflects any changes to request parameters or error responses.