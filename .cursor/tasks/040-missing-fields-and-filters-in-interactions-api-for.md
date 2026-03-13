Task 040 - Interactions API: Enhance Interaction Responses and Filter Options for Lola Support

Jira Ticket: https://spaceneobank.atlassian.net/browse/AIPL-324

1. Goal
Enhance the Interactions API (GET /interactions and GET /interactions/{id}) to include additional fields in the response and expand the available filter options, specifically for the Lola Support project's frontend requirements. This includes adding interaction ratings counts, the original user question, full channel data for detail view, and new filter options for channels, tools used, and feedback.

2. Scope
- Update InteractionShortResponse and InteractionDetailResponse schemas to include likes_count, dislikes_count, and question.
- Update InteractionDetailResponse to embed a ChannelResponse object for the associated channel.
- Modify the repository and service layers to fetch and populate these new fields efficiently.
- Extend the GET /interactions endpoint's filter options to include distinct values for channel_name, tools_used, and feedback.
- Update OpenAPI specification to reflect all schema and filter option changes.
- Add comprehensive unit/integration tests for new fields and filter options.

3. Requirements
- The GET /interactions and GET /interactions/{id} responses must include likes_count (int) and dislikes_count (int) fields, representing the total count of 'LIKE' and 'DISLIKE' ratings from associated message records.
- The GET /interactions and GET /interactions/{id} responses must include a question (str | None) field, populated by the content of the first message with role = 'USER' for that interaction.
- The GET /interactions/{id} response must include a channel field, which is a full ChannelResponse object, replacing the need for separate channel API calls.
- The tools_used field (list[str]) must be present in InteractionShortResponse and InteractionDetailResponse (already added by AIPL-327, ensure it's selected).
- The GET /interactions endpoint's filter dictionary must include:
    - channel_name: A list of distinct non-null channel.name values.
    - tools_used: A list of distinct non-null values obtained by unnesting interaction.tools_used arrays.
    - feedback: A list of distinct non-null values from both interaction.feedback and message.feedback fields.
- All inbound and outbound data must be validated via Pydantic models, consistent with docs/adr/0003-validation-and-error-policy.md.
- The filtering logic for filter options must be applied at the database query level, not in Python after fetching.
- Ensure correlation ID is propagated and included in logs for all modified API paths.
- No breaking changes for existing API consumers; all new fields are additive or enhance existing data.

4. Deliverables
- Updated Pydantic schemas in app/schemas/interaction.py:
    - InteractionShortResponse: Add likes_count: int = 0, dislikes_count: int = 0, question: str | None.
    - InteractionDetailResponse: Add likes_count: int = 0, dislikes_count: int = 0, question: str | None, channel: ChannelResponse | None.
- New Pydantic schema ChannelResponse in app/schemas/channel.py (if not already existing and suitable).
- Modified repository methods in app/infra/db/repositories/interaction.py:
    - list_interactions: Update query to calculate likes_count, dislikes_count, and question for each interaction. Ensure tools_used is selected.
    - get_interaction_by_id: Update query to calculate likes_count, dislikes_count, question, and join channel data to populate channel object.
    - get_filter_options: Extend to include distinct values for channel_name, tools_used (unnested), and feedback (union of interaction and message feedback).
- Updated service layer logic in app/services/interaction.py to map data from the repository to the updated Pydantic schemas.
- Updated OpenAPI specification to reflect all new fields in InteractionShortResponse, InteractionDetailResponse, and the new filter options for GET /interactions.
- New or updated unit/integration tests covering:
    - Correct calculation and serialization of likes_count and dislikes_count.
    - Correct extraction and serialization of the question field.
    - Correct serialization of the channel object in InteractionDetailResponse.
    - Presence and correct values for channel_name, tools_used, and feedback in the filter options of GET /interactions.
    - Edge cases (e.g., no ratings, no user messages, empty tools_used array, null feedback).
- Plan saved to .cursor/plans/040-interactions-api-lola-enhancements.md before implementation.

5. Verification
- [ ] ruff format --check . passes
- [ ] ruff check . passes
- [ ] mypy . passes
- [ ] pytest passes, including new/updated tests for all new fields and filter options.
- [ ] The new likes_count, dislikes_count, question, and channel fields appear correctly in the OpenAPI documentation for InteractionShortResponse and InteractionDetailResponse.
- [ ] The new channel_name, tools_used, and feedback filter options appear correctly in the OpenAPI documentation for GET /interactions.
- [ ] Manual testing confirms:
    - [ ] GET /interactions returns likes_count, dislikes_count, question, and tools_used with correct values.
    - [ ] GET /interactions/{id} returns likes_count, dislikes_count, question, tools_used, and the full channel object with correct values.
    - [ ] GET /interactions filter options include channel_name, tools_used, and feedback with distinct values.
    - [ ] Filtering by feedback (e.g., ?feedback=Unclear%20answer) correctly filters interactions based on both interaction.feedback and message.feedback.
    - [ ] No breaking changes for existing API consumers.