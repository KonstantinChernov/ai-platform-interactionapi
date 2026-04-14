# Task 064: Sort interaction `messages` by `message_time` (parity with export)

**Jira**: [AIPL-505](https://spaceneobank.atlassian.net/browse/AIPL-505)

## Context

`GET /interactions/{id}` (and any code path that builds `InteractionDetailResponse.messages`) currently iterates `Interaction.messages` in **whatever order** SQLAlchemy returns from `selectinload` — the relationship has no `order_by`, so the JSON array can be **non-chronological** (wrong for reading a dialog).

Export already applies an explicit timeline order:

```python
sorted_messages = sorted(interaction.messages, key=lambda m: m.message_time)
```

See `app/services/export.py` (around the loop that writes XLSX rows).

## Goal

Ensure `messages` in interaction detail responses are ordered **the same way as export**: ascending by `message_time`.

### Tie-breaking (recommended)

If two rows share the same `message_time` (rare but possible), use a stable secondary key — e.g. **`id` ascending** — so order is deterministic and matches typical DB expectations.

## Scope

- **In scope**: Any response that includes the full `messages` list for a single interaction (at minimum `GET /interactions/{id}` / `_to_detail_response`).
- **Out of scope unless explicitly needed**: Changing list endpoints that do not embed full message bodies (confirm per endpoint before expanding scope).

## Implementation options (pick one)

1. **Relationship-level** (preferred for consistency): add `order_by` on `Interaction.messages` in `app/infra/db/models/interaction.py` so every eager load returns ordered children (align with `Message.message_time`; add `Message.id` as secondary sort if desired).
2. **Service-level**: before `_build_message_responses`, replace `i.messages` with `sorted(i.messages, key=lambda m: (m.message_time, m.id))` (or equivalent) so behavior matches export without touching the ORM mapping.

Do **not** duplicate export’s sort in multiple places if the relationship approach covers all callers.

## Affected areas (expected)

- `app/infra/db/models/interaction.py` — optional `order_by` on `messages` relationship; or
- `app/services/interaction.py` — `_to_detail_response` / `_build_message_responses` input ordering.
- Tests: extend or add coverage that `messages` array in detail response is ordered by `message_time` (and deterministic when times collide).

## Acceptance criteria

1. For a representative interaction with unsorted DB row order (or a test that mocks order), the API returns `messages` **sorted ascending by `message_time`** (same logical order as export).
2. Order is **stable** when `message_time` is equal (specify tie-break: `id` asc recommended).
3. Export behavior remains correct; if sorting moves to the relationship, export may rely on it or keep an explicit sort — document the chosen approach briefly in code or task completion notes.
4. No change to individual message fields or enrichment logic — **ordering only**.

## Verification

- `ruff format --check .`, `ruff check .`, `mypy` (per repo convention), `pytest` (including new/updated tests).
- Manual: `GET /interactions/{id}` — `messages[].message_time` should be non-decreasing when read top to bottom.

## Risks / notes

- **Duplicate rows** (e.g. same `aiph_message_id` twice) are a **data** concern; sorting does not remove duplicates — callers still see duplicate timeline entries if the DB has duplicate rows.
