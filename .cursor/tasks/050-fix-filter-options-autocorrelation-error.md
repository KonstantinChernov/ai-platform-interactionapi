Task 050 — Fix SQLAlchemy auto-correlation error in filter-options with message_content_search

## 1. Goal

Fix `InvalidRequestError: Select statement returned no FROM clauses due to auto-correlation`
that occurs when calling `/filter-options` with `message_content_search` parameter set.

## 2. Root Cause

In `_feedback_task` inside `get_filter_options`, two queries are built and combined with `union()`:

- `interaction_q` — selects from `interaction_model`
- `message_q` — selects from `message_model`, joined with `interaction_model`

Both queries have `_apply_common_filters` applied to them.

When `message_content_search` is provided, `_apply_common_filters` adds an
`exists().where(message_model.interaction_id == model.id, ...)` subquery.

For `interaction_q` this works fine — `message_model` is not in the outer FROM,
so SQLAlchemy keeps it in the `EXISTS` subquery.

For `message_q`, `message_model` is already in the outer FROM (via `select_from`).
SQLAlchemy's **auto-correlation** detects that both `message_model` and
`interaction_model` appear in both the outer query and the `EXISTS` subquery,
and removes them both from the subquery's FROM — leaving zero FROM clauses.

The same issue could theoretically affect the `feedback` filter (lines 229–239)
and the `channel_name` filter (lines 217–224), which also use `exists()` subqueries
inside `_apply_common_filters`.

## 3. Fix

Add `.correlate(model)` to all `exists()` subqueries in `_apply_common_filters`.
This tells SQLAlchemy to only correlate the outer interaction model (the `model`
parameter), and NOT auto-correlate any other tables (like `message_model` or
`channel_model`) that might also appear in the outer query.

### 3.1 `message_content_search` filter (lines 241–249)

```python
# Before
query = query.where(
    exists().where(
        message_model.interaction_id == model.id,
        message_model.content.ilike(f"%{escaped_search}%"),
    )
)

# After
query = query.where(
    exists().where(
        message_model.interaction_id == model.id,
        message_model.content.ilike(f"%{escaped_search}%"),
    ).correlate(model)
)
```

### 3.2 `feedback` filter (lines 229–239)

```python
# Before
query = query.where(
    or_(
        model.feedback.in_(feedback),
        exists().where(
            message_model.interaction_id == model.id,
            message_model.feedback.in_(feedback),
        ),
    )
)

# After
query = query.where(
    or_(
        model.feedback.in_(feedback),
        exists().where(
            message_model.interaction_id == model.id,
            message_model.feedback.in_(feedback),
        ).correlate(model),
    )
)
```

### 3.3 `channel_name` filter (lines 217–224)

```python
# Before
query = query.where(
    exists().where(
        channel_model.id == model.channel_id,
        channel_model.name.in_(channel_name),
    )
)

# After
query = query.where(
    exists().where(
        channel_model.id == model.channel_id,
        channel_model.name.in_(channel_name),
    ).correlate(model)
)
```

## 4. Files to Change

| File | Change summary |
|------|----------------|
| `app/infra/db/repositories/interaction.py` | Add `.correlate(model)` to all three `exists()` calls in `_apply_common_filters`. |
| `tests/` | Add tests covering `get_filter_options` with `message_content_search`, `feedback`, and `channel_name` filters active — verifying no auto-correlation error and correct results. |

## 5. Test Plan

### Positive cases
- Call `get_filter_options` with `message_content_search="hello"` — returns valid filter options without error.
- Call `get_filter_options` with `feedback=["positive"]` — returns valid filter options without error.
- Call `get_filter_options` with `channel_name=["web"]` — returns valid filter options without error.
- Call `get_filter_options` with all three filters combined — returns valid filter options without error.

### Negative / edge cases
- Call `get_filter_options` with `message_content_search` that matches no messages — empty/valid response, no error.
- Verify that `list_interactions` still works correctly with all three filters (regression).

### Regression
- All existing tests must continue to pass — the `.correlate(model)` is a no-op when `message_model`/`channel_model` are not in the outer FROM (which covers all callers except `_feedback_task`).

## 6. Verification

- [ ] `ruff format --check .`
- [ ] `ruff check .`
- [ ] `mypy .`
- [ ] `pytest` — all existing + new tests pass
- [ ] Manual test: `GET /filter-options?message_content_search=...` returns 200

## 7. Risks / Rollback

- **Low risk**: `.correlate(model)` is the explicit version of what SQLAlchemy already
  does implicitly when only `model` is in the outer FROM. Adding it is a no-op for
  all existing callers except `_feedback_task` where it fixes the bug.
- **Rollback**: `git revert` — no DB changes, no migrations.
