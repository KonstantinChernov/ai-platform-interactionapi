# Plan 008 - Message aiph_message_id (UUID)

## Scope & Assumptions

- Add `aiph_message_id` (UUID, nullable) to the `message` table and API
- Field is optional (nullable) for backward compatibility with existing data
- No new endpoints; messages are returned in interaction detail responses (RASA/LLM GET by ID)
- Follow docs/adr guidelines (ADR-0002 DB model, ADR-0003 validation)

## Files to Change

1. `alembic/versions/002_add_message_aiph_message_id.py` - New migration
2. `app/infra/db/models/message.py` - Add `aiph_message_id` column
3. `app/schemas/interaction.py` - Add `aiph_message_id` to `MessageResponse`
4. `docs/architecture/data-model.md` - Update message table definition
5. `app/api/interactions.py` - Add 401 response to OpenAPI for detail endpoints (per task: 400/401 error model)

## Commands to Run

- `alembic upgrade head` - Apply migration (use DATABASE_URL from Dockerfile or env)
- `ruff check .`
- `mypy .`
- `pytest`

## Migration

- Add column: `aiph_message_id UUID NULL`
- Add index: `ix_message_aiph_message_id` for lookups by aiph_message_id
- Downgrade: drop column and index

## Risks / Rollback

- Downgrade migration removes the column; existing data in column would be lost on downgrade
- No breaking API change; adding optional field to response is backward compatible
