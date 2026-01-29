# Plan: Task 001 - Project Initialization

## Scope & Assumptions

- Create base FastAPI service structure following MVC + DI architecture (ADR-0001)
- Use Poetry for dependency management
- Use SQLAlchemy 2.x style with async support
- Use Pydantic for validation (ADR-0003)
- Database config only (no actual DB tables in this task)
- Implement healthcheck endpoint with proper OpenAPI documentation

### Assumptions
- PostgreSQL will be the database (asyncpg driver)
- Python 3.11+ target
- No authentication in healthcheck endpoint

## Files to Create

### Project Configuration
- `pyproject.toml` - Poetry project with dependencies
- `Dockerfile` - Container definition
- `.env.example` - Environment variables template

### Application Structure (following ADR-0001 MVC layers)
- `app/__init__.py`
- `app/main.py` - FastAPI application entry point with lifespan
- `app/config.py` - Pydantic settings for configuration

### API Layer (Presentation)
- `app/api/__init__.py`
- `app/api/healthcheck.py` - Healthcheck route
- `app/api/deps.py` - FastAPI dependencies (DB session injection)
- `app/api/errors.py` - Error handlers and models

### Schemas (DTOs)
- `app/schemas/__init__.py`
- `app/schemas/common.py` - Shared schemas (error model, healthcheck response)

### Infrastructure Layer (DB)
- `app/infra/__init__.py`
- `app/infra/db/__init__.py`
- `app/infra/db/session.py` - Async engine and session factory
- `app/infra/db/base.py` - SQLAlchemy declarative base

### Alembic (Migrations skeleton)
- `alembic.ini`
- `alembic/env.py`
- `alembic/script.py.mako`
- `alembic/versions/` (empty directory)

### Tests
- `tests/__init__.py`
- `tests/conftest.py` - Pytest fixtures
- `tests/test_healthcheck.py` - Healthcheck endpoint tests

## Commands to Run (Verification)

```bash
# Install dependencies
poetry install

# Lint check
poetry run ruff check .

# Type check
poetry run mypy app

# Run tests
poetry run pytest -v

# Verify service starts (manual)
poetry run uvicorn app.main:app --reload
```

## Project Structure Overview

```
ai.platform.interactionapi/
├── app/
│   ├── __init__.py
│   ├── main.py              # Entry point, lifespan, app factory
│   ├── config.py            # Pydantic Settings
│   ├── api/
│   │   ├── __init__.py
│   │   ├── healthcheck.py   # GET /healthcheck
│   │   ├── deps.py          # DI for DB session
│   │   └── errors.py        # Error handlers
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── common.py        # Error model, healthcheck response
│   └── infra/
│       ├── __init__.py
│       └── db/
│           ├── __init__.py
│           ├── session.py   # Engine, SessionLocal
│           └── base.py      # Declarative base
├── alembic/
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   └── test_healthcheck.py
├── alembic.ini
├── pyproject.toml
├── Dockerfile
└── .env.example
```

## Risks / Rollback Notes

- **Risk**: Dependency version conflicts - mitigated by pinning major versions
- **Risk**: Async DB session complexity - use well-tested patterns from FastAPI docs
- **Rollback**: This is initial setup; rollback = delete all created files and revert branch

## Deliverables Checklist

- [ ] Poetry project with all dependencies
- [ ] FastAPI app with async lifespan
- [ ] Database session DI setup (no actual connection required to pass tests)
- [ ] GET `/healthcheck` endpoint
- [ ] OpenAPI with error models (400/401/500)
- [ ] Dockerfile
- [ ] Tests passing
- [ ] Lint/typecheck passing
