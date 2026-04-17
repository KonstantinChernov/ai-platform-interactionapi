# Plan: Task 073 — Filter interactions by `rating` (interaction-level)

## Scope

- Add optional **`rating`** (exact match on `interaction.rating`, max length 10) to list, filter-options, export, and dashboard routes.
- **`apply_interaction_filters`**: `WHERE interaction.rating = :rating` when set; no `IN` / multi-value.
- **`get_filter_options`**: distinct non-null `interaction.rating` values under key **`rating`**, scoped by all other filters; accept **`rating`** query param to narrow other options (same pattern as `duration_min`).
- Optional: partial index on **`interaction(rating) WHERE rating IS NOT NULL`** + SQLAlchemy `Index` mirror.

## Files to change

- `app/infra/db/repositories/filters.py` — `rating` parameter + equality filter.
- `app/infra/db/repositories/interaction.py` — `get_list`, `get_total_count`, `get_for_export`, `get_filter_options` (skip-scan list + `rating` key).
- `app/schemas/interaction.py` — `InteractionFilterParams.rating`.
- `app/schemas/export.py` — `ExportDialogsFilterParams.rating`.
- `app/api/interactions.py` — `_build_filter_kwargs`, `list_interactions`, `get_filter_options` Query params.
- `app/services/interaction.py` — `list_interactions` kwargs + `filter_kwargs`.
- `app/api/export.py`, `app/services/export.py` — forward `rating`.
- `app/api/dashboard.py` — `_get_dashboard_filter_params` Query + dict.
- `app/infra/db/models/interaction.py` — `Index` for partial index (if migration adds it).
- `alembic/versions/023_*.py` — new migration (revises `022_feedback_options`).
- Tests: `tests/test_interactions.py`, `tests/test_export.py`, `tests/test_dashboard.py` (EXPECTED_FILTER_KEYS, task order mocks, SQL tests, forwarding).

## Verification

- `eval "$(poetry env activate)"` then: `ruff format --check .`, `ruff check .`, `mypy .`, `pytest`.
- `alembic upgrade head` (if DB available) or at least migration syntax review.

## Risks / rollback

- **Rollback**: revert migration; drop index; remove `rating` from API (breaking for clients that start sending it — acceptable during rollout).
- **Filter-options tests**: adding a skip-scan task shifts indices; update `_multi_execute_side_effect` and `TestResultCallUsesDistinctNotSkipScan` accordingly.
