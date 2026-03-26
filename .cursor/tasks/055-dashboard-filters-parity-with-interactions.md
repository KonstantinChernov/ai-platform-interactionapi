# Task 056: Dashboard endpoints — filter parity with /interactions

**Jira**: [AIPL-391](https://spaceneobank.atlassian.net/browse/AIPL-391)

## Context

The three `/interactions/dashboard/*` endpoints currently accept only a subset of filters (`project_id`, `start_date`, `end_date`, `source`, and a couple of endpoint-specific ones like `channel_name`, `result_call`, `long_call_threshold`).

The `/interactions` list endpoint supports ~30 filters. Consumers need the same filter set on the dashboard so that statistics reflect the same data slice the user sees in the table.

## Goal

Add every filter that `/interactions` list supports to all three dashboard endpoints:
`campaign-statistics`, `funnel-statistics`, `result-statistics`.

Reuse the existing filter-building logic from `InteractionRepository._apply_common_filters` instead of maintaining a separate `_base_filters` in the dashboard repository.

## Scope

### Filters to add (currently missing from dashboard)

All filters from `app/api/interactions.py::_build_filter_kwargs`:

| Filter | Type | Notes |
|---|---|---|
| `dialog_type` | `DialogType \| None` | Requires JOIN to `project` table |
| `channel_id` | `UUID \| None` | |
| `phone_number` | `str \| None` | Partial ILIKE search |
| `status` | `str \| None` | |
| `result_call` | `list[str] \| None` | Multi-select; currently single on result-statistics |
| `is_autoban` | `bool \| None` | Requires JOIN to `llm_meta` |
| `is_autocensor` | `bool \| None` | Requires JOIN to `llm_meta` |
| `language` | `LanguageType \| None` | |
| `dialog_length` | `int \| None` | Exact match |
| `dialog_length_min` | `int \| None` | |
| `dialog_length_max` | `int \| None` | |
| `is_rag` | `bool \| None` | Requires JOIN to `llm_meta` |
| `is_transfered_to_operator` | `bool \| None` | |
| `channel_name` | `list[str] \| None` | Already on campaign-stats; **add to funnel-stats**; make multi-select on result-stats |
| `tools_used` | `list[str] \| None` | `ARRAY && ARRAY` overlap |
| `feedback` | `list[str] \| None` | OR across `interaction.feedback` and `message.feedback` |
| `message_content_search` | `str \| None` | EXISTS subquery on `message.content` |
| `aiph_scenario_path` | `str \| None` | |
| `hangup_reason` | `str \| None` | |
| `tts_score` | `list[int] \| None` | EXISTS subquery on `interaction_quality_control` |
| `asr_score` | `list[int] \| None` | " |
| `script_score` | `list[int] \| None` | " |
| `ai_score` | `list[int] \| None` | " |
| `reviewer_id` | `UUID \| None` | " |
| `type` | `EntityType \| None` | VOICE/CHAT |
| `is_empty` | `bool` | Default `false` (keep current dashboard behavior) |

### Filters already present (keep as-is)

- `project_id` (required) — keep required
- `start_date` / `end_date` — keep as `date` type (dashboard operates on full days)
- `source` — already present on all three endpoints
- `channel_name` (list) — already on campaign-statistics
- `result_call` (single) — already on result-statistics, change to `list[str]`
- `long_call_threshold` — dashboard-specific, keep on campaign-statistics and result-statistics

## Implementation approach

### 1. Extract shared filter builder

Extract `_apply_common_filters` from `InteractionRepository` into a standalone function in a shared module (e.g. `app/infra/db/repositories/filters.py`) so both `InteractionRepository` and `DashboardRepository` can reuse it without circular dependencies.

The dashboard repository's `_base_filters` function should be replaced with calls to the shared filter builder.

### 2. API layer changes

**`app/api/dashboard.py`** — add all missing `Query(...)` parameters to the three endpoint functions. Use the same parameter names, types, defaults, and descriptions as `app/api/interactions.py`.

Consider extracting a shared `FilterParams` dependency (Pydantic model or dataclass with `Query` defaults) so the ~30 filter parameters aren't duplicated across 5+ endpoint functions. This is optional but strongly recommended for DRY.

### 3. Service layer changes

**`app/services/dashboard.py`** — accept the full filter dict (`**filter_kwargs`) in each method and forward it to the repository. No business logic changes for the aggregation itself.

### 4. Repository layer changes

**`app/infra/db/repositories/dashboard.py`**:
- Replace `_base_filters(...)` calls with the shared filter builder.
- Each repository method (`get_campaign_statistics_rows`, `get_funnel_summary_rows`, `get_funnel_daily_rows`, `get_result_distribution_rows`) accepts `**filter_kwargs` and applies them.
- The dashboard repo methods still own the SELECT/GROUP BY/aggregation logic — only the WHERE clause generation is shared.
- `result_call` on result-statistics: change from single `str` filter to multi-select `list[str]` to match `/interactions`.

### 5. Schema changes

**`app/schemas/dashboard.py`**:
- Update `CampaignStatsFilters` and `ResultStatsFilters` to echo all applied filters (or remove the per-endpoint filter echo in favor of a shared `AppliedFilters` schema).

## Database indexes

The dashboard aggregation queries filter primarily on `(project_id, start_time)` with `is_empty = false` and optional additional columns. The existing indexes already cover most patterns:

### Existing indexes that serve the dashboard

| Index | Columns | Notes |
|---|---|---|
| `ix_interaction_proj_start_time_active` | `(project_id, start_time) WHERE is_empty=false AND dialog_length!=0` | Primary dashboard filter path |
| `ix_interaction_proj_source_active` | `(project_id, source) WHERE ...` | When source filter applied |
| `ix_interaction_proj_channel_id_active` | `(project_id, channel_id) WHERE ...` | Campaign/funnel joins |
| `ix_interaction_proj_result_call_active` | `(project_id, result_call) WHERE ...` | Result distribution |
| `ix_interaction_proj_status_active` | `(project_id, status) WHERE ...` | Status filter |
| `ix_interaction_proj_scenario_active` | `(project_id, aiph_scenario_path) WHERE ...` | Scenario filter |
| `ix_interaction_proj_hangup_active` | `(project_id, hangup_reason) WHERE ...` | Hangup filter |
| `ix_interaction_proj_dialog_len_active` | `(project_id, dialog_length) WHERE ...` | Dialog length filter |
| `ix_interaction_proj_language_active` | `(project_id, language) WHERE ...` | Language filter |
| `ix_interaction_proj_feedback_active` | `(project_id, feedback) WHERE ...` | Feedback filter |
| `ix_interaction_proj_tools_nonempty` | `(project_id) WHERE ... AND cardinality(tools_used)>0` | Tools filter |
| `ix_interaction_phone_number_gin` | `phone_number gin_trgm_ops` | Phone ILIKE search |

### New indexes needed

The dashboard's typical access pattern is `project_id + start_time range + is_empty=false + dialog_length>0 + source`. The existing 2-column partial indexes handle each filter independently, but the planner may benefit from a wider composite index that covers the most common dashboard WHERE clause in a single scan:

```
ix_interaction_dashboard_base
  ON interaction (project_id, start_time, source)
  WHERE is_empty = false AND dialog_length != 0
```

This single B-tree index lets PostgreSQL satisfy the three columns that appear in virtually every dashboard query (`project_id = ?`, `start_time BETWEEN ? AND ?`, `source = ?`) without combining multiple indexes.

Additionally, the dashboard queries JOIN to `channel` and GROUP BY `channel.name`. The existing `ix_channel_project_name (project_id, name)` on the channel table already covers this join/group pattern.

If `type` (VOICE/CHAT) filter becomes commonly used on dashboard:

```
ix_interaction_proj_type_active
  ON interaction (project_id, type)
  WHERE is_empty = false AND dialog_length != 0
```

**Summary: 1 required new index, 1 optional.**

All other filter columns are already indexed. No new indexes are needed for `is_transfered_to_operator` or LLM meta booleans since those are low-selectivity flags that combine well with the base partial indexes via bitmap scans.

## Files to change

| File | Change |
|---|---|
| `app/infra/db/repositories/filters.py` | **NEW** — extract shared `apply_interaction_filters()` from `InteractionRepository._apply_common_filters` |
| `app/infra/db/repositories/interaction.py` | Delegate `_apply_common_filters` to imported shared function |
| `app/infra/db/repositories/dashboard.py` | Replace `_base_filters()` with shared filter builder; accept full filter kwargs |
| `app/services/dashboard.py` | Accept full filter kwargs, forward to repo |
| `app/api/dashboard.py` | Add all missing Query parameters to endpoints |
| `app/schemas/dashboard.py` | Update filter echo schemas |
| `app/infra/db/models/interaction.py` | Add new index definition(s) |
| `alembic/versions/020_dashboard_composite_index.py` | **NEW** — migration for new index(es) |
| `tests/test_dashboard.py` | Extend tests for new filter parameters |

## Verification commands

```bash
ruff format --check .
ruff check .
mypy .
pytest
alembic upgrade head   # verify migration
```

## Test requirements

- **API-level**: each new filter parameter is forwarded to the service for all three endpoints.
- **Service-level**: full filter kwargs are forwarded to repo methods.
- **Repository-level**: the shared filter builder applies each condition correctly (already covered by existing interaction tests, but add a smoke test for dashboard repo integration).
- **Negative cases**: invalid enum values return 400, invalid UUIDs return 400.
- **Edge case**: `result_call` on result-statistics now accepts list (backward-compatible: single value still works).

## Risks

- Query plan regression if PostgreSQL chooses the new wider index over a more selective narrow one for non-dashboard queries. Mitigated by partial index (`WHERE is_empty=false AND dialog_length!=0`) scoping it to dashboard-like patterns.
- Breaking change: `result_call` on result-statistics changes from `str` to `list[str]`. Frontend sends `?result_call=X` which FastAPI already accepts for `list[str]` (single element list), so backward-compatible.

## Rollback

- Revert filter parameter additions (API, service, repo).
- Drop new index(es) via `alembic downgrade`.
- The extracted shared filter module can stay as it's a pure refactor.
