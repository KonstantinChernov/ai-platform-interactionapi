# Project Constraints (Monitoring Call-Center Calls)

## Stack & Versions (hard constraints)
- Python: 3.12.x (same minor/patch across all services in the system)
- Poetry: 2.2.1 (single toolchain policy)
- FastAPI
- SQLAlchemy (2.x style)
- asyncpg
- Alembic
- Pydantic

All services must keep the same MAJOR versions of the above packages.

## Data Modeling Rules
1) Every service validates input and output using Pydantic models.
   - If validation fails for client-provided parameters → return HTTP 400.
2) All data in services must be described by models:
   - DB data: SQLAlchemy models
   - Non-DB / DTO / external: Pydantic models
3) Layered separation (MVC) + DI:
   - Presentation (API handlers / controllers)
   - Service (business use-cases)
   - Data (repositories, db session, queries)
   DI is mandatory; no hidden global singletons.

## Observability Rules
4) Every request must carry a correlation id (trace id) end-to-end.
5) Every service must have structured logging.

## API Contract Rules
6) Swagger/OpenAPI must be available for every service.
7) OpenAPI is the contract; changes must be reflected in schema.

## DB Evolution Rules
- Prefer additive schema evolution.
- Avoid filtering on jsonb for stable fields (use columns + indexes instead).
- Use explicit indexes for filtering dimensions.

If a requirement conflicts with constraints, document it as an ADR before implementation.
