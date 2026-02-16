# Plan 014 - Add dialog_length field to interaction table

## Scope & Assumptions

- Add `dialog_length` (integer, default 0) to the `interaction` table.
- Expose the field via GET /interactions/{id} and list endpoint for consistency.
- Follow SQLAlchemy 2.x style and ADR-0003 validation policy.
- Data model (data-model.md) does not yet include `dialog_length`; this is an extension.

## Files to Change

### Modified
1. `app/infra/db/models/interaction.py` - Add `dialog_length` column (Integer, default 0)
2. `app/schemas/interaction.py` - Add `dialog_length` to `InteractionShortResponse` and `InteractionBaseDetailResponse`
3. `app/services/interaction.py` - Add `dialog_length` to `_to_detail_response` mapping

### New
1. `alembic/versions/004_add_interaction_dialog_length.py` - Migration with upgrade/downgrade

## Commands to Run

```bash
ruff check .
mypy .
pytest
alembic upgrade head
alembic downgrade -1  # verify downgrade
alembic upgrade head  # restore
```

## Risks / Rollback

- Low risk: additive column with default, non-breaking for existing rows.
- Rollback: `alembic downgrade -1` removes the column.

## Jira

https://spaceneobank.atlassian.net/browse/AIPL-153
