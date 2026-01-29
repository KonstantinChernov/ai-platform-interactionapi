# ADR-0001: Baseline Architecture (MVC + DI)

Status: Accepted

Context
We need consistent service architecture across multiple services with clear boundaries.

Decision
Adopt MVC-style layering:
- Presentation (FastAPI controllers)
- Service (use-cases)
- Data (repositories/DB)
Use dependency injection for DB sessions and service dependencies.

Consequences
+ Easier testing and maintenance
+ Predictable code organization
- Slightly more boilerplate
