# Plan 004 - RASA and LLM Interactions API

## Scope & Assumptions

### Tasks Combined
- Task 005: RASA interactions API (GET listing, GET by ID)
- Task 006: LLM interactions API (GET listing, GET by ID)

### Assumptions
- Models already exist: `Interaction`, `RasaMeta`, `LlmMeta`, `Message`, `InteractionQualityControl`
- Follow existing patterns from projects/channels API
- Interactions are filtered by `dialog_type` (RASA/LLM)
- List endpoint returns short info; detail endpoint returns full data with related entities

## Files to Create/Change

### New Files
1. `app/schemas/interaction.py` - Request/response schemas for interactions
2. `app/infra/db/repositories/interaction.py` - Repository for interaction queries
3. `app/services/interaction.py` - Service layer for business logic
4. `app/api/interactions.py` - API routes for RASA and LLM interactions
5. `tests/test_interactions.py` - Unit tests for interaction endpoints

### Modified Files
1. `app/api/router.py` - Register interactions router

## API Endpoints

### RASA Interactions
- `GET /interactions/rasa` - List RASA interactions (paginated, filtered)
- `GET /interactions/rasa/{id}` - Get single RASA interaction (full data)

### LLM Interactions
- `GET /interactions/llm` - List LLM interactions (paginated, filtered)
- `GET /interactions/llm/{id}` - Get single LLM interaction (full data)

## Filter Parameters (Query)
- `project_id` (UUID) - Filter by project
- `channel_id` (UUID) - Filter by channel  
- `start_date` (datetime) - Filter by start_time >= start_date
- `end_date` (datetime) - Filter by start_time <= end_date
- `phone_number` (str) - Filter by phone number (exact match)
- `status` (str) - Filter by status
- `source` (SourceType enum) - Filter by source (ROBOT/OPERATOR)
- `result_call` (str) - Filter by result_call (partial match)

### RASA-specific filters
- None extra (rasa_steps is JSONB, not filterable simply)

### LLM-specific filters
- `is_autoban` (bool) - Filter by autoban flag
- `is_autocensor` (bool) - Filter by autocensor flag

## Response Schemas

### List Response (Short)
```python
class InteractionShortResponse:
    id: UUID
    type: EntityType
    source: SourceType
    status: str | None
    start_time: datetime | None
    end_time: datetime | None
    duration: int | None
    phone_number: str | None
    result_call: str | None
    project_id: UUID
    channel_id: UUID | None
    created_at: datetime
```

### Detail Response (Full) - RASA
```python
class RasaInteractionDetailResponse:
    # All interaction fields
    # + messages: list[MessageResponse]
    # + quality_control: QualityControlResponse | None
    # + rasa_meta: RasaMetaResponse | None
    # + project: ProjectShortResponse
    # + channel: ChannelShortResponse | None
```

### Detail Response (Full) - LLM
```python
class LlmInteractionDetailResponse:
    # All interaction fields
    # + messages: list[MessageResponse]
    # + quality_control: QualityControlResponse | None
    # + llm_meta: LlmMetaResponse | None
    # + project: ProjectShortResponse
    # + channel: ChannelShortResponse | None
```

## Implementation Order (TDD)

1. Create schemas (`app/schemas/interaction.py`)
2. Create repository (`app/infra/db/repositories/interaction.py`)
3. Create service (`app/services/interaction.py`)
4. Create API routes (`app/api/interactions.py`)
5. Update router (`app/api/router.py`)
6. Create tests (`tests/test_interactions.py`)

## Commands to Run

```bash
# Lint
ruff check .

# Type check
mypy .

# Tests
pytest

# Coverage
pytest --cov
```

## Risks / Rollback

- **Risk**: Large result sets without proper pagination limits
  - **Mitigation**: Enforce max limit of 100 items per request
  
- **Risk**: N+1 queries when loading related entities
  - **Mitigation**: Use joinedload/selectinload for eager loading in detail queries

- **Rollback**: Remove route from router.py, delete new files
