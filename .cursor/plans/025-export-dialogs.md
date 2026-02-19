# Plan 025 – Export Dialog Data to XLSX

## Scope & Assumptions
- New `GET /interactions/export/dialogs` endpoint that generates an XLSX file with dialog data (interactions + messages).
- Reuses the same filter parameters as `GET /interactions` (project_id, channel_id, date range, phone_number, status, source, result_call, language, dialog_length, is_rag, is_transfered_to_operator, message_content_search, is_autoban, is_autocensor, dialog_type).
- No DB schema changes – data is read-only from existing `interaction`, `message`, and `interaction_quality_control` tables.
- New dependency: `openpyxl` for XLSX generation.
- Each row in the XLSX corresponds to one **message** within a matched interaction.

## XLSX Column Mapping
| Column | Source |
|---|---|
| timestamp | message.message_time |
| sender_id | USER/BOT → interaction.meta_data->>'user_id' (fallback: interaction.id); OPERATOR → message.meta_data operator_id field |
| dialog ID | interaction.id |
| sender | message.role (USER / BOT / OPERATOR) |
| pharse | message.content |
| Censor | empty |
| Suggest | message.meta_data items where type="suggestions", decoded data values |
| Link | message.meta_data items where type="links", decoded data as JSON |
| tool1..tool5 | message.meta_data items where type not in (suggestions, links), first 5, type value |
| tool1_responce..tool5_responce | corresponding data field |
| thougts | interaction_quality_control.ai_reasoning (first QC record, NULL if absent) |
| Feedback | message.rating |
| Feedback text | message.feedback |

## Files to Change / Create
1. **pyproject.toml** – add `openpyxl` dependency.
2. **app/schemas/export.py** – (new) Pydantic filter params for export endpoint.
3. **app/infra/db/repositories/interaction.py** – add `get_for_export()` method: loads interactions with messages + quality_controls, applies same filters as `get_list`, no pagination.
4. **app/services/export.py** – (new) `ExportService` with meta_data processing and XLSX generation logic.
5. **app/api/export.py** – (new) FastAPI route for `GET /interactions/export/dialogs`, returns `StreamingResponse` with XLSX.
6. **app/api/router.py** – register the export router.
7. **tests/test_export.py** – (new) unit tests covering:
   - meta_data extraction (Suggest, Link, tools)
   - sender_id resolution per role
   - XLSX generation correctness
   - filter parameter forwarding
   - HTTP endpoint returns 200 with correct content type
   - negative/corner cases (empty meta_data, >5 tools, unicode)

## Commands to Run
- `ruff format --check .`
- `ruff check .`
- `mypy .`
- `pytest`
- Docker rebuild + manual XLSX download test

## Risks / Rollback
- Large exports may be memory-intensive; future improvement could stream in chunks. For now, in-memory is acceptable.
- No DB migration required – rollback is simply reverting the code.
