# Plan 009 - Move dialog_type to project

## Task Reference
`.cursor/tasks/009-move-dialog_type-to-project.md`

## Goal
Move field `dialog_type` from table `interaction` to table `project`. A project has one dialog type (RASA or LLM); interactions inherit it via project relationship.

## Scope & Assumptions
- `dialog_type` moves from `interaction` to `project`
- Existing enum `dialog_type` (RASA, LLM) remains; reused for project
- Data migration: for each project, set `project.dialog_type` from its interactions (mode/first non-null); projects with no interactions get NULL
- Interaction list/detail filters by `project.dialog_type` instead of `interaction.dialog_type`
- API response shape unchanged: `dialog_type` still in interaction detail responses, sourced from `project.dialog_type`

## Files to Change

### 1. Migration
- `alembic/versions/003_move_dialog_type_to_project.py` (new)
  - Add `dialog_type` to `project`
  - Migrate data: UPDATE project SET dialog_type = (SELECT mode() WITHIN GROUP (ORDER BY dialog_type) FROM interaction WHERE interaction.project_id = project.id AND dialog_type IS NOT NULL LIMIT 1)
  - Simpler: UPDATE project p SET dialog_type = (SELECT i.dialog_type FROM interaction i WHERE i.project_id = p.id AND i.dialog_type IS NOT NULL LIMIT 1)
  - Drop `dialog_type` from `interaction`
  - Downgrade: add back to interaction, copy from project, drop from project

### 2. DB Models
- `app/infra/db/models/project.py` - Add `dialog_type: Mapped[DialogType | None]`
- `app/infra/db/models/interaction.py` - Remove `dialog_type` column

### 3. Schemas
- `app/schemas/project.py` - Add `dialog_type` to ProjectBase, ProjectCreate, ProjectUpdate, ProjectResponse
- `app/schemas/interaction.py` - Keep `dialog_type` in detail responses (source from project)

### 4. Repository
- `app/infra/db/repositories/interaction.py` - Filter by `project.dialog_type` via join instead of `model.dialog_type`

### 5. Service
- `app/services/project.py` - Pass `dialog_type` when creating project; allow update
- `app/services/interaction.py` - Source `dialog_type` from `i.project.dialog_type` in response builders

### 6. Documentation
- `docs/architecture/data-model.md` - Move dialog_type from interaction to project in DBML

### 7. Tests
- `tests/test_interactions.py` - Update mocks: project must have `dialog_type`; InteractionShortResponse unchanged (no dialog_type in list); detail responses get dialog_type from project

## Implementation Steps
1. Create migration 003
2. Update Project model
3. Update Interaction model (remove dialog_type)
4. Update project schemas
5. Update interaction repository (join project, filter by project.dialog_type)
6. Update project service (create/update with dialog_type)
7. Update interaction service (dialog_type from project in responses)
8. Update data-model.md
9. Update tests
10. Run verification

## Commands to Run
```bash
ruff check .
mypy .
pytest
alembic upgrade head
alembic downgrade -1  # verify downgrade
alembic upgrade head
```

## Risks/Rollback
- Downgrade migrates dialog_type back to interaction from project (best effort per project)
- API contract unchanged; clients unaffected
