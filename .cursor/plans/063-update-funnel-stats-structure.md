# Plan: update funnel daily stats structure

## Scope & assumptions
- Change only `/interactions/dashboard/funnel-statistics` response shape for `daily`.
- Keep `summary` and `total` unchanged.
- New `daily` format: list of days, each day has `date` and `campaigns` map keyed by campaign name (including synthetic `compilation`).
- Existing business calculations remain the same; only representation changes.
- `docs/architecture/overview.md` and `docs/architecture/data-flow.md` are not present in repository, so implementation follows existing architecture and ADRs in `docs/adr/`.

## Files to change
- `app/schemas/dashboard.py` (new daily DTOs for funnel response).
- `app/services/dashboard.py` (transform flat daily items into grouped per-day structure).
- `tests/test_dashboard.py` (update and add service/API tests for new `daily` shape).
- `.cursor/tasks/063-update-funnel-stats-structure.md` (include task file in commit as requested).

## Commands to run
- `wsl git checkout -b feat/update-funnel-stats-structure`
- `wsl poetry env activate`
- `wsl ruff format --check .`
- `wsl ruff check .`
- `wsl mypy .`
- `wsl pytest --cov`
- `wsl pytest`

## Risks / rollback
- Risk: breaking API contract for clients expecting old `daily` list of campaign rows.
- Mitigation: adjust and extend tests for both service and endpoint serialization.
- Rollback: revert schema/service/test changes in a single commit if integration breaks.
