Task 035 - Interactions API: Add flag for empty dialogs

Jira Ticket: https://spaceneobank.atlassian.net/browse/AIPL-316

1. Goal
Add a new optional query parameter is_empty to the GET /interactions endpoint to control filtering of empty dialogs. By default, the endpoint should exclude empty dialogs (is_empty=false and dialog_len !=0), but when is_empty=true is explicitly provided, return all interactions including empty ones.

2. Scope
- Update the GET /interactions endpoint to accept an optional is_empty boolean query parameter.
- Modify the filtering logic in the service and repository layers to handle the new parameter.
- Update Pydantic request schemas to include the new parameter with proper validation.
- Ensure backward compatibility: when is_empty is not provided, default behavior filters out empty dialogs.
- Update OpenAPI specification to document the new parameter.
- Add unit/integration tests covering the new filtering behavior.

3. Requirements
- The is_empty parameter must be optional and default to false when not provided in the request.
- When is_empty=false (default): filter interactions where is_empty=false AND dialog_len != 0.
- When is_empty=true: return all interactions regardless of is_empty flag or dialog_len value.
- The parameter must work in combination with all existing filters (date, phone, scenario, etc.).
- All inbound data must be validated via Pydantic models, returning HTTP 400 for invalid parameters, consistent with docs/adr/0003-validation-and-error-policy.md.
- The filtering logic must be applied at the database query level, not in Python after fetching.
- Ensure correlation ID is propagated and included in logs for the modified API path.
- No breaking changes for existing API consumers - the new parameter is optional and maintains current default behavior.

4. Deliverables
- Updated Pydantic request schema for interaction listing to include the is_empty parameter (e.g., app/schemas/interaction.py).
- Modified API route for GET /interactions to accept and pass the new parameter (e.g., app/api/routes/interaction.py).
- Updated service layer logic to handle the is_empty filtering (e.g., app/services/interaction.py).
- Modified repository method to apply the appropriate SQL WHERE conditions based on the is_empty parameter (e.g., app/infra/db/repositories/interaction.py).
- New or updated tests covering:
  - Default behavior (is_empty not provided) excludes empty dialogs
  - is_empty=false explicitly excludes empty dialogs
  - is_empty=true includes all interactions
  - Parameter validation (invalid boolean values return HTTP 400)
  - Combination with other existing filters
- Updated OpenAPI specification.
- Plan saved to .cursor/plans/035-add-is-empty-flag-for-dialogs.md before implementation.

5. Verification
- ruff format --check . passes
- ruff check . passes
- mypy . passes
- pytest passes, including new/updated tests for the is_empty filtering logic.
- The new is_empty parameter appears correctly in the OpenAPI documentation for GET /interactions.
- Manual testing confirms:
  - Default behavior (no is_empty parameter) excludes interactions where is_empty=true or dialog_len=0.
  - is_empty=false explicitly excludes empty dialogs.
  - is_empty=true returns all interactions including empty ones.
  - Invalid boolean values for is_empty return HTTP 400 errors.
  - The parameter works correctly in combination with other filters.
  - No breaking changes for existing API consumers.