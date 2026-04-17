# Task 073 — Filter interactions by `rating` (interaction-level)

## 1. Problem / Context

The **`interaction.rating`** column exists (`String(10)`, nullable) and is already exposed on interaction list/detail responses as **`InteractionShortResponse.rating`** (`app/infra/db/models/interaction.py`, `app/schemas/interaction.py`). There is **no way to filter** list/export results by this field, and **`GET /interactions/filter-options`** does not return distinct **`rating`** values for the UI.

**Do not confuse** with **`message.rating`** (LIKE/DISLIKE on messages, used for likes/dislikes counts). This task is **only** the interaction-level **`interaction.rating`** string.

**Filter semantics:** **`rating`** is a **freetext** field (values are not a fixed enum in the API). Filtering must be **exact match** on a **single** optional value: **`WHERE interaction.rating = :rating`**. Do **not** use **`IN (...)`** or multi-value query params.

## 2. Goal

1. **`GET /interactions`**: optional query parameter **`rating`** (`str | None`, bounded by column length, e.g. **`max_length=10`**) — when set, keep rows where **`interaction.rating`** **equals** that string exactly (**equality**, not **`IN`**).
2. **`GET /interactions/filter-options`**:
   - **Response body:** includes a **`rating`** key: **list of distinct** non-null **`interaction.rating`** values (for dropdown/autocomplete), **scoped** by all other forwarded filters.
   - **Query params:** expose **`rating`** as an optional query parameter (same name and type as list/export) so callers can **scope** filter-options to the subset matching that exact **`interaction.rating`** (correlation / auto-correlation pattern — same idea as **`duration_min`** on filter-options). Forward **`rating`** into **`get_filter_options`** kwargs.
3. **`GET /interactions/export/dialogs`**: optional **`rating`** query param — same equality filter as list.
4. **Dashboard (`GET /interactions/dashboard/*`)**: add optional **`rating`** query parameter everywhere **`_get_dashboard_filter_params`** is used (`app/api/dashboard.py`). Include **`rating`** in the dict returned by **`_get_dashboard_filter_params`** and pass it through **`DashboardService`** into **`DashboardRepository`** so all dashboard SQL paths use **`apply_interaction_filters`** with the same **`rating`** semantics as list/export (exact equality). Statistics must be scoped consistently with **`GET /interactions`** for the same **`project_id`** and filter set (see **`task 060`** / **`task 055`**).

## 3. Files to change

### Schemas
- **`app/schemas/interaction.py`**
  - **`InteractionFilterParams`** (same layer as other scalar filters): add  
    `rating: str | None = Field(default=None, max_length=10, description="Filter by interaction.rating (freetext, exact match)")`
- **`app/schemas/export.py`**
  - **`ExportDialogsFilterParams`**: add the same **`rating`** field (mirror list).

### Shared filter builder
- **`app/infra/db/repositories/filters.py`**
  - **`apply_interaction_filters`**: add `rating: str | None = None`; when **`rating`** is not **`None`**,  
    `query = query.where(Interaction.rating == rating)`  
    (no **`IN`**, no list type).

### Repository
- **`app/infra/db/repositories/interaction.py`**
  - **`_apply_common_filters`**: pass **`rating`** through to **`apply_interaction_filters`**.
  - **`get_filter_options`**: add a task that returns **distinct** `interaction_model.rating` values for the filtered subset (exclude **`NULL`** from the list). Reuse an existing DISTINCT pattern appropriate for string cardinality (e.g. **`_distinct_ordered_column`** or skip-scan — align with similar columns).
  - Extend the **`result`** dict with key **`"rating"`**.
  - Ensure **`filter_kwargs`** accepted by **`get_filter_options`** includes **`rating: str | None`** so **`_apply_common_filters`** scopes sub-queries when **`GET /interactions/filter-options?rating=...`** is used.

### API
- **`app/api/interactions.py`**
  - **`_build_filter_kwargs`**: add **`rating`** and include in returned dict.
  - **`list_interactions`**: **`Query(default=None, max_length=10, ...)`** for **`rating`** (single value).
  - **`get_filter_options`**: add **`Query(default=None, max_length=10, ...)`** for **`rating`** and pass into **`service.get_filter_options`** (must appear alongside other filter query params).

### Export
- **`app/api/export.py`**
  - **`export_dialogs`**: add **`rating`** query param; pass through to **`ExportService.export_dialogs_xlsx`**.
- **`app/services/export.py`**
  - Forward **`rating`** into repository **`get_for_export`** / shared filter kwargs.

### Tests
- **`tests/test_interactions.py`**
  - Update **`EXPECTED_FILTER_KEYS`** to include **`"rating"`**.

### Dashboard
- **`app/api/dashboard.py`** — **`_get_dashboard_filter_params`**: add **`rating`** **`Query(default=None, max_length=10, ...)`** and **`"rating": rating`** in the returned dict (same description as list).
- **`app/services/dashboard.py`** — ensure **`rating`** is forwarded in **`**filter_kwargs`** (or explicit params) to repository methods (follow **`duration_min`** / **`hangup_reason`** pass-through).
- **`app/infra/db/repositories/dashboard.py`** — ensure every query builder that calls **`apply_interaction_filters`** passes **`rating`** through; add **`rating`** to any internal kwargs dicts that mirror the interaction list filters.

### Optional: DB index (per API rules — searchable fields)
- If **`interaction.rating`** has no supporting index, add an **Alembic** migration:  
  `CREATE INDEX CONCURRENTLY ... ON interaction (rating) WHERE rating IS NOT NULL`  
  (and model **`Index`** if the project mirrors partial indexes in SQLAlchemy). Confirm against **`docs/architecture/data-model.md`** and **`docs/adr/0002-db-canonical-and-extensions.md`**.

## 4. Acceptance criteria

- [ ] **`GET /interactions?rating=foo`** returns only rows with **`interaction.rating == 'foo'`** (exact match).
- [ ] **`GET /interactions/filter-options?project_id=...`** JSON includes **`rating`**: list of distinct strings (empty if no data); no **`NULL`** entries.
- [ ] **`GET /interactions/filter-options`** exposes **`rating`** as an optional **query** parameter in OpenAPI; **`GET /interactions/filter-options?rating=foo`** forwards **`rating`** to **`get_filter_options`** and scopes other filter-option keys to interactions with **`interaction.rating = 'foo'`**.
- [ ] **`GET /interactions/export/dialogs?rating=foo`** matches list with the same param.
- [ ] **`GET /interactions/dashboard/campaign-statistics`** (and other **`/interactions/dashboard/*`** routes) accept **`rating`** as an optional query param; **`rating=foo`** scopes results to **`interaction.rating = 'foo'`** (same as list).
- [ ] **`apply_interaction_filters`** / repository tests assert **`WHERE interaction.rating = :rating`** (equality), **not** **`IN`**.
- [ ] **`ruff format --check .`**, **`ruff check .`**, **`mypy .`**, **`pytest`** pass.

## 5. Tests to add/update

- [ ] List: SQL or repo test — optional **`rating`** produces **equality** predicate, not **`IN`**.
- [ ] Filter-options: **`EXPECTED_FILTER_KEYS`** includes **`rating`**; **`get_filter_options`** receives **`rating`** from **`GET /interactions/filter-options?...&rating=...`** (assert kwargs / call args).
- [ ] Repository: **`get_filter_options(rating="x")`** scopes distinct **`rating`** list and does not error (correlation-safe).
- [ ] Export: **`test_export.py`** — **`rating`** forwarded to **`export_dialogs_xlsx`**.
- [ ] Dashboard: **`tests/test_dashboard.py`** — **`rating`** appears in kwargs forwarded from **`_get_dashboard_filter_params`** to **`DashboardService`** (follow existing tests for **`duration_min`** or **`hangup_reason`**); optionally assert repository receives **`rating`** for at least one statistics endpoint.

## 6. Risks / notes

- **Semantics:** **`NULL`** **`interaction.rating`** does not match **`rating=anything`** (equality to **`NULL`** is unknown in SQL — document expected behavior: no rows unless the client filters for empty via a separate contract; out of scope unless product asks).
- **Naming:** OpenAPI shows **`rating`** on both the interaction object and the filter param; descriptions should say **interaction-level** freetext **exact match** to avoid confusion with message LIKE/DISLIKE.

## 7. Out of scope

- Filtering by **`message.rating`** (LIKE/DISLIKE).
- **`ILIKE` / partial / substring** match on **`interaction.rating`** (this task is **exact** only).
- Multi-value or **`IN`** list filters for **`rating`**.

## 8. Plan file

Save implementation plan to **`.cursor/plans/<num>-interactions-filter-rating.md`** before coding (repo rule).
