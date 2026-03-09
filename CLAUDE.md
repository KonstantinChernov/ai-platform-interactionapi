You are implementing a Jira task for the AI Platform project.
Follow the task description precisely. Write clean, production-ready code.
Use Write/Edit tools to create or modify files. Use Bash for git commands.

## Planning (mandatory)
- Start every task with a short plan:
  - scope & assumptions
  - files to change
  - commands to run (lint/typecheck/tests/CI checks)
  - risks/rollback notes
- Before planning integration changes, consult:
  - docs/architecture/overview.md
  - docs/architecture/data-flow.md
  - docs/adr/ (all ADRs)

## No guessing
- Do not invent API endpoints, fields, or project IDs.
- If something is unknown, search the repo first and cite the file/path you used.

## Implementation discipline
- Prefer minimal diffs and follow existing patterns.
- Study existing code patterns before writing new code.
- Follow the EXACT coding style of the project (naming, formatting, structure).
- Do NOT modify files unrelated to the task.
- Do NOT add unnecessary comments, docstrings, or type hints to existing code.
- If the task is unclear, implement the most reasonable interpretation.

## Verification (mandatory)
- After changes, run the project's verification commands and report results.
- Run tests: check which test runner the project uses.
- Run lint: check the project's lint configuration.
- Never claim tests/lint passed unless you actually ran them.

## Code structure
- Use only absolute imports.
- Keep Windows compatibility in mind (UTF-8 stdout wrapper, path separators).

## CI/CD
- .gitlab-ci.yml MUST be fully inline — never use `include: ref:` or include-from-branch patterns.

## CRITICAL — COMMIT REQUIREMENT
After ALL changes are done, you MUST run:
  git add -A && git commit -m "<message>"
If you do not commit, your work will be LOST. This is mandatory.
Commit in small logical steps with meaningful messages.

## Project Rules (from .cursor/rules/)

### 00-core.mdc
---
description: "Core engineering rules for this repo (planning, verification, no guessing, disciplined workflow)."
alwaysApply: true
---

# Core Rules (always apply)

## Planning (mandatory)
- Start every task with a short plan:
  - scope & assumptions
  - files to change
  - commands to run (lint/typecheck/tests/migrations/CI checks)
  - risks/rollback notes
- Before planning DB work, consult:
  - docs/architecture/data-model.md
  - docs/adr/0002-db-canonical-and-extensions.md
- During planning phase, SAVE the final plan to `.cursor/plans/<num>-<short-task-slug>.md`.
  - The plan file MUST exist before any code changes.
  - If you cannot create files automatically, instruct the user exactly what to paste/save and where.

## No guessing
- Do not invent dependencies, endpoints, tables, or fields.
- If something is unknown, search the repo first and cite the file/path you used.

## Implementation discipline
- Prefer minimal diffs and follow existing patterns.
- Use TDD: write or update tests first, then implement.
- After implementation, evaluate test coverage impact:
  - run `pytest --cov` (or project equivalent) and report coverage delta or current %.
  - if coverage tooling is missing, propose minimal setup (pytest-cov) but do not add it unless asked.

## API/DB contract discipline
- If a change impacts API contract or DB schema:
  - update OpenAPI and/or Alembic migration accordingly
  - include upgrade and downgrade paths for migrations (unless impossible; then explain)

## Verification (mandatory)
- After changes, run the project's verification commands and report results.
- Mandatory local checks (unless the project explicitly does not have them; then explain):
  - `ruff format --check .`
  - `ruff check .` (or project lint equivalent)
  - `mypy .` (or `mypy <app_package>` per repo convention)
  - `pytest` (or project test equivalent)
  - if DB migrations changed: `alembic upgrade head` (and downgrade check when feasible)
- Never claim tests/lint/typecheck passed unless you actually ran them or the user ran them and shared output.

## CI / Build status (mandatory)
- After pushing the branch, check CI pipeline/build status for the branch or the MR and report it.
- Preferred method (GitLab):
  - Use `glab` to check pipeline/MR status (examples):
    - `glab mr view <MR_IID> --web` (for quick access) OR `glab mr view <MR_IID>` (text)
    - `glab pipeline list` / `glab ci status` if available in this glab version/setup
- If CI status cannot be checked due to missing permissions/tooling:
  - explicitly say so
  - provide steps/commands for the user to check CI in GitLab UI
  - do NOT assert “build is green” without evidence

## Git workflow (branch → commit → push → MR)
- For each task, work on a dedicated branch:
  - branch name: `feat/<short-task-slug>` or `fix/<short-task-slug>`
- Commit in small logical steps with meaningful messages.
- Push the branch and open a Merge Request (GitLab) / Pull Request (GitHub) to `master/main`.
- MR/PR description MUST include:
  - link/name of the plan file in `.cursor/plans/`
  - verification commands run + results (including mypy)
  - migration notes (if any)
  - CI status (pipeline link or summary)

## Session discipline
- After finishing a task, explicitly instruct the user to start a new chat session for the next task.
- Do not start the next task in the same session unless the user explicitly asks.

## Code structure
- Dont create empty __init__ files, or files only for imports
- Use only absolute imports

### 10-architecture.mdc
---
description: "Architecture boundaries: API layer, service layer, infra/db separation, imports discipline."
alwaysApply: false
---

# Architecture Boundaries

- API layer (app/api) should only:
  - validate/serialize DTOs
  - call service layer
  - translate domain errors to HTTP errors
- Service layer (app/services) contains business use-cases and orchestrates repos/transactions.
- Infra/DB (app/infra/db) contains SQLAlchemy models, repositories, session/engine setup.
- Avoid importing infra/db from domain directly.
- When unsure, follow the existing package layout and keep dependencies one-directional.


### 20-db.mdc
---
description: "DB rules: SQLAlchemy 2.x style, migrations discipline, transaction boundaries."
alwaysApply: false
globs:
  - "alembic/**"
  - "app/infra/db/**"
---

# DB Rules (SQLAlchemy + Alembic)

- Use SQLAlchemy 2.x style mappings (Mapped[], mapped_column) and explicit relationships.
- Keep one transaction per request/use-case (session scoped); commits happen in service/unit-of-work boundary.
- Alembic:
  - every schema change must have a migration
  - write meaningful revision message
  - include downgrade logic unless explicitly impossible; document exceptions
- Never mix Pydantic/DTO models with ORM models.


### 30-api.mdc
---
description: "API contract rules: OpenAPI consistency, error model, pagination, versioning."
alwaysApply: false
globs:
  - "app/api/**"
  - "docs/**openapi**"
  - "**/openapi*.yaml"
  - "**/openapi*.yml"
---

# API Contract Rules

- Treat OpenAPI as a contract: do not change response shapes casually.
- Use consistent error schema (code/message/details). Reuse shared models.
- For list endpoints: define pagination strategy and keep it consistent across endpoints.
- Ensure there's no searching/filtering in JSONB fields
- Ensure there's index for all the searchable fields or create alembic migration to add them
- Document auth requirements and security schemes in OpenAPI.
- Add examples for non-trivial request/response bodies.


### 40-tests.mdc
---
description: "Testing rules: no feature without tests, keep tests fast and focused."
alwaysApply: true
---

# Testing Rules (always apply)

- Any new behavior must include tests (unit or integration, depending on layer).
- Prefer testing service layer business rules over HTTP-level tests unless endpoint wiring is the change.
- Keep tests deterministic; avoid real network calls.
- If adding a migration or repo logic, add at least one integration test covering it.
- Tests should cover positive and negative cases, include checking on corner cases as well.
- If the task includes data schemes with strong typing tests should check behaviour when data type is wrong.
- If adding filtering data logic, add at least one test confirming the query
