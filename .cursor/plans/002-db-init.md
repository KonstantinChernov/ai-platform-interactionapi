# Plan: 002-db-init — Database initialization

## Scope & Assumptions
- Create SQLAlchemy ORM models matching `docs/architecture/data-model.md` DBML schema
- Create Alembic migration for all tables and enums
- Follow SQLAlchemy 2.x style (Mapped[], mapped_column) per 20-db.mdc rules
- Separate ORM models from Pydantic DTOs (per architecture rules)
- Use async PostgreSQL with uuid-ossp and proper indexes

## Files to Create/Change

### New Files
1. `app/infra/db/models/__init__.py` — not needed (core rules: no empty __init__)
2. `app/infra/db/models/enums.py` — Python enums matching DBML
3. `app/infra/db/models/project.py` — Project model
4. `app/infra/db/models/channel.py` — Channel model  
5. `app/infra/db/models/interaction.py` — Interaction model
6. `app/infra/db/models/message.py` — Message model
7. `app/infra/db/models/quality_control.py` — InteractionQualityControl model
8. `app/infra/db/models/deltam_meta.py` — DeltamMeta model
9. `app/infra/db/models/genesys_meta.py` — GenesysMeta model
10. `app/infra/db/models/llm_meta.py` — LlmMeta model
11. `app/infra/db/models/rasa_meta.py` — RasaMeta model
12. `alembic/versions/001_initial_schema.py` — Initial migration

### Modified Files
1. `app/infra/db/base.py` — Import all models for metadata registration

## Models Summary (from data-model.md)

### Enums
- `EntityType`: VOICE, CHAT
- `SourceType`: ROBOT, OPERATOR
- `DialogType`: RASA, LLM
- `CrmType`: DELTAM, GENESYS
- `SpeakerRole`: USER, BOT, OPERATOR
- `GlobalUserRole`: ADMIN, USER, VIEWER
- `ProjectRole`: OWNER, EDITOR, VIEWER

### Tables (9 total)
1. **project** — pk uuid, name, description, archived, parent_id (self-ref), timestamps
2. **channel** — pk uuid, name, aiph_*, flags, project_id FK, timestamps
3. **interaction** — pk uuid, type, source, dialog_type, crm_type, project_id FK, channel_id FK, aiph_*, status, jsonb fields, timestamps, feedback fields
4. **message** — pk bigint auto, interaction_id FK, role, content, meta_data, timestamps
5. **interaction_quality_control** — pk bigint auto, interaction_id FK, reviewer_id, scores/comments, timestamps
6. **deltam_meta** — pk bigint auto, interaction_id unique FK, loan fields, timestamps
7. **genesys_meta** — pk bigint auto, interaction_id unique FK, genesys fields, timestamps
8. **llm_meta** — pk bigint auto, interaction_id unique FK, autoban/autocensor flags, timestamps
9. **rasa_meta** — pk bigint auto, interaction_id unique FK, rasa_steps jsonb, timestamps

## Commands to Run (Verification)
```bash
ruff check .
mypy app
pytest
# Note: alembic upgrade head requires running DB
```

## Risks & Rollback
- Risk: Migration may fail if DB doesn't have uuid-ossp extension
  - Mitigation: Include extension creation in migration
- Rollback: `alembic downgrade base` (will include downgrade logic)

## Migration Strategy
- Single initial migration with all tables
- Enable uuid-ossp extension
- Create all PostgreSQL enums
- Create tables in dependency order: project → channel → interaction → message/meta tables
- Create all indexes as specified in DBML
