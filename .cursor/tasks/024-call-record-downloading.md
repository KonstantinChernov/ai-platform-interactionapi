Task 024 - Interactions API: Call record downloading

Jira Ticket: https://spaceneobank.atlassian.net/browse/AIPL-133

Goal
Implement a public API endpoint to allow downloading call audio records directly from MinIO, adhering to project architecture, security, and validation policies.

Scope
- Create a new FastAPI endpoint GET /interaction_audio/{file_path:path}.
- Implement MinIO client initialization and dependency injection.
- Implement logic to retrieve audio files from MinIO based on file_path and bucket determination logic.
- Handle file streaming and appropriate HTTP headers for audio download.
- Implement error handling for files not found in MinIO.
- Implement file_path validation to ensure security and correct format.

Requirements
- Endpoint: A new GET /interaction_audio/{file_path:path} endpoint must be created.
- file_path Validation:
    - The file_path parameter must be validated to conform to the specific format YYYY-MM-DD/UUID.wav (e.g., 2026-02-16/a23cc110-3c72-48bd-8a2b-b52de37d3641.wav).
    - It must also include security validation to prevent directory traversal (e.g., ../) or other malicious path manipulations.
    - If validation fails, an HTTP 400 Bad Request response must be returned, consistent with docs/adr/0003-validation-and-error-policy.md.
- MinIO Client Integration:
    - The MinIO client must be initialized during the FastAPI application's lifespan events.
    - It must be injected into the endpoint handler using FastAPI's Dependency Injection system, following the "Container built in lifespan and injected via Depends" pattern, as per docs/adr/0001-architecture-baseline.md and docs/agent/overview.md.
- MinIO Bucket Logic:
    - If the file_path string contains the substring "pipelines", the MinIO bucket named "asr-data" must be used.
    - Otherwise, the MinIO bucket named "records-freeswitch" must be used.
- Response Handling:
    - The endpoint must stream the audio file content directly to the client.
    - The Content-Type header must be set to audio/wav.
    - The Content-Disposition header must be set to attachment; filename="<original_filename.wav>", where <original_filename.wav> is the last segment of the file_path.
- Error Handling: If the requested audio file is not found in MinIO, an HTTP 404 Not Found response must be returned.
- Authorization: The endpoint must be completely public and unauthenticated.
- Architecture: Adhere to the MVC-style layering (Presentation, Service, Data) and Dependency Injection principles outlined in docs/adr/0001-architecture-baseline.md and docs/agent/overview.md.
- OpenAPI: The Swagger/OpenAPI documentation must be updated for the new endpoint, including accurate path parameters, response schemas (describing the streaming response), and possible error models (HTTP 400 for validation, HTTP 404 for not found, HTTP 500 for internal errors), as per docs/api-guidelines.md and .cursor/rules/30-api.mdc.
- Tests: New behavior must include comprehensive unit and/or integration tests. Tests should cover positive cases (successful download), negative cases (invalid file_path returning 400, file not found returning 404), corner cases, file_path format validation, and correct bucket selection logic, as per .cursor/rules/40-tests.mdc.
- Correlation ID: Ensure the correlation ID is correctly extracted, propagated, and included in logs for the new API path, as described in docs/architecture/logging-and-tracing.md.

Deliverables
- New API route file (e.g., app/api/routes/audio.py) containing the GET /interaction_audio/{file_path:path} endpoint.
- MinIO client initialization and dependency injection setup (e.g., modifications to app/core/container.py and app/main.py).
- Pydantic schema or inline validation logic for the file_path parameter.
- New or updated tests covering the endpoint's functionality, validation, and error handling.
- Updated OpenAPI specification reflecting the new endpoint.
- Plan saved to .cursor/plans/024-call-record-downloading.md before implementation.

Verification
- ruff check . passes
- mypy . passes
- pytest passes, including new tests for the audio download endpoint, covering:
    - Successful download with correct headers and streamed content.
    - file_path validation (e.g., invalid format or directory traversal attempts return HTTP 400).
    - File not found in MinIO returns HTTP 404.
    - Correct MinIO bucket selection based on the file_path content.
- The new GET /interaction_audio/{file_path:path} endpoint appears correctly in the Swagger/OpenAPI documentation, with appropriate path parameter description, response schema (indicating a streaming file), and documented error responses (400, 404, 500).
- Manual testing confirms:
    - A valid file_path (e.g., 2026-02-16/a23cc110-3c72-48bd-8a2b-b52de37d3641.wav) successfully downloads the expected audio file.
    - An invalid file_path (e.g., invalid-format.wav or ../etc/passwd) returns HTTP 400.
    - A valid-format but non-existent file_path returns HTTP 404.
    - The Content-Type: audio/wav and Content-Disposition: attachment; filename="..." headers are correctly set in the response.