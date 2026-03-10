# Plan 034 — Convert metadata response to snake_case

## Scope & Assumptions
- All JSONB metadata dictionary keys in API responses must be recursively converted to snake_case at the Pydantic serialization layer.
- Affects only response schemas — no DB, migration, or write-path changes.
- Conversion covers camelCase, PascalCase, and consecutive-uppercase patterns (e.g. `HTMLParser` → `html_parser`).
- `None`, empty dicts, and non-string keys are handled gracefully.

## Files to change
| File | Change |
|---|---|
| `app/utils/case_convert.py` | **New** — reusable `to_snake_case(key)` and `convert_keys_to_snake_case(data)` functions |
| `app/schemas/interaction.py` | Add `field_validator` on 7 metadata fields across 5 models |
| `tests/test_case_convert.py` | **New** — unit tests for the utility |
| `tests/test_interactions.py` | Add tests for Pydantic model validation confirming key conversion |

## Affected schema fields
1. `InteractionBaseDetailResponse.meta_data` (Any)
2. `InteractionBaseDetailResponse.metric_steps` (Any)
3. `InteractionBaseDetailResponse.events` (Any)
4. `MessageResponse.meta_data` (dict | list[dict] | None)
5. `DeltamMetaResponse.meta_data` (dict | None)
6. `RasaMetaResponse.rasa_steps` (dict | None)
7. `QualityControlResponse.missing_tts_variables` (dict | None)

## Implementation approach
1. Create `app/utils/case_convert.py` with:
   - `to_snake_case(key: str) -> str` using regex to handle camelCase, PascalCase, consecutive uppercase.
   - `convert_keys_to_snake_case(data: Any) -> Any` recursive function for dicts, lists, and passthrough for primitives/None.
2. In each affected Pydantic model, add a `@field_validator` (mode="before") that calls `convert_keys_to_snake_case`.
3. Write comprehensive tests per task deliverables.

## Commands to run
- `ruff format --check .`
- `ruff check .`
- `mypy .`
- `pytest`

## Risks / Rollback
- Risk: downstream consumers relying on camelCase keys in metadata will break.  
  Mitigation: this is the intended behavior per task requirements.
- Rollback: revert the commit (no migration involved).
