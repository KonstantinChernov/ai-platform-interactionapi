Task 038 – Remove dynamic `response_columns` and `filters` from Project; hardcode filter options in interaction list

Jira Ticket: TBD

## Goal

Remove the `response_columns` and `filters` fields from the Project entity and all associated logic (dynamic column trimming, project-driven filter-option fetching). The `GET /interactions` endpoint should always return the full `InteractionShortResponse` without any trimming.

**Keep** the `filter` field in `InteractionListResponse`, but instead of populating it from the project's JSONB `filters` config, populate it with available option values for **every** filter parameter the endpoint accepts. This makes the filter metadata self-describing and independent of per-project configuration.

## Filter options to compute

For every filter parameter the `GET /interactions` endpoint accepts, query distinct values or min/max ranges from the DB (scoped by `project_id` when provided). The `filter` dict returned in the response should contain one entry per filter, keyed by parameter name:

| Endpoint parameter | Filter type | Value to compute |
|---|---|---|
| `status` | multi-select | distinct non-null `interaction.status` values |
| `source` | multi-select | distinct non-null `interaction.source` values |
| `result_call` | multi-select | distinct non-null `interaction.result_call` values |
| `language` | multi-select | distinct non-null `interaction.language` values |
| `aiph_scenario_path` | multi-select | distinct non-null `interaction.aiph_scenario_path` values |
| `hangup_reason` | multi-select | distinct non-null `interaction.hangup_reason` values |
| `channel_id` | multi-select | distinct non-null `interaction.channel_id` values (as strings) |
| `start_date` / `end_date` | date-range | `{"from": min(start_time), "to": max(start_time)}` formatted as `YYYY-MM-DD` |
| `dialog_length` | range | `{"from": min(dialog_length), "to": max(dialog_length)}` |
| `duration` | range | `{"from": min(duration), "to": max(duration)}` |
| `tts_score` | range | `{"from": min(quality_control.tts_score), "to": max(quality_control.tts_score)}` |
| `asr_score` | range | `{"from": min(quality_control.asr_score), "to": max(quality_control.asr_score)}` |
| `script_score` | range | `{"from": min(quality_control.script_score), "to": max(quality_control.script_score)}` |
| `ai_score` | range | `{"from": min(quality_control.ai_score), "to": max(quality_control.ai_score)}` |
| `reviewer_id` | multi-select | distinct non-null `quality_control.reviewer_id` values (as strings) |

**Rule:** filter options for integer or datetime fields must always be returned as a range (`{"from": <min>, "to": <max>}`), never as a list of distinct values. All other (string/enum/UUID) fields use multi-select (list of distinct values).

Boolean filters (`is_autoban`, `is_autocensor`, `is_rag`, `is_transfered_to_operator`, `is_empty`) and free-text filters (`phone_number`, `message_content_search`) do **not** need filter-option entries (their possible values are self-evident or unbounded).

`dialog_type` and `project_id` also do not need entries (they are top-level scoping parameters, not data-driven filters).

## Scope

### DB layer
- **Model** (`app/infra/db/models/project.py`): remove the `filters` and `response_columns` mapped columns.
- **Migration**: create a new Alembic migration that drops the `filters` and `response_columns` columns from the `project` table (with a downgrade that re-adds them).

### Schema layer
- **`app/schemas/project.py`**:
  - Remove `FilterType` enum, `FilterConfigItem` model, `INTERACTION_SHORT_RESPONSE_DEFAULT_COLUMNS` constant.
  - Remove `filters` and `response_columns` fields from `ProjectBase`, `ProjectUpdate`, and `ProjectResponse`.
  - Remove the `filters` override and its `# type: ignore` in `ProjectResponse`.
- **`app/schemas/interaction.py`**:
  - **Keep** the `filter` field on `InteractionListResponse`. Update its description to reflect the new behaviour ("Available filter option values for all accepted endpoint filters").

### Service layer
- **`app/services/project.py`**:
  - Remove `get_raw_filters` method.
  - Remove `filters` and `response_columns` assignments in `create_project`.
- **`app/services/interaction.py`**:
  - Remove `_ALWAYS_INCLUDED_COLUMNS` constant.
  - Remove `trim_items` static method.
  - Replace `get_filter_options` — instead of accepting a config list, it should take `project_id: UUID | None` and always compute the hardcoded set of filter options. The service calls a new/rewritten repository method.
  - Wire the new filter-options call into `list_interactions` so that the returned `InteractionListResponse.filter` is always populated.

### Repository layer
- **`app/infra/db/repositories/interaction.py`**:
  - Remove `_resolve_source` helper method.
  - **Rewrite** `get_filter_options` — it no longer takes a `filter_config` list. Instead it receives `project_id: UUID | None` and executes the hardcoded set of queries described in the table above. Scope all queries by `project_id` when non-null.

### API layer
- **`app/api/interactions.py`**:
  - Remove the entire `if project_id is not None` block that fetches the project, computes `filter_options`, trims items via `trim_items`, and returns a `JSONResponse`.
  - The endpoint should simply return `result` directly (which now already contains `filter`).
  - Remove `ProjectService` / `ProjectNotFoundError` imports if they become unused.
  - Remove the `JSONResponse` import if unused.
  - Update endpoint description to remove references to `response_columns` trimming.
  - Return type can be simplified to `InteractionListResponse` (remove `| Any`).

### Tests
- **`tests/test_projects.py`**:
  - Remove the entire "Project filters & response_columns Tests (Task 027)" section and the `TestFiltersFieldValidation` class.
  - Update any remaining project CRUD tests that assert on `filters` or `response_columns` keys in the response.
- **`tests/test_interactions.py`**:
  - Remove `TestTrimItems` class.
  - Remove `test_list_interactions_trimmed_response_when_project_has_response_columns`.
  - Remove `test_list_interactions_full_response_when_response_columns_is_none`.
  - Remove `test_list_interactions_full_response_when_response_columns_is_empty`.
  - Remove tests for invalid column names in `response_columns`.
  - Rewrite `test_list_interactions_returns_filter_options_when_project_has_filters` → the new test should verify that `filter` is always populated in the list response with the hardcoded filter keys.
  - Rewrite the "Repository get_filter_options Tests (Task 030)" section to test the new hardcoded implementation (multi-select distinct values, date-range min/max, range min/max, quality_control joins).
  - Add test: `filter` is returned even when `project_id` is not provided (global scope).
  - Add test: `filter` values are correctly scoped when `project_id` is provided.
  - Add test: integer and datetime filter options are always returned as `{"from": ..., "to": ...}` ranges.

### Plans / docs (clean up)
- Remove `.cursor/plans/027-dynamic-response-schema-filters-columns.md` (or mark obsolete).

## Requirements

- The Alembic migration must include both upgrade and downgrade.
- No breaking changes to other existing fields or endpoints.
- All existing tests (not related to `filters`/`response_columns`/`trim_items`) must continue to pass.
- `GET /interactions` must always return the standard `InteractionListResponse` schema with the `filter` field populated.
- No `JSONResponse` bypass — always return the Pydantic model directly.
- Filter options must be scoped by `project_id` when provided, or global when not.
- Filter options for integer or datetime fields must always be returned as a range object (`{"from": <min>, "to": <max>}`), never as a list of distinct values.
- Filter options for string, enum, and UUID fields must be returned as a list of distinct non-null values (multi-select).

## Verification

- `ruff format --check .` passes
- `ruff check .` passes
- `mypy .` passes
- `pytest` passes (all remaining + new tests green)
- `alembic upgrade head` succeeds; `alembic downgrade -1` also succeeds
- `filters` and `response_columns` no longer appear in OpenAPI docs for Project endpoints
- `filter` key is present in the interaction list response schema and always populated in API responses
- integer/datetime filter options use `{"from", "to"}` range format
