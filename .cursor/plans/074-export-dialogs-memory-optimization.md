# Task 074 — Export dialogs memory optimization (execution plan)

See task: `.cursor/tasks/074-export-dialogs-memory-optimization.md`.

## Summary

- P0: openpyxl `write_only=True`; save to `SpooledTemporaryFile`; stream response in chunks; `BackgroundTask` cleanup.
- P1: `get_for_export` as async iterator with `yield_per`, batched Message/QC loads, `expunge_all` per chunk.
- Branch: `feat/export-dialogs-memory-optimization`.
- Verification: `ruff format --check .`, `ruff check .`, `mypy .`, `pytest tests/test_export.py -q`, `pytest -q`.

## MR

- Title: **Task 074 — Export Dialogs endpoint: memory optimization (no behavior change)**
- Reviewers (CODEOWNERS): `@dmitrii.kuzmin`, `@a.malygin`
