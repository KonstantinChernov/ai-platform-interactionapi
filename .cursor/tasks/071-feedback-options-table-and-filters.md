# Task 071: `feedback_options` table + code-based `feedback` filter and `feedback_other`

**Jira**: [AIPL-510](https://spaceneobank.atlassian.net/browse/AIPL-510)

## Context

The client uses localized strings for chat feedback (Russian and Uzbek), keyed by stable i18n keys such as `chat.feedback_bottom_sheet.variants.normal.1`. Today, `feedback` filtering compares stored values (on `interaction` / `message`) against query strings; QC needs a **stable code** (e.g. `normal.1`, `voice.1`) and a single source of truth for the human-readable labels in both languages.

Predefined variants (same logical options in RU and UZ):

| Code (suffix) | Russian (`ru`) | Uzbek (`uz`) |
|---------------|----------------|--------------|
| `normal.1` | Ответ не по теме | Mavzuga aloqador bo'lmagan javob |
| `normal.2` | Непонятный ответ | Tushunarsiz javob |
| `normal.3` | Неверная информация | Noto'g'ri ma'lumot |
| `normal.4` | Не работает ссылка | Havola ishlamayapti |
| `voice.1` | Голос, как у робота | Ovoz robotnikidek |
| `voice.2` | Неправильная интонация | Noto'g'ri intonatsiya |
| `voice.3` | Неверное произношение | Noto'g'ri talaffuz |

Full i18n keys on the client follow the pattern `chat.feedback_bottom_sheet.variants.<code>` where `<code>` is e.g. `normal.1` (namespace `normal` / `voice` + index).

## Goal

1. Introduce a dedicated table **`feedback_options`** with:
   - **`code`**: stable identifier, e.g. `normal.1`, `voice.1` (matches the variant part used for API filtering).
   - **`ru`**: Russian label (as in the table above).
   - **`uz`**: Uzbek label (as in the table above).

2. Extend **`GET /interactions`** and the **dialogs export** endpoint (and any other endpoint that supports the `feedback` filter) with:
   - **`feedback`**: accept **codes** (multi-value, same style as today’s list filters), not raw localized strings. When one or more codes are provided, the SQL result must include rows where the stored feedback text matches **either** the `ru` **or** the `uz` value for each selected code (OR within the set of translations for the chosen codes — align with existing `feedback` OR semantics across interaction vs message).
   - **`feedback_other`**: boolean query parameter, **`false` by default**. When **`true`**, include interactions that are **outside** the predefined set (i.e. feedback value is not equal to any `ru` or `uz` in `feedback_options`). When **`false`**, do not apply this constraint by itself.
   - **Parity**: **`feedback`** and **`feedback_other`** must be implemented **once** in shared repository logic (e.g. `_apply_common_filters` / `get_for_export`) so **export applies the same SQL semantics as the list** — same query params, same defaults, same combination rule (see task 041 pattern for `channel_name` / `tools_used` / `feedback`).

3. **Combination rule**: If both **`feedback`** (codes) and **`feedback_other`** are provided, **combine** the filters (typically: `(matches selected codes) AND (other semantics)` or document the exact boolean if product prefers OR — default expectation: **AND**, i.e. narrow to rows that satisfy both; confirm with product if ambiguous).

4. Seed/migrate **`feedback_options`** with the seven rows above (idempotent seed or migration data).

5. **`GET /interactions/filter-options`**: the **`feedback`** field in the JSON body must include the **contents of `feedback_options`** — each predefined option as **`code`**, **`ru`**, **`uz`** (same rows as the table). The UI uses this to show labels per locale while sending **`code`** values in the `feedback` list filter. If the current **`feedback`** filter-options value is a flat list of distinct strings from data, replace or extend the contract so predefined options come from this table (document the final shape in OpenAPI; breaking change is acceptable if FE is updated in lockstep).

## Scope

- **In scope**: Alembic migration for `feedback_options`; repository/service filter logic for **`GET /interactions`** and **export** (propagate **`feedback`** + **`feedback_other`** through router → service → `get_for_export` / shared filters); **`get_filter_options`** so **`GET /interactions/filter-options`** exposes **`feedback_options`** under **`feedback`**; OpenAPI and `InteractionFilterParamsFull` (or equivalent); tests including **export vs list filter parity** (positive/negative, combined `feedback` + `feedback_other`, unknown code, **filter-options `feedback` payload**).
- **Out of scope unless required**: Changing how feedback is **stored** on write paths (still free text per locale); only filtering and reference data unless the task explicitly requires normalizing stored values.

## Acceptance criteria

1. Table **`feedback_options`** exists with columns **`code`**, **`ru`**, **`uz`** (appropriate PK/unique on `code`).
2. All seven predefined options are present after migration/seed.
3. **`feedback`** query parameter filters by **code(s)**; SQL matches stored `interaction.feedback` / `message.feedback` against **either** `ru` or `uz` for the chosen code(s), consistent with existing interaction-vs-message union semantics from task 041.
4. **`feedback_other`** defaults to **`false`**; when **`true`**, rows whose feedback (at the same layers as the `feedback` filter) is **not** any predefined `ru`/`uz` are included; semantics when **`feedback`** is empty vs non-empty are documented in tests.
5. When **`feedback`** and **`feedback_other`** are both set, behavior matches the agreed combined rule (document in tests).
6. **Export parity**: dialogs export accepts the same **`feedback`** and **`feedback_other`** query parameters and returns the **same row set** as **`GET /interactions`** for identical params and sorting scope — verified by tests (or shared helper assertions).
7. OpenAPI and integration tests updated; no JSONB search hacks; indexes if new joins/filters need them (follow ADR/db rules).
8. **`GET /interactions/filter-options`**: response **`feedback`** reflects **`feedback_options`** (all rows with **`code`**, **`ru`**, **`uz`**); covered by tests and OpenAPI examples.

## Affected areas (expected)

- `alembic/versions/` — new migration + seed data for `feedback_options`.
- `app/infra/db/models/` — new model for `feedback_options` if using ORM.
- `app/infra/db/repositories/interaction.py` — `_apply_common_filters`; **`get_filter_options`** (or equivalent) loads **`feedback`** from **`feedback_options`**.
- `app/schemas/interaction.py` — `feedback_other: bool = False`, `feedback` documented as codes; **filter-options response schema** for structured **`feedback`**.
- `app/api/interactions.py` (filter-options + list), `app/api/export.py` — **`feedback`** + **`feedback_other`** query params on export (mirror list); OpenAPI for filter-options **`feedback`** shape and export query schema.
- `app/services/export.py` — forward new params to repository **`get_for_export`** (same as task 041).
- `tests/` — repository or API tests for codes, both locales, `feedback_other`, combination, **filter-options `feedback`** contents, and **export vs list** for the same filters.

## Verification

- `ruff format --check .`, `ruff check .`, `mypy` (per repo), `pytest` (including export endpoint coverage for **`feedback`** / **`feedback_other`**).
- `alembic upgrade head` (and downgrade check when feasible).

## Risks / rollback

- **Data**: Stored feedback is free text; typos or partial matches won’t match — document behavior.
- **Rollback**: Downgrade migration drops `feedback_options`; feature flags not required if migration is backward-compatible for old clients (old clients might still send legacy string filters — clarify deprecation in OpenAPI if needed).
