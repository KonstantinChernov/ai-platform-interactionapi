# Task 001 - Project initialization

Goal
Implement base for new service

Scope
- This dir (ai.platform.interactionapi) is our working root dir - make project here
- Add project structure. Dirs for routes, models, schemas, alembic etc
- Add etry point for project running
- Add Config (for now only for database)
- Add dockerfile (only dockerfile, not docker-compose)
- Implement db layer - DI, session controller, etc. And use it in app lifespan
- Implement healthchek route

Requirements
- Use poetry, fastapi, sqlalchemy, pydantic
- Use docs/adr guidelines
- Swagger/OpenAPI updated with request/response schemas and 400/401 error model

Deliverables
- API route(s): GET `/healthcheck`
- Service is runnuble
- Plan saved to `.cursor/plans/<number>-interactions-list.md` before implementation

Verification
- lint/typecheck/tests pass
- healthcheck appears in Swagger