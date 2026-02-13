# 011 — Fix timezone-aware datetime model mismatch

## Problem
Production error: `asyncpg.exceptions.DataError: can't subtract offset-naive and offset-aware datetimes`
when filtering interactions by `start_date`/`end_date` with ISO 8601 `Z` suffix (e.g. `2026-01-13T20:00:00.000Z`).

## Root cause
All SQLAlchemy models declare datetime columns as `mapped_column()` without explicit `DateTime(timezone=True)`.
SQLAlchemy infers `TIMESTAMP WITHOUT TIME ZONE` from the Python `datetime` type hint.
However, the actual DB columns (created by migration 001) are `TIMESTAMP WITH TIME ZONE` (`sa.DateTime(timezone=True)`).
When FastAPI parses a tz-aware datetime from the query string, asyncpg rejects the mismatch.

## Scope & assumptions
- 9 model files, 22 datetime columns total — all need `DateTime(timezone=True)`.
- No migration needed — DB schema is already correct (`timestamptz`).
- This is a model-only fix to align SQLAlchemy type metadata with the real DB.

## Files to change
- `app/infra/db/models/interaction.py` — 6 columns
- `app/infra/db/models/project.py` — 2 columns
- `app/infra/db/models/channel.py` — 2 columns
- `app/infra/db/models/message.py` — 3 columns
- `app/infra/db/models/quality_control.py` — 2 columns
- `app/infra/db/models/rasa_meta.py` — 2 columns
- `app/infra/db/models/llm_meta.py` — 2 columns
- `app/infra/db/models/genesys_meta.py` — 2 columns
- `app/infra/db/models/deltam_meta.py` — 2 columns
- `tests/test_interactions.py` — add test for tz-aware date filter

## Commands to run
- `ruff check .`
- `mypy .`
- `pytest`

## Risks / rollback
- Very low risk: no DB change, no API change.
- Rollback: revert model changes.
