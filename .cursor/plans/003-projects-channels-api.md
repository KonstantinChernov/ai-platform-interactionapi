# Plan: 003-projects-channels-api — Projects and Channels CRUD API

## Scope & Assumptions
- Implement full CRUD for both Projects and Channels
- Projects: GET (list), GET (single), POST, PUT, DELETE
- Channels: GET (list), GET (single), POST, PUT, DELETE  
- Follow architecture: API layer → Service layer → Repository/DB layer
- Use existing SQLAlchemy models (Project, Channel) - no DB changes needed
- Pagination for list endpoints using offset/limit strategy
- Swagger/OpenAPI documentation with request/response schemas and 400/401 error models

## Files to Create

### Schemas (Pydantic DTOs)
1. `app/schemas/project.py` — Project request/response schemas
2. `app/schemas/channel.py` — Channel request/response schemas

### Repositories (DB access)
3. `app/infra/db/repositories/project.py` — Project CRUD repository
4. `app/infra/db/repositories/channel.py` — Channel CRUD repository

### Services (Business logic)
5. `app/services/project.py` — Project service layer
6. `app/services/channel.py` — Channel service layer

### API Routes
7. `app/api/projects.py` — Project API endpoints
8. `app/api/channels.py` — Channel API endpoints

### Tests
9. `tests/test_projects.py` — Project API tests
10. `tests/test_channels.py` — Channel API tests

## Files to Modify
1. `app/api/router.py` — Include project and channel routers
2. `app/schemas/common.py` — Add pagination schema

## API Endpoints

### Projects API
| Method | Path | Description |
|--------|------|-------------|
| GET | `/projects/` | List all projects (paginated) |
| GET | `/projects/{id}` | Get project by ID |
| POST | `/projects/` | Create new project |
| PUT | `/projects/{id}` | Update project by ID |
| DELETE | `/projects/{id}` | Delete project by ID |

### Channels API
| Method | Path | Description |
|--------|------|-------------|
| GET | `/channels/` | List all channels (paginated, optionally filtered by project_id) |
| GET | `/channels/{id}` | Get channel by ID |
| POST | `/channels/` | Create new channel |
| PUT | `/channels/{id}` | Update channel by ID |
| DELETE | `/channels/{id}` | Delete channel by ID |

## Implementation Order (TDD)
1. Add pagination schema to common.py
2. Create project schemas → repo → service → API → tests
3. Create channel schemas → repo → service → API → tests
4. Register routers in router.py

## Commands to Run (Verification)
```bash
ruff check .
mypy app
pytest -v
```

## Error Handling
- 400: Validation errors (via Pydantic + existing handler)
- 404: Resource not found (custom NOT_FOUND error)
- 401: Unauthorized (placeholder for future auth)

## Risks & Rollback
- Risk: Circular imports with new modules
  - Mitigation: Follow existing import patterns, absolute imports only
- Rollback: Revert branch, no DB changes needed
