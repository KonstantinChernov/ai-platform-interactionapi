Task 049 — Partial phone_number search, type filter, and message_content_search SQL-safety

## 1. Goal

Four changes in one task:

1. **`phone_number` → partial freetext search** — currently an exact `==` match;
   change to case-insensitive `ILIKE '%…%'` partial match and add a GIN trigram
   index on `interaction.phone_number` so the `ILIKE` can use an index scan
   instead of a sequential scan.
2. **GIN trigram index for `phone_number`** — create
   `ix_interaction_phone_number_gin USING gin (phone_number gin_trgm_ops)`.
   `pg_trgm` extension is already enabled (migration 006).
3. **Add `type` (EntityType) filter** — add it to the list endpoint, filter
   options endpoint, export endpoint, `_apply_common_filters`,
   `_build_filter_kwargs`, service, schemas (`InteractionFilterParamsFull`,
   `ExportDialogsFilterParams`), and return `type` as a key in filter options
   output.

## 2. Current State

### phone_number filter
- `_apply_common_filters` line 181–182:
  `query.where(model.phone_number == str(phone_number))`
  → exact match only.
- Existing btree indexes: `ix_interaction_phone_number`,
  `ix_interaction_project_phone`. Neither supports `ILIKE`.


### type filter
- `Interaction.type` column exists with `EntityType` enum (VOICE/CHAT) and
  index `ix_interaction_type`.
- Not present in `_apply_common_filters`, not accepted by any endpoint or
  service method, not in filter options output.

## 3. Scope & Requirements

### 3.1 phone_number partial search

| Layer | Change |
|-------|--------|
| `app/infra/db/repositories/interaction.py` `_apply_common_filters` | Change `model.phone_number == str(phone_number)` → `model.phone_number.ilike(f"%{phone_number}%")` (with LIKE-metachar escaping, same as 3.2). |
| `app/api/interactions.py` | Update query param description from "exact match" to "partial freetext search (case-insensitive)". |
| `app/api/export.py` | Same description update. |
| `app/schemas/interaction.py` | Update field description in `InteractionFilterParams`. |
| `app/schemas/export.py` | Update field description in `ExportDialogsFilterParams`. |

### 3.2 GIN trigram index for phone_number

| Layer | Change |
|-------|--------|
| `alembic/versions/018_gin_index_phone_number.py` | New migration: `CREATE INDEX CONCURRENTLY ix_interaction_phone_number_gin ON interaction USING gin (phone_number gin_trgm_ops)`. `pg_trgm` is already enabled (migration 006). Use `CONCURRENTLY` to avoid locks. |
| `app/infra/db/models/interaction.py` | Add the GIN index to `__table_args__` for ORM awareness (using `postgresql_using='gin'` and `postgresql_ops`). |


### 3.3 Add `type` (EntityType) filter everywhere

| Layer | Change |
|-------|--------|
| `app/api/interactions.py` – `list_interactions` | Add `type: EntityType \| None = Query(default=None, description="Filter by entity type (VOICE/CHAT)")` query param; add to `_build_filter_kwargs`; pass to service. |
| `app/api/interactions.py` – `get_filter_options` | Same query param. |
| `app/api/export.py` | Same query param; pass to `ExportService`. |
| `app/schemas/interaction.py` – `InteractionFilterParamsFull` | Add `type: EntityType \| None` field. |
| `app/schemas/export.py` – `ExportDialogsFilterParams` | Add `type: EntityType \| None` field. |
| `app/services/interaction.py` – `list_interactions` | Accept `type` kwarg; add to `filter_kwargs` dict. |
| `app/services/export.py` – `export_dialogs_xlsx` | Accept `type` kwarg; forward to repo. |
| `app/infra/db/repositories/interaction.py` – `_apply_common_filters` | Add `type: EntityType \| None = None` param; add clause `query.where(model.type == type)`. |
| `app/infra/db/repositories/interaction.py` – `get_list`, `get_total_count`, `get_for_export` | Add `type` to signatures and pass to `_apply_common_filters`. |
| `app/infra/db/repositories/interaction.py` – `get_filter_options` | Add `type` to skip-scan distinct fields list (or return hardcoded `EntityType` values like `source`/`language`). Since EntityType is a small fixed enum, prefer returning `[e.value for e in EntityType]` without a DB hit, similar to `source` and `language`. |

### 3.4 Return `type` in filter options

In `get_filter_options`, add to the initial hardcoded `result` dict:
```python
result["type"] = [e.value for e in EntityType]
```
No DB query needed — it's a fixed enum.

## 4. Files to Change

| File | Change summary |
|------|----------------|
| `app/infra/db/repositories/interaction.py` | phone_number → ilike partial; add `type` param everywhere; add `type` to filter options output. |
| `app/infra/db/models/interaction.py` | Add GIN index to `__table_args__`. |
| `app/api/interactions.py` | Add `type` query param to `list_interactions` and `get_filter_options`; update phone_number description; update `_build_filter_kwargs`. |
| `app/api/export.py` | Add `type` query param; update phone_number description. |
| `app/schemas/interaction.py` | Add `type` to `InteractionFilterParamsFull`; update phone_number description. |
| `app/schemas/export.py` | Add `type` to `ExportDialogsFilterParams`; update phone_number description. |
| `app/services/interaction.py` | Add `type` kwarg to `list_interactions`. |
| `app/services/export.py` | Add `type` kwarg to `export_dialogs_xlsx`. |
| `alembic/versions/018_gin_index_phone_number.py` | New migration for GIN trigram index on `phone_number`. |
| `tests/test_interactions.py` | Tests for partial phone search, type filter, LIKE escape. |
| `tests/test_export.py` | Tests for type filter on export. |

## 5. Test Plan

### phone_number partial search
- Search `phone_number="123"` matches `"+71234567890"` and `"81230001234"`.
- Search `phone_number="+7"` matches all numbers starting with `+7`.
- Exact full number still matches.
- Case-insensitive: phone numbers are digits so this is mostly a no-op, but verify.
- No match returns empty list.

### type filter
- `type=VOICE` → only VOICE interactions returned.
- `type=CHAT` → only CHAT interactions returned.
- `type=None` → both types returned.
- Combined with `project_id`, `status`, etc. → intersection.
- Export with `type=VOICE` → only VOICE in XLSX.
- Filter options include `"type": ["VOICE", "CHAT"]`.
- Invalid enum value → 422.

### Negative / edge cases
- Empty `phone_number=""` string → treated as no filter (or validation error).
- No interactions match combined filters → empty list, filter options all empty.

## 6. Migration Notes

- **New migration** `018_gin_index_phone_number.py`:
  - `revision: "018_gin_phone_number"`
  - `down_revision: "017_tools_partial_idx"` (verify actual latest revision)
  - Upgrade: `CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_interaction_phone_number_gin ON interaction USING gin (phone_number gin_trgm_ops)`
  - Downgrade: `DROP INDEX CONCURRENTLY IF EXISTS ix_interaction_phone_number_gin`
  - No `pg_trgm` creation needed — already enabled in migration 006.
- Existing btree indexes on phone_number (`ix_interaction_phone_number`,
  `ix_interaction_project_phone`, `ix_interaction_project_phone_start`) can be
  kept for JOIN/ORDER BY or dropped in a follow-up to save write overhead.

## 7. Verification

- [ ] `ruff format --check .`
- [ ] `ruff check .`
- [ ] `mypy .`
- [ ] `pytest` — all existing + new tests pass
- [ ] `alembic upgrade head` — migration applies cleanly
- [ ] `alembic downgrade -1` — downgrade works
- [ ] OpenAPI docs show `type` query parameter on list, filter-options, and export endpoints
- [ ] OpenAPI docs show updated phone_number description ("partial freetext search")
- [ ] Filter options response includes `"type"` key

## 8. Risks / Rollback

- **phone_number partial search performance**: The GIN trigram index handles
  `ILIKE '%…%'` well for short patterns (3+ chars). Very short patterns (1–2
  chars) may cause full scans. Acceptable trade-off; if needed, add a
  `min_length=3` validation on the query param later.
- **Existing btree indexes**: Keeping both btree and GIN indexes increases write
  overhead slightly. If phone_number is no longer used for exact match or
  sorting, old btree indexes can be dropped in a follow-up.
- **LIKE escape backslash convention**: PostgreSQL default `LIKE` escape char
  is `\`. The helper uses `\\` escaping which is the standard convention.
  `standard_conforming_strings = on` (default since PG 9.1) ensures this works.
- **Rollback**: All changes are additive. `git revert` + `alembic downgrade`
  cleanly reverts. No data migration.
