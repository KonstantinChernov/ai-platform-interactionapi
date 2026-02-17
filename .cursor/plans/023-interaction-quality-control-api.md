# Plan 023 – Interaction Quality Control CRUD Endpoints

**Jira:** AIPL-132
**Branch:** `feat/023-quality-control-endpoints`

## Scope & Assumptions

- The `interaction_quality_control` table already exists (migration 001). No new Alembic migration needed.
- The `InteractionQualityControl` ORM model and `QualityControlResponse` schema already exist.
- Current `Interaction.quality_control` is a one-to-one relationship (`uselist=False`), but the data model has no UNIQUE constraint on `interaction_id` → supports one-to-many. We update the relationship to `uselist=True` (renamed to `quality_controls`).
- The `InteractionDetailResponse.quality_control` field becomes `quality_controls: list[QualityControlResponse]`.

## Files to Change

| File | Action |
|------|--------|
| `app/schemas/quality_control.py` | **NEW** – Create/update request schemas |
| `app/schemas/interaction.py` | Update `InteractionBaseDetailResponse.quality_control` → `quality_controls: list[QualityControlResponse]` |
| `app/infra/db/models/interaction.py` | Rename relationship `quality_control` → `quality_controls`, set `uselist=True` (list) |
| `app/infra/db/models/quality_control.py` | Update `back_populates` to `"quality_controls"` |
| `app/infra/db/repositories/interaction.py` | Change `joinedload(model.quality_control)` → `selectinload(model.quality_controls)` |
| `app/infra/db/repositories/quality_control.py` | **NEW** – CRUD repository for QC records |
| `app/services/interaction.py` | Update `_to_detail_response` to map list of quality_controls |
| `app/services/quality_control.py` | **NEW** – Service layer for QC CRUD |
| `app/api/quality_control.py` | **NEW** – POST/PUT/DELETE endpoints |
| `app/api/router.py` | Register QC router |
| `tests/test_quality_control.py` | **NEW** – Tests for QC CRUD endpoints |
| `tests/test_interactions.py` | Update fixtures for `quality_controls` list |

## Commands to Run

- `ruff format --check .`
- `ruff check .`
- `mypy .`
- `pytest -v`

## API Endpoints

- `POST /interactions/{interaction_id}/quality-control` – Create QC record
- `PUT /interactions/{interaction_id}/quality-control/{qc_id}` – Update QC record
- `DELETE /interactions/{interaction_id}/quality-control/{qc_id}` – Delete QC record
- `GET /interactions/{id}` (existing) – Updated to include `quality_controls` list

## Risks / Rollback

- Renaming `quality_control` → `quality_controls` in the response is a **breaking API change** for existing consumers. This is intentional per the task requirements.
- No DB migration needed; rollback is code-only (revert the branch).
