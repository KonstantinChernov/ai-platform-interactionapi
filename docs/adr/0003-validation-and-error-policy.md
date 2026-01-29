# ADR-0003: Validation & HTTP 400 Policy

Status: Accepted

Context
We want consistent validation behavior across services and self-documenting schemas.

Decision
All inbound and outbound data is validated via Pydantic models.
Invalid client parameters return HTTP 400.
ORM models are not used as API schemas.

Consequences
+ Consistent behavior and safer refactoring
+ Better OpenAPI schemas
- Additional DTO boilerplate
