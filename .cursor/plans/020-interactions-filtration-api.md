# Plan 020 — New Filtration API for FE

## Scope & Assumptions
- Add `language` (ENUM RU/UZ, nullable) and `is_transfered_to_operator` (BOOLEAN, default false) columns to `interaction` table.
- Add `is_rag` (BOOLEAN, default false) column to `llm_meta` table.
- Expose new filter query params on `GET /interactions`: `language`, `dialog_length`, `is_rag`, `is_transfered_to_operator`.
- `dialog_length` column already exists (migration 004); only adding filter capability.
- `is_rag` filter applies only when `dialog_type` is LLM (same pattern as `is_autoban`/`is_autocensor`).
- New fields appear in response schemas (short + detail + llm_meta).

## Files to Change
| Layer | File | Change |
|-------|------|--------|
| Enum  | `app/infra/db/models/enums.py` | Add `LanguageType` enum |
| Model | `app/infra/db/models/interaction.py` | Add `language`, `is_transfered_to_operator` |
| Model | `app/infra/db/models/llm_meta.py` | Add `is_rag` |
| Migration | `alembic/versions/005_add_filtration_fields.py` | New migration with upgrade + downgrade |
| Schema | `app/schemas/interaction.py` | Update filter params and response schemas |
| Repo  | `app/infra/db/repositories/interaction.py` | Add filter logic in `get_list` + `get_total_count` |
| Service | `app/services/interaction.py` | Add new params to `list_interactions` |
| Route | `app/api/interactions.py` | Add new query params |
| Tests | `tests/test_interactions.py` | New tests for filters and response fields |

## Commands to Run
- `ruff check .`
- `mypy .`
- `pytest`
- Alembic migration check (structural, not full DB)

## Risks / Rollback
- Migration adds nullable + server_default columns → safe for existing data.
- Downgrade drops columns and enum type → reversible.
- `LanguageType` enum creation is PG-specific; downgrade must drop the type.
