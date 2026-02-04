# Plan 005 - Project CRM

## Task Reference
`.cursor/tasks/007-project-crm.md`

## Goal
Add CRM type field to project and return appropriate CRM meta (deltam_meta or genesys_meta) in RASA/LLM detail endpoints based on project's CRM setting.

## Scope & Assumptions
- Add `crm` field (CrmType enum: GENESYS, DELTAM) to `project` table
- Update existing migration (001_initial_schema.py) - do NOT create new migration
- Update rasa/llm detail endpoints to include CRM meta based on `project.crm` value
- CRM meta returned only for detail endpoints, not list endpoints
- Field is nullable (project may not have CRM configured)

## Files to Change

### 1. Database Layer
- `alembic/versions/001_initial_schema.py` - Add `crm` column to project table
- `app/infra/db/models/project.py` - Add `crm` field to Project model
- `docs/architecture/data-model.md` - Update DBML schema

### 2. Schemas
- `app/schemas/project.py` - Add `crm` field to ProjectBase, ProjectCreate, ProjectUpdate, ProjectResponse
- `app/schemas/interaction.py` - Add DeltamMetaResponse, GenesysMetaResponse, add crm_meta to detail responses

### 3. Repository Layer
- `app/infra/db/repositories/interaction.py` - Load deltam_meta/genesys_meta based on project.crm

### 4. Service Layer
- `app/services/interaction.py` - Map CRM meta to response based on project.crm value

### 5. Tests
- `tests/test_interactions.py` - Add tests for CRM meta in detail responses

## Implementation Steps

1. **Update Migration** - Add `crm` column to project table in 001_initial_schema.py
2. **Update Project Model** - Add `crm: Mapped[CrmType | None]` field
3. **Update Project Schemas** - Add `crm` field to all project schemas
4. **Update data-model.md** - Add `crm` field to project table in DBML
5. **Add CRM Meta Schemas** - Create DeltamMetaResponse and GenesysMetaResponse
6. **Update Detail Response Schemas** - Add `deltam_meta` and `genesys_meta` to InteractionBaseDetailResponse
7. **Update Repository** - Eagerly load deltam_meta/genesys_meta when fetching interaction with project
8. **Update Service** - Map appropriate CRM meta based on project.crm value
9. **Update Tests** - Add tests for CRM meta in responses
10. **Run Verification** - lint/typecheck/tests

## Commands to Run
```bash
ruff check .
mypy .
pytest
alembic upgrade head  # if DB available
```

## Risks/Rollback
- Migration change is safe (adding nullable column)
- API response extension is backward compatible (adding optional fields)
- Rollback: revert commit, migration downgrade drops column

## Verification Checklist
- [ ] Migration includes upgrade and downgrade for `crm` column
- [ ] Project model has `crm` field
- [ ] Project schemas include `crm` field
- [ ] DeltamMetaResponse and GenesysMetaResponse schemas created
- [ ] Detail response schemas include CRM meta fields
- [ ] Repository loads CRM meta relationship
- [ ] Service maps CRM meta based on project.crm
- [ ] Tests cover CRM meta in responses
- [ ] ruff check passes
- [ ] mypy passes
- [ ] pytest passes
- [ ] Swagger shows updated schemas
