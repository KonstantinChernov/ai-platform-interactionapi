# Plan 075 — Script to generate export load test data

## Scope

- Add a **standalone CLI script** (not part of the HTTP API) that inserts **project**, **channel**, **interactions**, and **messages** into PostgreSQL so that `GET /interactions/export/dialogs` can return ~**N** XLSX rows (one row per message).
- Default **N = 1_000_000** messages, split across many interactions so export streaming/hydration behaves similarly to production (chunk size 300 interactions in `get_for_export`).

## Assumptions

- Target DB is the same as the app (`DATABASE_URL` / `settings.database_url`, async PostgreSQL).
- User runs migrations first; schema matches current models.
- Data is for **local/staging** load testing only; not run in CI by default.

## Files

- `scripts/generate_export_load_data.py` — argparse CLI, batched inserts via SQLAlchemy `insert()`.

## Verification

- `ruff format --check scripts/generate_export_load_data.py`
- `ruff check scripts/generate_export_load_data.py`
- `mypy scripts/generate_export_load_data.py` (if included in mypy paths; else run project mypy and fix any new issues)

## Risks / rollback

- Inserts a large volume of rows: disk and time; use a dedicated project name and delete by `project_id` if cleanup is needed.
- Long-running transaction avoided by **committing per batch** of rows.
