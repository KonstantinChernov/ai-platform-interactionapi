# Plan 028 – Align Interaction Response with Figma Design

## Scope & Assumptions
- Align `InteractionShortResponse` (list) and `InteractionDetailResponse` (detail) with Figma design fields.
- No DB schema changes. Data already exists in `interaction` and `interaction_quality_control` tables.
- New structured fields are ADDED alongside existing flat fields to preserve backward compatibility.
- For list endpoint, the first quality_control record (if any) supplies `score` and `annotator_id`.

## Files to Change
1. `app/schemas/interaction.py` – add `DurationInfo`, `ScoreInfo` schemas; update `InteractionShortResponse` and `InteractionBaseDetailResponse`
2. `app/services/interaction.py` – add `_to_short_response` method; update `_to_detail_response` to include new fields
3. `app/infra/db/repositories/interaction.py` – add `selectinload(quality_controls)` to `get_list` query
4. `tests/test_interactions.py` – add/update tests for new fields (positive, negative, corner cases)

## New Schemas
- `DurationInfo`: `phrase_count: int`, `duration_seconds: int | None`
- `ScoreInfo`: `tts: float | None`, `asr: float | None`, `script: float | None`

## New Fields on InteractionShortResponse
- `aiph_scenario_path: str | None` (Scenario Name)
- `hangup_reason: str | None` (Hang Up By)
- `duration_info: DurationInfo` (combined Duration)
- `score: ScoreInfo | None` (nullable – from first QC record)
- `annotator_id: UUID | None` (nullable – from first QC record's reviewer_id)

## New Fields on InteractionBaseDetailResponse
- `duration_info: DurationInfo` (combined Duration)
- `score: ScoreInfo | None` (nullable – from first QC record)
- `annotator_id: UUID | None` (nullable – from first QC record's reviewer_id)

## Commands to Run
- `ruff format --check .`
- `ruff check .`
- `mypy .`
- `pytest`

## Risks / Rollback
- Adding fields is backward-compatible (additive change).
- Eager-loading quality_controls on list may have minor performance impact on large datasets; acceptable since data is small per interaction.
- Rollback: revert branch.
