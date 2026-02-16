Task 021 - Interactions API: Search by message content

Jira Ticket: https://spaceneobank.atlassian.net/browse/AIPL-159

Goal
Add a new filter to the /interactions API endpoint, allowing users to search for interactions based on the content of their associated messages. The search should support partial, case-insensitive matching.

Scope
- The /interactions API endpoint (listing).
- The service layer logic responsible for filtering interactions.
- The data layer (repository) responsible for querying interactions, specifically joining with the message table and filtering on message.content.
- The message SQLAlchemy model and database schema.
- Pydantic schemas for request validation.
- New or updated tests to cover the new filter functionality.

Requirements
- A new optional query parameter, message_content_search (string), must be added to the GET /interactions endpoint.
- When message_content_search is provided, the API should filter interactions where any associated message's content field contains the search string.
- The search must be case-insensitive and support partial matching (e.g., searching for "hello" should match "Hello world", "say hello", "hello"). This implies using ILIKE in the SQL query.
- A new database index must be created on the message.content column to optimize performance for ILIKE queries. A GIN index with the pg_trgm extension is recommended for this purpose. If pg_trgm is not already enabled, the migration should include a step to enable it.
- An Alembic migration must be created to add this index, including both upgrade and downgrade logic.
- All SQLAlchemy model changes must adhere to SQLAlchemy 2.x style.
- Pydantic schemas for interaction filtering (request parameters) must be updated to include the new message_content_search field, following docs/adr/0003-validation-and-error-policy.md.
- The OpenAPI specification must be updated to reflect the new filter parameter for the /interactions endpoint.
- New or updated unit/integration tests must cover the message_content_search filter, including positive cases (matches found), negative cases (no matches), and edge cases (empty string, special characters).

Deliverables
- New Alembic migration file in alembic/versions/ to add the GIN index on message.content (and potentially enable pg_trgm).
- Updated SQLAlchemy model for Message (e.g., app/infra/db/models/message.py) if index definition is added there, or the index is defined purely in the migration.
- Modified repository logic for interaction retrieval (e.g., app/infra/db/repositories/interaction.py) to incorporate the new filter.
- Modified service layer logic (e.g., app/services/interaction.py) to pass the filter to the repository.
- Updated Pydantic schemas for interaction listing request parameters (e.g., app/api/schemas/interaction.py).
- Updated API route for GET /interactions (e.g., app/api/routes/interaction.py).
- New or updated tests covering the message_content_search filter (e.g., tests/api/test_interaction.py, tests/services/test_interaction.py).
- Plan saved to .cursor/plans/021-interactions-search-by-message-content.md before implementation.

Verification
- ruff check . passes
- mypy . passes
- pytest passes, including new/updated tests for message_content_search filtering.
- alembic upgrade head runs successfully, and alembic downgrade base also runs successfully.
- The new message_content_search filter parameter appears in the OpenAPI documentation for GET /interactions.
- Manual testing confirms that filtering the /interactions endpoint by message_content_search returns correct results, is case-insensitive, and handles partial matches.
- Manual inspection of the database confirms the GIN index exists on message.content.