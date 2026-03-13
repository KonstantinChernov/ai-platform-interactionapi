Task 039 – Add `phone_number` to interaction list filter options

Jira Ticket: TBD

## Goal

Add `phone_number` to the filter options returned by `GET /interactions` so the frontend can populate a phone number filter dropdown.

## Context

The frontend team reported that `phone_number` is missing from the `filter` dict in the interaction list response. Task 038 excluded it as a "free-text/unbounded" filter, but the frontend needs it as a multi-select filter showing available phone numbers.

**Reproduction:**
```
GET /interactions?limit=1
→ filter keys: [status, source, result_call, language, aiph_scenario_path,
                 hangup_reason, channel_id, start_date, dialog_length,
                 duration, tts_score, asr_score, script_score, ai_score,
                 reviewer_id]
→ NO phone_number key
```

## Other reported issues (out of scope)

- **`result_call[]` / score `[]` bracket syntax**: Frontend sends array params with JS bracket notation (`result_call[]=val`). FastAPI expects `result_call=val`. Frontend team will switch to the non-bracket format.
- **`message_content_search`**: Backend works correctly. Frontend team to confirm integration on their side.

## Fix

Add `phone_number` to the `multi_select_interaction_fields` list in `InteractionRepository.get_filter_options()`.

### Files to change

| File | Change |
|---|---|
| `app/infra/db/repositories/interaction.py` | Add `("phone_number", interaction_model.phone_number)` to `multi_select_interaction_fields` in `get_filter_options()` |

### Tests

- Verify `phone_number` key appears in the filter options response.
- Verify it contains distinct non-null phone number values.
- Verify it is scoped by `project_id` when provided.
- Verify empty result when no interactions have phone numbers.

## Verification

- `ruff format --check .` passes
- `ruff check .` passes
- `mypy .` passes
- `pytest` passes (all existing + new tests green)
- Manual: `phone_number` key present in `GET /interactions` filter options response
