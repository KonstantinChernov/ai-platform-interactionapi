# Plan 024 — Call Record Downloading

## Scope & Assumptions
- New public GET `/interaction_audio/{file_path:path}` endpoint for streaming call audio from MinIO.
- MinIO client initialized in lifespan, injected via Depends (following project DI pattern).
- No DB changes — no migration needed.
- `minio` Python package added as a dependency.
- file_path validated to `YYYY-MM-DD/UUID.wav` format; directory traversal blocked.
- Bucket logic: "pipelines" substring → `asr-data`, otherwise `records-freeswitch`.

## Files to Change / Create
1. `pyproject.toml` — add `minio` dependency
2. `app/config.py` — add MinIO connection settings (endpoint, access_key, secret_key, secure)
3. `app/services/audio.py` — (NEW) service with bucket-selection logic, file retrieval from MinIO
4. `app/api/audio.py` — (NEW) GET endpoint with file_path validation, streaming response
5. `app/api/deps.py` — add MinIO client dependency (`get_minio_client`)
6. `app/main.py` — initialize MinIO client in lifespan, store in `app.state`
7. `app/api/router.py` — register audio router
8. `tests/test_audio.py` — (NEW) comprehensive tests

## Implementation Steps
1. Add `minio` to pyproject.toml and install
2. Add MinIO settings to `app/config.py`
3. Create `app/services/audio.py` — `AudioService` with:
   - `determine_bucket(file_path)` — returns bucket name
   - `get_audio_stream(file_path)` — retrieves object from MinIO
   - `AudioFileNotFoundError` exception
4. Create `app/api/audio.py`:
   - `validate_file_path(file_path)` — regex `^\d{4}-\d{2}-\d{2}/[0-9a-f-]{36}\.wav$` + no `..`
   - GET handler returning `StreamingResponse` with correct headers
5. Update `app/main.py` lifespan to init MinIO client
6. Add `get_minio_client` dependency in `app/api/deps.py`
7. Register router in `app/api/router.py`
8. Write tests covering:
   - Successful download (mocked MinIO)
   - Invalid file_path formats → 400
   - Directory traversal attempts → 400
   - File not found in MinIO → 404
   - Correct bucket selection logic
   - Correct Content-Type and Content-Disposition headers

## Commands to Run
- `poetry add minio`
- `poetry run ruff format --check .`
- `poetry run ruff check .`
- `poetry run mypy .`
- `poetry run pytest`

## Risks / Rollback
- MinIO SDK is sync — will use `run_in_executor` or the minio async wrapper if available. Fallback: sync calls are acceptable for file streaming since they're I/O bound.
- No DB impact — rollback is simply reverting the branch.
