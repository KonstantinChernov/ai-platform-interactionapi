Task 032 - Interactions API: include channel object in interaction responses (avoid extra channel lookup by channel_id)

Jira Ticket: https://spaceneobank.atlassian.net/browse/AIPL-311

1. Goal
Update interactions APIs so clients can render channel-related fields without making a separate channels API request. Today InteractionDetailResponse (and/or list responses) return channel_id, but UI needs the channel object (name) to display channel data without additional API calls.

2. Scope
- Modify the GET /interactions/{id} endpoint to include an embedded channel_name field when channel_id is not null.
- Optionally update the GET /interactions list endpoint to include channel_name in InteractionShortResponse.
- Update Pydantic response schemas to include the new channel_name field.
- Modify the service layer to fetch channel data and populate the channel_name field.
- Update repository layer to perform necessary joins or additional queries to retrieve channel information.

3. Requirements
- When channel_id is not null, interaction responses must include a channel_name field populated from the related channel record.
- When channel_id is null, channel_name must be null.
- The channel_name field should be fetched from channel.name via the existing channel_id foreign key relationship.
- If channel lookup fails (e.g., channel record deleted), channel_name should be null but channel_id should remain unchanged.
- All inbound and outbound data must be validated via Pydantic models, following docs/adr/0003-validation-and-error-policy.md.
- The OpenAPI specification must be updated to reflect the new channel_name field in interaction responses.
- No breaking changes for existing clients - the new channel_name field is additive.
- Add or update unit/integration tests to cover the new channel_name field inclusion logic.

4. Deliverables
- Updated Pydantic schemas for InteractionResponse and optionally InteractionShortResponse (e.g., app/api/schemas/interaction.py).
- Modified service layer logic to fetch and populate channel_name (e.g., app/services/interaction.py).
- Updated repository methods to include channel data in interaction queries (e.g., app/infra/db/repositories/interaction.py).
- Updated API routes for GET /interactions/{id} and optionally GET /interactions (e.g., app/api/routes/interaction.py).
- New or updated tests covering the channel_name field population logic.
- Updated OpenAPI specification.
- Plan saved to .cursor/plans/032-include-channel-object-in-interaction-responses.md before implementation.

5. Verification
- ruff format --check . passes
- ruff check . passes
- mypy . passes
- pytest passes, including new/updated tests for channel_name field inclusion.
- The new channel_name field appears correctly in the OpenAPI documentation for GET /interactions/{id} and optionally GET /interactions.
- Manual testing confirms:
  - GET /interactions/{id} returns channel_name when channel_id is not null.
  - GET /interactions/{id} returns channel_name as null when channel_id is null.
  - channel_name is populated correctly from the related channel record.
  - When channel record is missing, channel_name is null but channel_id remains unchanged.
  - No breaking changes for existing API consumers.