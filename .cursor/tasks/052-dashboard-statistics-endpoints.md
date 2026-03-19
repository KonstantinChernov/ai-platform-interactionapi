# Task 052: Dashboard Statistics Endpoints

## Context

The old monitoring backend (`ai.monitoring.backend`) exposes three dashboard endpoints under `/api/sales/` that power the portal dashboard UI. These need to be re-implemented in the new `ai.platform.interactionapi` service using its data model, architecture patterns, and SQLAlchemy 2.x async ORM.

### Old Endpoints Being Migrated

| # | Old Endpoint | Purpose |
|---|---|---|
| 1 | `GET /api/sales/call_statistics` | Marketing campaign call stats grouped by `marketing_data`, with result breakdown and long-call analysis |
| 2 | `GET /api/sales/campaigns/funnel-stats` | Funnel statistics: summary + daily breakdown per campaign (start chats, active chats, link/phone provided) |
| 3 | `GET /api/sales/call_result_statistics` | Call result distribution (grouped by `result_call`), with conversation/no-conversation split and long-call variant |

---

## Resolved Design Decisions

1. **Campaign = `channel.name`**: The old `marketing_data` field maps to `channel.name` in the new model. No new columns needed.
2. **"Active chat" uses `dialog_length >= 4` heuristic**: No subquery on `message` table. This avoids expensive lateral joins and keeps queries fast. The heuristic assumes a minimum of 2 user + 2 bot messages = 4 total.
3. **Default date range = today**: When `start_date`/`end_date` are omitted, default to the current day (same as old system).
4. **Long call threshold = client-provided, default 120s**: All three endpoints accept `long_call_threshold` as optional query param, defaulting to 120 seconds.
5. **`project_id` is always required**: Endpoints are always scoped to a single project.
6. **`source` filter is supported**: Optional `source` query param (ROBOT/OPERATOR) filters interactions by source type.

---

## Data Model Mapping (Old → New)

| Old (`aggregated_calls`) | New (`interaction` + relations) | Notes |
|---|---|---|
| `bot_project_id = 2` | `project_id` (UUID, required param) | Caller supplies `project_id` as query param |
| `marketing_data` | `channel.name` (via `interaction.channel_id → channel.name`) | Campaign = channel name |
| `duration_call` (seconds) | `interaction.duration` (seconds) | Same semantics |
| `dialog_history` (text array) | `interaction.dialog_length` (int) | Old counted user/bot from array; new uses pre-computed phrase count |
| `result_call` | `interaction.result_call` | Same field, same semantics |
| `start_time` | `interaction.start_time` | Same field |
| `source` | `interaction.source` (ROBOT/OPERATOR enum) | Old used NULL vs 'operator'; new uses typed enum |

### Key Definitions

| Concept | Old System | New System |
|---|---|---|
| Has conversation | user_msg ≥ 1 OR bot_msg ≥ 1 (counted from dialog_history array) | `dialog_length > 0` |
| Active chat | user_msg ≥ 2 AND bot_msg ≥ 2 | `dialog_length >= 4` (heuristic) |
| Long call | `duration_call >= 120` (campaign stats) / `>= 10` (result stats) | `duration >= :long_call_threshold` (default 120, client-provided) |
| No result | NULL or empty `result_call` | COALESCE to `"no_result"` |

---

## New Endpoint Specifications

All endpoints live under `/interactions/dashboard/` prefix. All require `project_id` as a mandatory query parameter. When `start_date`/`end_date` are omitted, they default to today.

### Shared base filters (all three endpoints)

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `project_id` | UUID | **yes** | — | Scope to project |
| `start_date` | date | no | today | Filter `start_time >= start_date` |
| `end_date` | date | no | today | Filter `start_time < end_date + 1 day` |
| `source` | SourceType | no | — | Filter by source (ROBOT/OPERATOR) |

### Shared base WHERE clause (all queries)

```
interaction.project_id = :project_id
AND interaction.start_time >= :start_date
AND interaction.start_time < :end_date + interval '1 day'
AND interaction.is_empty = false
AND interaction.dialog_length > 0
[AND interaction.source = :source]  -- optional
```

---

### Endpoint 1: `GET /interactions/dashboard/campaign-statistics`

**Purpose**: Campaign-level interaction statistics with result breakdown.

**Additional Query Parameters**:
| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `channel_name` | list[str] | no | — | Filter by specific channel(s)/campaign(s) |
| `long_call_threshold` | int | no | 120 | Duration in seconds to define "long interaction" |

**Response Schema**:
```json
{
  "campaigns": [
    {
      "campaign_name": "webtest_cpc",
      "total_interactions": 10,
      "long_interactions": 2,
      "long_interactions_percentage": 20.0,
      "result_stats": {
        "link provided": { "count": 7, "percentage": 70.0 },
        "phone provided": { "count": 2, "percentage": 20.0 },
        "no_result": { "count": 1, "percentage": 10.0 }
      }
    }
  ],
  "totals": {
    "total_interactions": 10,
    "long_interactions": 2,
    "long_interactions_percentage": 20.0
  },
  "date_range": {
    "start_date": "2026-03-19",
    "end_date": "2026-03-19"
  },
  "filters": {
    "channel_name": null,
    "source": null
  }
}
```

**SQL Strategy** (SQLAlchemy ORM):
- JOIN `interaction` with `channel` on `channel_id`.
- Apply shared base WHERE + optional `channel.name IN (:channel_names)`.
- Exclude interactions without a channel (`channel_id IS NOT NULL`, `channel.name IS NOT NULL`).
- GROUP BY `channel.name`, `COALESCE(result_call, '') → 'no_result'`.
- Compute `long_interactions` as `COUNT(*) FILTER (WHERE duration >= :threshold)`.
- Post-process in service layer: pivot `(campaign, result_call)` rows into nested dict per campaign.
- Compute totals by summing across all campaigns.

---

### Endpoint 2: `GET /interactions/dashboard/funnel-statistics`

**Purpose**: Campaign funnel metrics (start chats, active chats, link/phone provided) with daily + summary views.

**Additional Query Parameters**: None beyond shared base.

**Response Schema**:
```json
{
  "summary": [
    {
      "campaign_name": "webtest_cpc",
      "start_interactions_count": 10,
      "active_interactions_count": 8,
      "active_rate_percent": 80.0,
      "link_provided_count": 7,
      "phone_provided_count": 2,
      "cr_ppot_percent": 20.0
    }
  ],
  "daily": [
    {
      "date": "2026-03-19",
      "campaign_name": "webtest_cpc",
      "start_interactions_count": 10,
      "active_interactions_count": 8,
      "active_rate_percent": 80.0,
      "link_provided_count": 7,
      "phone_provided_count": 2,
      "cr_ppot_percent": 20.0
    }
  ]
}
```

**Definitions** (using resolved decisions):
- `start_interactions_count`: `COUNT(*)` — all interactions matching base WHERE (already filtered to `dialog_length > 0`).
- `active_interactions_count`: `COUNT(*) FILTER (WHERE dialog_length >= 4)` — heuristic for ≥2 user + ≥2 bot messages.
- `link_provided_count`: `COUNT(*) FILTER (WHERE result_call = 'link provided')`.
- `phone_provided_count`: `COUNT(*) FILTER (WHERE result_call = 'phone provided')`.
- `active_rate_percent`: `active / start * 100`, or 0 if start = 0.
- `cr_ppot_percent`: `phone_provided / total * 100`, or 0 if total = 0.

**SQL Strategy**:
- JOIN `interaction` with `channel` on `channel_id`.
- Apply shared base WHERE + `channel_id IS NOT NULL`.
- **Summary**: GROUP BY `channel.name`. Single query with conditional aggregates.
- **Daily**: GROUP BY `CAST(start_time AS DATE)`, `channel.name`. Same conditional aggregates.
- Run two queries (summary + daily) in service layer, or combine via UNION ALL with a `granularity` discriminator column.
- Compute rate percentages in service layer (avoids zero-division in SQL).

---

### Endpoint 3: `GET /interactions/dashboard/result-statistics`

**Purpose**: Interaction result distribution with conversation presence breakdown.

**Additional Query Parameters**:
| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `result_call` | str | no | — | Filter to specific result_call value (special: `"no_result"` matches NULL/empty) |
| `channel_name` | str | no | — | Filter by campaign/channel name |
| `long_call_threshold` | int | no | 120 | Duration threshold for "long interaction" variant |

**Response Schema**:
```json
{
  "all_interactions": {
    "data": [
      {
        "result_call": "link provided",
        "count": 27,
        "percentage": 77.14,
        "with_conversation": 27,
        "without_conversation": 0,
        "with_conversation_percentage": 100.0,
        "without_conversation_percentage": 0.0
      }
    ],
    "totals": {
      "total_interactions": 35,
      "with_conversation": 35,
      "with_conversation_percentage": 100.0,
      "without_conversation": 0,
      "without_conversation_percentage": 0.0
    }
  },
  "long_interactions": {
    "data": [],
    "totals": {
      "total_interactions": 0,
      "with_conversation": 0,
      "with_conversation_percentage": 0,
      "without_conversation": 0,
      "without_conversation_percentage": 0
    }
  },
  "date_range": {
    "start_date": "2026-03-19",
    "end_date": "2026-03-19"
  },
  "filters": {
    "result_call": null,
    "channel_name": null,
    "source": null
  }
}
```

**Definitions**:
- `with_conversation`: `dialog_length > 0`.
- `without_conversation`: `dialog_length = 0` (note: base WHERE already filters `dialog_length > 0`, so for this endpoint the base filter on `dialog_length` should be relaxed — include `dialog_length = 0` rows too, only keep `is_empty = false`).
- NULL/empty `result_call` → COALESCE to `"no_result"`.
- `result_call = "no_result"` filter → match `result_call IS NULL OR result_call = '' OR result_call = 'no_result'`.
- Long interactions: Same query with additional `WHERE duration >= :threshold`.

**SQL Strategy**:
- Two separate queries: one for all interactions, one for long interactions (`duration >= :threshold`).
- JOIN `channel` only if `channel_name` filter is provided.
- GROUP BY `COALESCE(NULLIF(result_call, ''), 'no_result')`.
- Compute `with_conversation = COUNT(*) FILTER (WHERE dialog_length > 0)` and `without_conversation = COUNT(*) FILTER (WHERE dialog_length = 0)`.
- Compute percentages via window function `SUM(count) OVER ()` or in service layer.
- Compute totals by summing rows in service layer.

**Important difference from endpoints 1 & 2**: This endpoint must NOT filter out `dialog_length = 0` interactions in the base WHERE, because it needs to count "without conversation" rows. Only `is_empty = false` applies.

---

## Architecture & Implementation

### Layer Structure (following existing patterns)

```
app/api/dashboard.py          → FastAPI router (validation, HTTP concerns)
app/schemas/dashboard.py      → Pydantic request/response models
app/services/dashboard.py     → Business logic, orchestration
app/infra/db/repositories/dashboard.py → SQLAlchemy queries
```

### New Files
1. `app/api/dashboard.py` — Router with 3 GET endpoints under `/interactions/dashboard/`
2. `app/schemas/dashboard.py` — Request param models + response schemas
3. `app/services/dashboard.py` — `DashboardService` class with business logic
4. `app/infra/db/repositories/dashboard.py` — `DashboardRepository` class with SQLAlchemy queries

### Modified Files
1. `app/api/router.py` — Include new dashboard router

### No Schema/Migration Changes
The existing data model (`interaction`, `channel`, `message` tables) already contains all required fields. No new columns or tables are needed.

### Indexes
Existing indexes cover the query patterns:
- `ix_interaction_project_start` (project_id, start_time) — date range queries within project
- `ix_interaction_project_channel_start` (project_id, channel_id, start_time) — campaign grouping
- `ix_interaction_result_call` — result_call grouping
- `ix_interaction_duration` — long-call filtering
- `ix_interaction_source` — source filtering

If performance is insufficient on large datasets, consider adding:
- Composite index on `(project_id, start_time, channel_id, result_call, duration)`.

---

## Verification Plan

- `ruff format --check .`
- `ruff check .`
- `mypy .`
- `pytest` (new tests + regression)
- Coverage: target ≥ current baseline

### Test Plan
- **Service-layer unit tests**: percentage computation, zero-division handling, result_call normalization (NULL→"no_result"), campaign pivoting logic, empty dataset handling
- **Repository-level tests**: SQLAlchemy query construction with test fixtures, correct GROUP BY behavior, filter application (project_id, date range, source, channel_name)
- **API-level tests**: parameter validation (missing project_id → 422), date defaulting to today, response schema conformance, source filter enum validation
- **Edge cases**: empty result sets, all interactions have NULL result_call, zero-duration interactions, single-day vs multi-day range, project with no channels, interactions without channel_id
