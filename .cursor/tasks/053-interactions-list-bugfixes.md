# Task 053: Interactions List Bugfixes (AIPL-384)

**Jira**: https://spaceneobank.atlassian.net/browse/AIPL-384

Three bugs in the interactions list / filter-options endpoints that need to be fixed together.

---

## Bug 1: Default ordering should use `created_at` instead of `start_time`

### Problem

The interactions list (`get_list`) and export (`get_for_export`) endpoints order results by `model.start_time.desc()`. The desired default ordering is `model.created_at.desc()`.

`start_time` is a nullable external timestamp (set by the caller at interaction creation time) and may not reflect the order in which records appeared in the system. `created_at` is a server-generated `now()` timestamp and is always populated.

### Affected Code

| File | Line(s) | Current Code |
|------|---------|--------------|
| `app/infra/db/repositories/interaction.py` | 392 | `.order_by(model.start_time.desc())` |
| `app/infra/db/repositories/interaction.py` | 758 | `.order_by(model.start_time.desc())` |

### Fix

Change both `.order_by(model.start_time.desc())` to `.order_by(model.created_at.desc())`.

### Considerations

- `created_at` has `server_default=func.now()` and is `nullable=False`, so ordering is always deterministic.
- Check whether an index on `created_at` exists or is needed. Currently there is `ix_interaction_project_start` on `(project_id, start_time)`. A new index on `(project_id, created_at)` may be needed for performance.
- Verify that existing tests that assert ordering are updated to reflect `created_at` ordering.

---

## Bug 2: Empty result when `start_date == end_date` (date-precision filter)

### Problem

When the frontend sends `start_date=2026-03-24T00:00:00` and `end_date=2026-03-24T00:00:00` (same date), the filter produces:

```sql
WHERE start_time >= '2026-03-24 00:00:00'
  AND start_time <= '2026-03-24 00:00:00'
```

This matches **only** interactions with `start_time` exactly at midnight, returning an empty result for any interactions that occurred later in the day.

The datetime values are accurate to the date level from the UI perspective — when start equals end, the intent is "all interactions on that day".

### Affected Code

| File | Line(s) | Current Code |
|------|---------|--------------|
| `app/infra/db/repositories/interaction.py` | 184–186 | `model.start_time >= start_date` / `model.start_time <= end_date` |

### Fix

Change the `end_date` comparison to be **exclusive of the next day** instead of inclusive of the exact timestamp:

```python
if end_date is not None:
    from datetime import timedelta
    end_of_range = end_date + timedelta(days=1)
    query = query.where(model.start_time < end_of_range)
```

Alternatively, handle this in the service/API layer by adjusting `end_date` to `end_date.replace(hour=23, minute=59, second=59, microsecond=999999)` before passing to the repository. The `< end_date + 1 day` approach is cleaner and avoids microsecond boundary issues.

### Considerations

- The `start_date`/`end_date` parameters are typed as `datetime | None` in the schema, API, service, and repository layers. The fix should work regardless of whether a bare date (midnight) or a specific time is passed.
- If the caller sends a precise `end_date` with time (e.g., `2026-03-24T15:30:00`), the `+ timedelta(days=1)` approach would extend the range by a full day past that time. Need to decide: should the fix only apply when `end_date` has time `00:00:00` (i.e., date-only), or always? Recommendation: always use `<` with `+ 1 day` for the end bound — this is the standard half-open interval `[start_date, end_date + 1 day)` and matches the UI "to date" semantics.
- This is a **behavioral change** for callers that pass precise datetime values with non-zero time components. Evaluate whether any caller relies on the current `<=` behavior for precise datetimes. Currently the apiserver sends `datetime` objects parsed from ISO strings, so the `+ 1 day` approach should be safe.
- Update the OpenAPI description and schema field description for `end_date` to clarify the inclusive-date semantics.

---

## Bug 3: `InvalidRequestError: no FROM clauses due to auto-correlation` in filter-options with QC score filters

### Problem

Request:
```
GET /interactions/filter-options?project_id=...&tts_score=3&tts_score=2&script_score=2&is_empty=false
```

Error:
```
sqlalchemy.exc.InvalidRequestError: Select statement '<...>' returned no FROM clauses
due to auto-correlation; specify correlate(<tables>) to control correlation manually
```

### Root Cause

In `_apply_common_filters` (line 265–279), when QC score filters (`tts_score`, `asr_score`, `script_score`, `ai_score`, `reviewer_id`) are active, an `exists()` subquery is built:

```python
qc_model = self._get_quality_control_model()
conditions = [qc_model.interaction_id == model.id, ...]
query = query.where(exists().where(*conditions))
```

This `exists()` has **no `.correlate(model)`** call.

For normal `get_list`/`get_total_count` callers this works fine because `qc_model` is not in the outer query's FROM — SQLAlchemy only auto-correlates `model` (interaction) away, leaving `qc_model` in the subquery's FROM.

However, inside `get_filter_options`, the following task functions **already have `qc_model` in the outer FROM**:

1. **`_qc_range_task`** (lines 592–608): `select(...).select_from(qc_model).join(interaction_model, ...)`
2. **`_reviewer_task`** (lines 612–623): `select(...).select_from(qc_model).join(interaction_model, ...)`

When `_apply_common_filters` is called on these queries with QC score filters active, the `exists()` subquery references both `qc_model` and `interaction_model` — both of which are already in the outer FROM. SQLAlchemy auto-correlates **both** tables out of the subquery, leaving zero FROM clauses.

The fix for `channel_name`, `feedback`, and `message_content_search` (task 050) already added `.correlate(model)` to their `exists()` calls, but the QC score `exists()` was missed.

### Fix

Add `.correlate(model)` to the QC score `exists()` subquery at line 279:

```python
# Before
query = query.where(exists().where(*conditions))

# After
query = query.where(exists().where(*conditions).correlate(model))
```

### Considerations

- `.correlate(model)` tells SQLAlchemy to only correlate the outer interaction model, keeping `qc_model` in the subquery's FROM. For `get_list`/`get_total_count` callers this is a no-op (the behavior is identical to auto-correlation when only `model` is in the outer FROM).
- **Low risk**: This is the same pattern already used for `channel_name`, `feedback`, and `message_content_search` exists subqueries.
- No DB changes, no migrations. Rollback: `git revert`.

---

## Files to Change

| File | Changes |
|------|---------|
| `app/infra/db/repositories/interaction.py` | 1. Change `order_by(model.start_time.desc())` → `order_by(model.created_at.desc())` in `get_list` (line 392) and `get_for_export` (line 758). |
| `app/infra/db/repositories/interaction.py` | 2. Change `model.start_time <= end_date` → `model.start_time < end_date + timedelta(days=1)` (line 186). |
| `app/infra/db/repositories/interaction.py` | 3. Add `.correlate(model)` to QC score `exists()` (line 279). |
| `app/schemas/interaction.py` | Update `end_date` field description to clarify inclusive-date semantics. |
| `tests/test_interactions.py` | Add/update tests for all three fixes. |

## Test Plan

### Bug 1 — Ordering
- **Positive**: Create interactions with different `created_at` timestamps; verify list is ordered by `created_at` desc.
- **Edge case**: Interactions with same `created_at` — verify stable sort.
- **Regression**: Existing ordering tests updated for new column.

### Bug 2 — Date range
- **Positive**: `start_date == end_date` (same day) returns interactions created during that day.
- **Positive**: `start_date < end_date` (multi-day range) returns expected interactions.
- **Edge case**: Interaction with `start_time` at exactly midnight — included in both `start_date` and `end_date` matching that day.
- **Edge case**: Interaction with `start_time` at `23:59:59.999999` — included when `end_date` is that day.
- **Negative**: Interaction outside the date range is excluded.

### Bug 3 — QC auto-correlation
- **Positive**: `get_filter_options` with `tts_score` filter returns valid results without error.
- **Positive**: `get_filter_options` with `script_score` filter returns valid results.
- **Positive**: `get_filter_options` with multiple QC filters (`tts_score` + `script_score`) works.
- **Regression**: `get_list` and `get_total_count` with QC filters still work correctly.
- **Regression**: `get_filter_options` without QC filters still works.

## Verification

- [ ] `ruff format --check .`
- [ ] `ruff check .`
- [ ] `mypy .`
- [ ] `pytest` — all existing + new tests pass
- [ ] Manual test: `GET /interactions?...` returns correctly ordered results
- [ ] Manual test: `GET /interactions?start_date=X&end_date=X` returns interactions for that day
- [ ] Manual test: `GET /interactions/filter-options?tts_score=3&...` returns 200

## Risks / Rollback

- **Bug 1**: Low risk. Ordering change is cosmetic. If `created_at` index is missing, may need migration to add one.
- **Bug 2**: Medium risk. Behavioral change for `end_date` semantics. All known callers use date-level precision, so `< end_date + 1 day` is correct. Callers using precise datetime `end_date` will see a wider range than before.
- **Bug 3**: Low risk. `.correlate(model)` is a no-op for existing callers except filter-options QC tasks.
- **Rollback**: `git revert` — no DB changes, no migrations.
