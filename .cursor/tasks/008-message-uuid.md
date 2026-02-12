# Task 008 - Mesage uuid

Goal
Update message - add aiph_message_id to database and API

Scope
- Add field aiph_message_id (uuid) to the table message
- Create and run migration (get database creds url and creds from dockerfie)
- Update schemas and models
- Update API

Requirements
- Use docs/adr guidelines
- Swagger/OpenAPI updated with request/response schemas and 400/401 error model

Deliverables
- New migration
- New field in database table
- Updated models and schemas
- Plan saved to `.cursor/plans/<number>-interactions-list.md` before implementation

Verification
- lint/typecheck/tests pass
- API appears in Swagger