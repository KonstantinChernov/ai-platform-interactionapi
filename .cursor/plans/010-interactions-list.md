# Plan 010: Update Interaction API — Unified /interactions endpoints

## Scope & Assumptions

- **Goal:** Remove `/rasa` and `/llm` endpoints; consolidate into `/interactions` and `/interactions/{id}`.
- **Scope:** Single list and single detail endpoint for all interactions, with filters from both old endpoints.
- **Assumptions:**
  - Project determines dialog_type and crm; metas are loaded conditionally.
  - List returns interactions from any project; filters include project_id, dialog_type (optional) for narrowing.
  - Detail loads only necessary metas based on project.dialog_type and project.crm.

## Files to Change

| File | Change |
|------|--------|
| `app/api/interactions.py` | Replace 4 routes with 2: `GET /interactions`, `GET /interactions/{id}` |
| `app/services/interaction.py` | Add `list_interactions`, `get_interaction`; remove `list_rasa_interactions`, `list_llm_interactions`, `get_rasa_interaction`, `get_llm_interaction`; update `InteractionNotFoundError` |
| `app/infra/db/repositories/interaction.py` | Add optional dialog_type filter; conditional meta loading in `get_by_id_with_details` by project.dialog_type and project.crm |
| `app/schemas/interaction.py` | Add unified `InteractionDetailResponse` with optional rasa_meta, llm_meta; deprecate/remove Rasa/Llm-specific detail schemas or keep as aliases |

## API Contract

### List: `GET /interactions`

**Query params:**
- `offset`, `limit` (pagination)
- `project_id` — filter by project
- `dialog_type` — optional RASA | LLM
- `channel_id`, `start_date`, `end_date`, `phone_number`, `status`, `source`, `result_call`
- `is_autoban`, `is_autocensor` (only when dialog_type=LLM or when filtering LLM interactions)

**Response:** `InteractionListResponse` (unchanged)

### Detail: `GET /interactions/{id}`

**Response:** `InteractionDetailResponse` — base + optional:
- `rasa_meta` (when project.dialog_type == RASA)
- `llm_meta` (when project.dialog_type == LLM)
- `deltam_meta` (when project.crm == DELTAM)
- `genesys_meta` (when project.crm == GENESYS)

## Repository: Conditional Meta Loading

- For `get_by_id_with_details`: load interaction + project first; then load only:
  - `rasa_meta` if project.dialog_type == RASA
  - `llm_meta` if project.dialog_type == LLM
  - `deltam_meta` if project.crm == DELTAM
  - `genesys_meta` if project.crm == GENESYS

## OpenAPI / Swagger

- Add 400/401 error model to responses per task requirement.
- Update request/response schemas.

## Commands to Run

```bash
ruff check .
mypy .
pytest
```

## Risks / Rollback

- Breaking change for clients using `/interactions/rasa` and `/interactions/llm`; they must migrate to `/interactions` and `/interactions/{id}`.
- No DB migrations required.
