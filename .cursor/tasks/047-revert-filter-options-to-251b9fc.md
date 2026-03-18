# Task 047: Revert code changes to commit 251b9fc

## Goal

Revert all **code and test** changes introduced after commit `251b9fc58364172f2357f08b4c23da18e10f76a2` ("Merge branch 'develop' into 'main'").

**Keep untouched** (do NOT revert):
- Alembic migrations (`alembic/versions/014_merge_filter_queries_add_index.py`, `alembic/versions/015_add_filter_partial_indexes.py`)
- Model file with indexes (`app/infra/db/models/interaction.py`)
- `.cursor/plans/*` and `.cursor/tasks/*`

## Commits to undo (newest → oldest)

| Hash | Message |
|------|---------|
| `25f1d32` | Merge branch 'feat/046-filter-options-perf-fix' into 'develop' |
| `c75fbb1` | fix(046): optimize get_filter_options with hardcoded enums, partial indexes, and skip-scan CTE |
| `f95ade5` | refactor filters v3 |
| `8988f94` | fix filters try 2 |
| `55f6d44` | Merge branch 'feat/045-remove-phone-number-from-filter-options' into 'develop' |
| `eba0a13` | feat(045): remove phone_number from filter options |
| `a82e810` | add remove phone from filter options task |
| `68f33cb` | add task for 044 |
| `083ab2f` | fix filtering logic |
| `978462c` | Merge branch 'feat/043-filter-options-type-filter' into 'develop' |
| `b9862e8` | feat(043): filter options accept all filters; add type filter |
| `9410183` | fix dynamic filter options task |
| `9854d9e` | move task from plans |
| `8d576f7` | fix(042): use CONCURRENTLY for index creation to avoid table locks |
| `ec42eb4` | feat(042): merge filter-option DISTINCT queries into single aggregation |
| `feb2c4a` | add task for optimizing filter option queries |

## Files to revert (8 files)

For each file below, restore its contents to the state at `251b9fc`.

Command: `git show 251b9fc:<path> > <path>` for each file, or selectively `git checkout 251b9fc -- <file>` (but only for these files).

### 1. `app/api/export.py`
- Remove `EntityType` import
- Remove `type` query parameter from `export_dialogs` endpoint
- Remove `type=type` kwarg from `service.export_dialogs_xlsx()` call

### 2. `app/api/interactions.py`
- Remove `EntityType` import
- Remove `type` query parameter from `list_interactions` endpoint
- Remove `type=type` kwarg from `service.list_interactions()` call

### 3. `app/infra/db/repositories/interaction.py`
- Remove `EntityType` import
- Remove `type` parameter from `_apply_common_filters`, `get_list`, `get_total_count`, `get_for_export`
- Remove `type` filter clause (`model.type == type`)
- Remove `_skip_scan_distinct()` method entirely
- Revert `get_filter_options()` to accept only `project_id: UUID | None` (not `**filter_kwargs`)
- Revert `get_filter_options()` body to original logic:
  - Use simple `SELECT DISTINCT` for multi-select fields (status, source, result_call, language, aiph_scenario_path, hangup_reason, channel_id — phone_number will be present after revert but removed in post-revert patch)
  - Use separate range queries for start_date, dialog_length, duration
  - Use separate QC range queries for tts_score, asr_score, script_score, ai_score
  - Use separate reviewer_id distinct query
  - Use simple `_project_filter()` helper instead of `_filtered()` / `_apply_common_filters()`
  - Remove hardcoded enum values for type/source/language
  - Remove skip-scan CTE pattern
  - Remove `dialog_type` from filter options
  - Remove `_coerce_list()` helper

### 4. `app/schemas/interaction.py`
- Remove `type: EntityType | None` field from `InteractionFilterParamsFull`

### 5. `app/services/export.py`
- Remove `EntityType` import
- Remove `type` parameter from `export_dialogs_xlsx()`
- Remove `type=type` kwarg from `self._repo.get_for_export()` call

### 6. `app/services/interaction.py`
- Remove `EntityType` import
- Revert `get_filter_options()` to accept `project_id: UUID | None` (not `**filter_kwargs`)
- Revert `get_filter_options()` body to call `self._repo.get_filter_options(project_id)`
- Remove `type` parameter from `list_interactions()`
- Remove `"type": type` from `filter_kwargs` dict in `list_interactions()`
- Revert `filter_options` call from `await self.get_filter_options(**filter_kwargs)` back to `await self.get_filter_options(project_id)`

### 7. `tests/test_export.py`
- Remove `EntityType` import
- Remove all tests added by task 043 (lines after "Task 043: type filter on export"):
  - `test_export_dialogs_forwards_type_voice_filter`
  - `test_export_dialogs_forwards_type_chat_filter`
  - `test_export_dialogs_type_defaults_to_none`
  - `test_export_dialogs_invalid_type_returns_400`
  - `test_export_dialogs_type_combined_with_project_id`

### 8. `tests/test_interactions.py`
- Revert `EXPECTED_FILTER_KEYS`: re-add `"phone_number"` (will be removed again in post-revert patch), remove `"type"`, remove `"dialog_type"`
- Revert all `get_filter_options(project_id=...)` calls back to `get_filter_options(uuid4())` / `get_filter_options(None)`
- Revert `_multi_execute_side_effect()`: restore original 8 multi-select fields + 7 range queries + reviewer_id pattern
- Revert phone_number tests: restore `test_get_filter_options_phone_number_returns_distinct_values`, `test_get_filter_options_phone_number_empty_when_no_data`, `test_get_filter_options_phone_number_scoped_by_project`
- Remove tests added by tasks 043/045/046:
  - `test_get_filter_options_execute_call_count`
  - `test_get_filter_options_enum_hardcoded_values`
  - `test_get_filter_options_skip_scan_returns_distinct_values`
  - `test_get_filter_options_with_all_data`
  - `test_get_filter_options_phone_number_excluded`
  - `test_accepts_valid_type_voice`, `test_accepts_valid_type_chat`, `test_type_defaults_to_none`
  - All tests in `TestFilterOptionsIncludesTypeAndDialogType`
  - All tests in `TestFilterOptionsAcceptsAllFilters`
  - All `test_list_interactions_*type*` tests

## Implementation approach

The simplest way:

```bash
git checkout 251b9fc -- \
  app/api/export.py \
  app/api/interactions.py \
  app/infra/db/repositories/interaction.py \
  app/schemas/interaction.py \
  app/services/export.py \
  app/services/interaction.py \
  tests/test_export.py \
  tests/test_interactions.py
```

Then apply the following post-revert patch.

### Post-revert: remove `phone_number` from filter options

The reverted code includes `phone_number` in filter options (it was present at `251b9fc`). We still want it removed (high-cardinality, not useful as a multi-select filter).

#### `app/infra/db/repositories/interaction.py`
- Remove `("phone_number", interaction_model.phone_number)` from `multi_select_interaction_fields` list in `get_filter_options()`

#### `tests/test_interactions.py`
- Remove `"phone_number"` from `EXPECTED_FILTER_KEYS` set
- Remove/update any phone_number-specific filter option tests that were restored by the revert:
  - `test_get_filter_options_phone_number_returns_distinct_values` → remove
  - `test_get_filter_options_phone_number_empty_when_no_data` → remove
  - `test_get_filter_options_phone_number_scoped_by_project` → remove
- Update `_multi_execute_side_effect()`: reduce multi-select key list from 8 to 7 (remove `"phone_number"`) and adjust index offsets accordingly

Then commit the result.

## Verification

After reverting:
- `ruff format --check .`
- `ruff check .`
- `mypy app tests`
- `pytest`

## Risks

- The alembic migrations `014` and `015` create DB indexes that remain in the DB. The model index definitions in `interaction.py` are also kept. This is consistent — indexes exist both in DB and in the model.
- The reverted `get_filter_options` will use the old simple `SELECT DISTINCT` pattern which is slower but correct.
