# Plan: Task 058 add likes/dislikes to funnel dashboard

## Scope & assumptions
- Scope is limited to `GET /interactions/dashboard/funnel-statistics`.
- Add `like` and `dislike` integer fields to both `summary` and `daily` response items.
- Counts are based on `message.rating` values only, excluding `NULL`.
- Supported rating values expected in task: `LIKE` and `DISLIKE`.
- Default date range for funnel endpoint changes to last 2 months when no dates provided.
- If missing DB index for `message.rating`, add Alembic migration.

## Files to change
- `app/schemas/dashboard.py` (extend funnel response schema)
- `app/infra/db/repositories/dashboard.py` (aggregate `LIKE`/`DISLIKE` counts from `message`)
- `app/services/dashboard.py` (map new fields and 2-month default range for funnel)
- `tests/test_dashboard.py` (update/add tests for new fields and date defaulting)
- `alembic/versions/<new_revision>.py` (index for `message.rating`)

## Commands to run (WSL)
- `ruff format --check .`
- `ruff check .`
- `mypy .`
- `pytest`
- `pytest --cov` (or project equivalent; if unavailable, report that clearly)

## Risks / rollback
- Join to `message` may duplicate interaction rows; mitigate via conditional `count(distinct interaction.id)` or pre-aggregated subquery by interaction/day/channel.
- Date-default change could affect previous expectations; cover with tests.
- Migration rollback supported by dropping created index in downgrade.

## Follow-up extension (current chat)
- Extend funnel response with `total` object that contains overall `like` and `dislike` for current filtered dataset.
- Compute totals in service layer from funnel summary rows to keep logic deterministic and avoid extra DB roundtrip.
- Update API and service tests for new response key and aggregate correctness.
