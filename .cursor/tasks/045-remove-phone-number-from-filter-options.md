# 045 — Remove phone_number from filter options

## 1. Goal

Remove `phone_number` from the filter **options** response (the distinct-values
dropdown payload returned in `InteractionListResponse.filter`). Phone number is
high-cardinality PII data that should not be enumerated in a dropdown — users
already have a free-text search field for it.

> **Scope clarification**: the `phone_number` **query parameter** (filter-by)
> remains untouched. Users can still filter interactions by exact phone number.
> Only the filter-options aggregation (distinct values list) is removed.

## 2. Current State

`get_filter_options` in `InteractionRepository` runs a dedicated query:

```python
phone_query = _filtered(
    select(func.distinct(interaction_model.phone_number)).where(
        interaction_model.phone_number.isnot(None),
    )
)
rows = await self._session.execute(phone_query)
result["phone_number"] = [v for (v,) in rows.all()]
```

This returns all distinct phone numbers matching current filters into
`InteractionListResponse.filter["phone_number"]`. The query is also a
performance concern — high-cardinality `DISTINCT` over potentially millions of
rows.

## 3. Files to Change

| # | File | Change |
|---|------|--------|
| 1 | `app/infra/db/repositories/interaction.py` | **`get_filter_options`**: delete the `phone_query` block (~lines 532-538) and the docstring mention of `phone_number` (~line 442). |
| 2 | `tests/test_interactions.py` | Remove/update any assertions that check for `phone_number` key in the filter options response dict. |
| 3 | `tests/test_export.py` | If any export filter-options tests reference `phone_number` in returned filter dict, update them. |

### Files NOT changed (keep as-is)

| File | Reason |
|------|--------|
| `app/schemas/interaction.py` — `InteractionFilterParams.phone_number` | Filter **parameter** stays; users can still filter by phone. |
| `app/schemas/interaction.py` — `InteractionShortResponse.phone_number` | Response field stays; phone is still shown per-interaction. |
| `app/schemas/interaction.py` — `InteractionBaseDetailResponse.phone_number` | Same — detail response keeps the field. |
| `app/schemas/export.py` — `ExportDialogsFilterParams.phone_number` | Export filter param stays. |
| `app/api/interactions.py` — `phone_number` query param | Endpoint filter param stays. |
| `app/api/export.py` — `phone_number` query param | Endpoint filter param stays. |
| `app/services/interaction.py` — `phone_number` in `list_interactions` | Service passes param to repo; stays. |
| `app/services/export.py` — `phone_number` in `export_dialogs_xlsx` | Same. |
| `app/infra/db/repositories/interaction.py` — `_apply_common_filters` | Filter clause (`model.phone_number == str(phone_number)`) stays. |
| `app/infra/db/models/interaction.py` — `phone_number` column | DB column stays. |

## 4. Implementation Steps

1. **Repository** — delete the phone-number distinct-values block in
   `get_filter_options` and update the method docstring.
2. **Tests** — remove the `test_list_interactions_phone_number_1111_returns_200`
   regression test only if it exclusively tests filter-options dropdown (check
   first — it tests the filter *parameter*, so it likely stays). Remove any
   assertions on `result["phone_number"]` or `filter["phone_number"]` in
   filter-options tests.
3. **Verification** — run `ruff format --check .`, `ruff check .`, `mypy .`,
   `pytest`.

## 5. Risks / Rollback

- **Frontend impact**: if the frontend relies on
  `filter.phone_number` to render a dropdown, it will receive `undefined` for
  that key. Coordinate with FE team.
- **Rollback**: clean `git revert`, no migration involved.
- **Performance**: removing this query is a net positive — one fewer
  high-cardinality `DISTINCT` query per filter-options call.
