# Architecture Overview — Call Monitoring Backend

## Purpose
Backend service for monitoring call-center conversations (voice/chat) with:
- unified filters and analytics
- realtime monitoring + full history
- extensible support for multiple engines (RASA/LLM) and CRMs (ALPHA/BETA)

## Layering (MVC + DI)
- Presentation: FastAPI routers/controllers
  - Pydantic request/response schemas
  - validation errors -> 400
  - correlation id extraction/propagation
- Service: use-cases
  - orchestrates repositories
  - domain rules, enrichment, aggregation triggers
- Data: repositories & queries
  - SQLAlchemy models and async DB access
  - no business logic in query layer

## DI
- DB session provider is injected per request/use-case
- Services depend on repository interfaces

## Cross-cutting concerns
- Request ID: required for every request; passed to logs and downstream calls
- Logging: structured JSON logs; include correlation_id, service, operation, latency
- OpenAPI: mandatory and up-to-date

## Code structure
- Dont create empty __init__ files, or files only for imports
- Use only absolute imports

## Packages
- Use only poetry for packages managment and running tools
