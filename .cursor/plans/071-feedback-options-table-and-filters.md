# Plan 071: `feedback_options` table + code-based `feedback` filter and `feedback_other`

## Scope and assumptions

- Add PostgreSQL table `feedback_options(code PK, ru, uz)` with seven seeded rows (task table).
- **`feedback` query parameter** values are **stable codes** (e.g. `normal.1`). SQL matches stored `interaction.feedback` / `message.feedback` against **either** `ru` or `uz` for the selected codes (same OR across interaction vs message as today), implemented via `feedback_options` in shared `apply_interaction_filters`.
- **`feedback_other`**: default `false`. When `true`, include rows where **either** interaction or message has non-null feedback **not** in the union of all `ru`/`uz` from `feedback_options` (same OR layers as `feedback`).
- **Combined `feedback` + `feedback_other`**: **OR** between the code-based branch and the “other” branch (union). Pure AND would be unsatisfiable for predefined codes; task allows documenting the boolean in tests.
- **Filter-options**: `feedback` response is always the full predefined set from `feedback_options` as `{code, ru, uz}` (not DISTINCT from data).
- **Dashboard** endpoints that pass `**filter_kwargs` into `apply_interaction_filters` receive `feedback_other` like list/export.

## Files to change

- `alembic/versions/022_feedback_options.py` — create table + seed + downgrade.
- `alembic/env.py` — import new model.
- `app/infra/db/models/feedback_option.py` — ORM model.
- `app/infra/db/repositories/filters.py` — code resolution, `feedback_other`, combine clauses.
- `app/infra/db/repositories/interaction.py` — `feedback_other` on list/count/export; `get_filter_options` feedback task.
- `app/api/interactions.py`, `app/api/export.py`, `app/api/dashboard.py` — query params + `_build_filter_kwargs` / dashboard dict.
- `app/services/interaction.py`, `app/services/export.py` — forward `feedback_other`.
- `app/schemas/interaction.py`, `app/schemas/export.py` — `feedback_other`, docstrings for codes.
- `tests/` — filters/repository/API tests; export vs list kwargs parity; filter-options shape.

## Commands

- `cd /home/kirillkorovin/code/ai.platform.interactionapi && $(poetry env activate) && ruff format --check . && ruff check . && mypy . && pytest`
- `alembic upgrade head` and `alembic downgrade -1` (when DB available).

## Risks / rollback

- **Breaking change**: clients must send **codes** in `feedback`, not raw localized strings.
- Downgrade drops `feedback_options` and seed data.

## Implementation order

1. Migration + model + env import.
2. Extend `apply_interaction_filters` (TDD: tests for SQL shape / behavior).
3. Wire repository, services, APIs, schemas.
4. Replace filter-options feedback task; update tests.
5. Run full verification; push branch and open MR.
