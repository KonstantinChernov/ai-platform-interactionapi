Jira Ticket: https://spaceneobank.atlassian.net/browse/AIPL-154

Task 019 - Interactions API: Fix MessageResponse validation and update testing rules

Goal
Fix the Pydantic validation for the meta_data field within the MessageResponse schema to correctly handle both dictionary and list of dictionaries inputs. Additionally, update the project's testing rules to explicitly require comprehensive test coverage for data types and edge cases.

Scope
- The app.schemas.interaction.MessageResponse Pydantic model.
- The .cursor/rules/40-tests.mdc file.
- Any API endpoints that utilize MessageResponse in their output (e.g., GET /interactions/{id}).
- Existing tests related to MessageResponse validation.

Requirements
- Modify the meta_data field in app.schemas.interaction.MessageResponse to correctly validate inputs that are either a dict[str, Any] or a list[dict[str, Any]].
- Ensure this schema change adheres to the project's validation and error policies as defined in docs/adr/0003-validation-and-error-policy.md and docs/api-guidelines.md.
- Update the .cursor/rules/40-tests.mdc file by adding the following two new rules:
    1.  "Tests should cover positive and negative cases, include checking on corner cases as well"
    2.  "If the task includes data schemes with strong typing tests should check behaviour when data type is wrong"
- Add or update unit/integration tests to verify that the MessageResponse meta_data field correctly validates both dict and list[dict] inputs/outputs, including positive and negative scenarios.
- The OpenAPI specification must be updated to reflect the change in the MessageResponse schema for the meta_data field.

Deliverables
- Modified Pydantic schema for MessageResponse (e.g., in app/schemas/interaction.py).
- Updated .cursor/rules/40-tests.mdc file with the two new testing rules.
- New or updated tests covering the MessageResponse meta_data validation.
- Plan saved to .cursor/plans/019-fix-message-response-validation-and-rules.md before implementation.

Verification
- ruff check . passes
- mypy . passes
- pytest passes, including new/updated tests for MessageResponse meta_data validation (covering positive and negative cases for both dict and list[dict] inputs).
- The OpenAPI documentation for endpoints returning MessageResponse (e.g., GET /interactions/{id}) accurately reflects the updated meta_data type.
- Manual inspection confirms that the two new rules are correctly added to .cursor/rules/40-tests.mdc following the existing markdown structure.