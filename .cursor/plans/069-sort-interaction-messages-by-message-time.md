# Plan: Sort interaction messages by `message_time` (AIPL-505)

## Scope and assumptions

- `GET /interactions/{id}` builds `InteractionDetailResponse` from `Interaction.messages` loaded via `selectinload` in `InteractionRepository.get_by_id_with_details`. The relationship had no `order_by`, so message order was not guaranteed.
- Apply the task’s **preferred** approach: `order_by` on `Interaction.messages` (`message_time` ascending, `id` ascending for ties), matching export semantics and avoiding duplicate sort logic at the service layer.

## Files to change

- `app/infra/db/models/interaction.py` — import `Message`; add `order_by=(Message.message_time, Message.id)` on `messages` relationship; drop redundant `Message` from `TYPE_CHECKING` if unused.
- `app/services/export.py` — align explicit `sorted(...)` with `(message_time, id)` and a short comment that ORM loads are ordered consistently.
- `tests/test_interaction_messages_order.py` — new unit test: import all models (same pattern as `alembic/env.py`), assert `Interaction.messages` relationship defines the expected `order_by`.

## Commands to run

- `$(poetry env activate)` then: `ruff format --check .`, `ruff check .`, `mypy app tests`, `pytest` (focus new file first, then full suite).

## Risks / rollback

- **Risk:** Low — ordering only; no schema/API field changes.
- **Rollback:** Revert the relationship `order_by` (and export key / test) in one commit.
