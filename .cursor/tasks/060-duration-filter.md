# Task 060 — Add `duration` filter (seconds) to all filtered endpoints

**Jira:** [AIPL-461](https://spaceneobank.atlassian.net/browse/AIPL-461)

## 1. Problem / Context

The `interaction.duration` column (integer, seconds) is already stored and returned in responses (`InteractionShortResponse.duration`, `DurationInfo.duration_seconds`) and exposed as a min/max range in `GET /interactions/filter-options`. However, there are **no query parameters** to filter by duration on any endpoint. Users cannot narrow results by call/dialog duration.

The `dialog_length` filter (phrase count) already implements the exact pattern needed: range parameters (`_min` / `_max`) applied everywhere. Duration should follow the same approach but targeting the `Interaction.duration` column (which stores seconds as `Integer | None`).

### Key differences from `dialog_length`

| Aspect | `dialog_length` | `duration` |
|---|---|---|
| Column type | `Integer NOT NULL DEFAULT 0` | `Integer | None` (nullable) |
| Unit | phrase/message count | seconds |
| Exact-match filter | yes (`dialog_length`) | **not needed** (range only) |
| Indexes | `ix_interaction_dialog_length`, `ix_interaction_proj_dlength_active` | `ix_interaction_duration`, `ix_interaction_proj_duration_active` (both already exist) |

## 2. Goal

Add `duration_min` and `duration_max` query parameters (both `ge=0`, optional) to **all** endpoints and layers that currently accept `dialog_length_min` / `dialog_length_max`:

- `GET /interactions` (list)
- `GET /interactions/filter-options`
- `GET /interactions/export/dialogs`
- All `GET /dashboard/*` statistics endpoints (via `_get_dashboard_filter_params`)

The filter SQL: `WHERE duration >= :duration_min AND duration <= :duration_max`, matching the `dialog_length` range pattern.

## 3. Files to change

### Schemas
- **`app/schemas/interaction.py`**
  - `InteractionFilterParams`: add `duration_min: int | None` and `duration_max: int | None` (both `ge=0`)
  - `InteractionFilterParamsFull`: no extra field needed (range only, no exact match)
- **`app/schemas/export.py`**
  - `ExportDialogsFilterParams`: add `duration_min` and `duration_max`

### Shared filter builder
- **`app/infra/db/repositories/filters.py`**
  - `apply_interaction_filters`: add `duration_min` / `duration_max` keyword args (default `None`)
  - Add SQL clauses:
    ```python
    if duration_min is not None:
        query = query.where(Interaction.duration >= duration_min)
    if duration_max is not None:
        query = query.where(Interaction.duration <= duration_max)
    ```

### API endpoints
- **`app/api/interactions.py`**
  - `_build_filter_kwargs`: add `duration_min`, `duration_max` params and include in returned dict
  - `list_interactions`: add `Query(default=None, ge=0, ...)` for both params, pass to service
  - `get_filter_options`: add `Query(default=None, ge=0, ...)` for both params, include in kwargs
- **`app/api/export.py`**
  - `export_dialogs`: add `Query(default=None, ge=0, ...)` for both params, pass to service
- **`app/api/dashboard.py`**
  - `_get_dashboard_filter_params`: add `Query(default=None, ge=0, ...)` for both params, include in returned dict

### Service layer
- **`app/services/interaction.py`** — `list_interactions`, `get_filter_options`: pass through `duration_min` / `duration_max` (already uses `**filter_kwargs`, verify it flows)
- **`app/services/export.py`** — `export_dialogs_xlsx`: pass through (verify)
- **`app/services/dashboard.py`** — pass through (verify; uses `**filter_kwargs`)

### Repository layer
- **`app/infra/db/repositories/interaction.py`** — `_apply_common_filters` already delegates to `apply_interaction_filters`; verify `duration_min` / `duration_max` flow through `**kwargs`
- **`app/infra/db/repositories/dashboard.py`** — same; verify kwargs pass-through

### No migration needed
Indexes `ix_interaction_duration` and `ix_interaction_proj_duration_active` already exist.

## 4. Acceptance criteria

- [ ] `GET /interactions?duration_min=30&duration_max=120` returns only interactions with `30 <= duration <= 120`
- [ ] `GET /interactions?duration_min=0` returns interactions with `duration >= 0` (excludes `NULL`)
- [ ] `GET /interactions?duration_max=60` returns interactions with `duration <= 60` (excludes `NULL` — SQL comparison with NULL is false)
- [ ] `GET /interactions?duration_min=-1` returns 422 (validation: `ge=0`)
- [ ] `GET /interactions/filter-options?duration_min=30` returns the `duration` range (`from`/`to`) scoped to the filtered subset
- [ ] `GET /interactions/export/dialogs?duration_min=30&duration_max=120` exports only matching rows
- [ ] `GET /dashboard/campaign-statistics?duration_min=30` — statistics are scoped by duration filter
- [ ] All other dashboard endpoints respect the filter
- [ ] `ruff format --check .` passes
- [ ] `ruff check .` passes
- [ ] `mypy .` passes
- [ ] `pytest` passes

## 5. Tests to add/update

### Unit tests (`tests/test_interactions.py`)
- [ ] `test_list_interactions_filter_duration_min` — verify `duration_min` produces SQL `WHERE duration >= :val`
- [ ] `test_list_interactions_filter_duration_max` — verify `duration_max` produces SQL `WHERE duration <= :val`
- [ ] `test_list_interactions_filter_duration_range` — both min and max together
- [ ] `test_list_interactions_filter_duration_min_negative_value_returns_422` — validation error
- [ ] `test_list_interactions_filter_duration_max_negative_value_returns_422` — validation error
- [ ] `test_list_interactions_filter_duration_non_integer_returns_422` — type validation
- [ ] `test_filter_options_includes_duration_with_duration_filter` — verify filter-options response scoped by duration

### Dashboard tests (`tests/test_dashboard.py`)
- [ ] Verify `duration_min` / `duration_max` are forwarded to dashboard repo calls (follow existing `dialog_length` forwarding test pattern)

### Export tests (`tests/test_export.py`)
- [ ] Verify `duration_min` / `duration_max` are forwarded to export service (follow existing `dialog_length` forwarding test pattern)
- [ ] Negative-value validation returns 422

## 6. Risks / Notes

- `duration` is **nullable** (`Integer | None`). SQL `WHERE duration >= X` naturally excludes `NULL` rows (NULL comparisons yield NULL/false). This is the desired behavior — interactions without duration should not match range filters.
- No exact-match `duration` filter is included (unlike `dialog_length`). Duration values are continuous; exact match is not useful for UX. If needed later, it can be added trivially.
- The filter-options endpoint already returns `duration` as a `{"from": ..., "to": ...}` range. Adding `duration_min`/`duration_max` query params ensures the returned range is scoped to the filtered subset (same behavior as `dialog_length` range scoping).

## 7. Out of scope

- Adding exact-match `duration` filter
- DB schema or index changes (already covered)
- OpenAPI spec file updates (auto-generated from FastAPI)
- Changes to response schemas (duration already in responses)
