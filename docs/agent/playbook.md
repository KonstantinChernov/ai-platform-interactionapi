# Agent Playbook

This repo is built with a plan-first workflow.

## When implementing a change
1) Read docs/architecture/overview.md and docs/architecture/data-model.md and docs/architecture/typical-tasks.md
2) Produce a plan:
   - impacted modules/files
   - DB changes (tables/columns/indexes)
   - Alembic migration steps (upgrade + downgrade)
   - API contract changes (OpenAPI)
   - verification commands to run
3) Implement incrementally
4) Ensure:
   - input/output validation via Pydantic
   - correlation id is propagated
   - structured logs exist for key paths
5) Provide a short summary of what changed and why.

## DB changes workflow
- Update SQLAlchemy models
- Generate Alembic revision (autogenerate)
- Review/adjust migration:
  - constraints
  - indexes
  - downgrade path

## Definition of Done (DoD)
- Linters pass
- Tests pass
- Migration upgrades cleanly on empty DB
- OpenAPI available and accurate
- Correlation-id and logging requirements met
