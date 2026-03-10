Task 034 - Interactions API: convert metadata response to snake_case

1. Goal
Ensure all keys in "metadata" JSONB response fields are always converted to snake_case at the Pydantic model level, so that API consumers receive a consistent naming convention regardless of the key format stored in the database.

Currently, JSONB fields like `meta_data`, `metric_steps`, `events`, and `rasa_steps` are returned as-is from the database, which may contain keys in camelCase, PascalCase, or mixed formats. This task adds a Pydantic validator (or model_validator / field_validator) that recursively converts all dictionary keys in these fields to snake_case before serialization.

2. Scope
- Create a reusable utility function (e.g. in `app/schemas/utils.py` or `app/utils/case_convert.py`) that recursively converts all keys in a dict (or list of dicts) to snake_case.
- Apply key conversion via Pydantic field validators on the following response schema fields:
  - `InteractionBaseDetailResponse.meta_data` (dict[str, Any] | None — line 280 of interaction.py)
  - `InteractionBaseDetailResponse.metric_steps` (Any — line 281)
  - `InteractionBaseDetailResponse.events` (Any — line 282)
  - `MessageResponse.meta_data` (dict[str, Any] | list[dict[str, Any]] | None — line 137)
  - `DeltamMetaResponse.meta_data` (dict[str, Any] | None — line 214)
  - `RasaMetaResponse.rasa_steps` (dict[str, Any] | None — line 187)
  - `QualityControlResponse.missing_tts_variables` (dict[str, Any] | None — line 160)
- Update OpenAPI examples/docs if they reference metadata key formats.
- Add unit tests for the snake_case conversion utility and validator behavior.
- No DB migrations required — this is a serialization-only change.

3. Requirements
- The snake_case conversion must be recursive: nested dictionaries and lists of dictionaries must also have their keys converted.
- Conversion rules:
  - camelCase → snake_case (e.g. `phoneNumber` → `phone_number`)
  - PascalCase → snake_case (e.g. `PhoneNumber` → `phone_number`)
  - Already snake_case keys must be left unchanged.
  - Keys with consecutive uppercase letters should be handled correctly (e.g. `HTMLParser` → `html_parser`, `getHTTPResponse` → `get_http_response`).
  - Non-string keys (if any) should be left unchanged.
- The conversion must only apply to response serialization (output). It must NOT affect how data is read from or written to the database.
- The validator must handle None values gracefully (return None, not error).
- The validator must handle both `dict` and `list[dict]` shapes (as used in `MessageResponse.meta_data`).
- Performance: the conversion should be efficient for typical metadata sizes (up to ~100 keys, nesting depth ~3-4 levels).
- The change must not break any existing API contract fields (only the internal keys of the JSONB metadata dictionaries are transformed).

4. Deliverables
- New utility module with the recursive snake_case key conversion function.
- Updated Pydantic schemas in `app/schemas/interaction.py` with field validators on affected metadata fields.
- Unit tests for the snake_case utility covering:
  - camelCase → snake_case conversion
  - PascalCase → snake_case conversion
  - Already snake_case keys (no-op)
  - Consecutive uppercase (e.g. `HTMLParser`, `getHTTPResponse`)
  - Nested dicts (recursive conversion)
  - Lists of dicts
  - Mixed lists (dicts and non-dict items)
  - None input → None output
  - Empty dict → empty dict
  - Non-string keys left unchanged
- Tests for the Pydantic model validation confirming metadata keys are converted on model instantiation.
- Plan saved to `.cursor/plans/034-convert-metadata-to-snake-case.md` before implementation.

5. Verification
- `ruff format --check .` passes
- `ruff check .` passes
- `mypy .` passes
- `pytest` passes, including new/updated tests for the snake_case conversion logic.
- Manual testing confirms:
  - Metadata fields in API responses have all keys in snake_case.
  - Nested metadata keys are also converted.
  - None metadata fields are returned as null (not error).
  - Non-metadata response fields are unaffected.
