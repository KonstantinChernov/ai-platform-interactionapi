# Task 009 - Move dialog_type to project

Goal
Move field dialog_type from interaction to project

Scope
- Move field dialog_type from table intaraction to table project
- Create and run migration for remove field from interaction and create it in project
- Update schemas and models
- Update data-model file
- Update API

Requirements
- Use data-model.md
- Use docs/adr guidelines
- Swagger/OpenAPI updated with request/response schemas and 400/401 error model

Deliverables
- Field dialog_type moved from table interaction to table project
- Updated models and schemas
- Updated API
- Plan saved to `.cursor/plans/<number>-interactions-list.md` before implementation

Verification
- lint/typecheck/tests pass
- API appears in Swagger