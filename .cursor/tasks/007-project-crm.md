# Task 008 - Project crm

Goal
Update rasa nd llm api to getting crm meta also

Scope
- Add new field to project table - "crm", now can be only "genesys" or "deltam"
- Update rasa and llm get endpoints. Need to get deltam_meta or genesys_meta according project.crm value
- Get crm meta only for detailed endpoint

Requirements
- Update pevious alembic migration - dont create new one
- Use docs/adr guidelines
- Swagger/OpenAPI updated with request/response schemas and 400/401 error model

Deliverables
- Updated migration
- Updated models and schemas
- Updated API route(s): GET `interactions/rasa/{id}`, GET `interactions/llm/{id}`
- Plan saved to `.cursor/plans/<number>-interactions-list.md` before implementation

Verification
- lint/typecheck/tests pass
- API appears in Swagger