# Plan 049 — Partial phone_number search, type filter, message_content_search SQL-safety

## Scope & Assumptions

1. **phone_number → ILIKE partial search**: Change exact `==` to `ILIKE '%…%'` with LIKE-metachar escaping (`%`, `_`, `\`).
2. **GIN trigram index on phone_number**: New Alembic migration `018_gin_index_phone_number.py` using `CONCURRENTLY`. `pg_trgm` already enabled (migration 006).
3. **type (EntityType) filter**: Add to all list/filter-options/export endpoints, schemas, services, and repository.
4. **message_content_search SQL-safety**: Apply same LIKE-metachar escaping helper.
5. **type in filter options**: Return hardcoded `[e.value for e in EntityType]` — no DB hit.

## Files to Change

| File | Change |
|------|--------|
| `app/infra/db/repositories/interaction.py` | Add `_escape_like()` helper; use in phone_number (→ ilike) and message_content_search; add `type` param to `_apply_common_filters`, `get_list`, `get_total_count`, `get_for_export`; add `type` to `get_filter_options` result. |
| `app/infra/db/models/interaction.py` | Add GIN index to `__table_args__`. |
| `app/api/interactions.py` | Add `type` query param; update `_build_filter_kwargs`; update phone_number description. |
| `app/api/export.py` | Add `type` query param; update phone_number description. |
| `app/schemas/interaction.py` | Add `type` to `InteractionFilterParamsFull`; update phone_number description. |
| `app/schemas/export.py` | Add `type` to `ExportDialogsFilterParams`; update phone_number description. |
| `app/services/interaction.py` | Add `type` kwarg to `list_interactions`. |
| `app/services/export.py` | Add `type` kwarg to `export_dialogs_xlsx`. |
| `alembic/versions/018_gin_index_phone_number.py` | New migration for GIN trigram index. |
| `tests/test_interactions.py` | Tests for partial phone search (ILIKE in SQL), type filter, LIKE escape, filter options `type` key. |
| `tests/test_export.py` | Tests for type filter on export endpoint + service. |

## Commands to Run

1. `ruff format --check .`
2. `ruff check .`
3. `mypy .`
4. `pytest`
5. Alembic migration review (no local DB for upgrade test)

## Risks / Rollback

- All changes are additive. `git revert` + `alembic downgrade` cleanly reverts.
- GIN index uses `CONCURRENTLY` to avoid table locks.
- LIKE escape uses standard `\` convention (`standard_conforming_strings = on` since PG 9.1).
