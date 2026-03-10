Task 033 - Interactions API: add project feature flags for QC & Annotations (has_quality_control / has_annotations)

Jira Ticket: https://spaceneobank.atlassian.net/browse/AIPL-310

1. Goal
Add explicit project-level feature flags has_quality_control and has_annotations to project responses so the frontend and other clients can reliably determine whether a project supports Quality Control (QC panel + QC CRUD APIs) and Annotations (annotation footer/history/compare/reannotate UX) without using frontend heuristics based on project naming or role assumptions.

2. Scope
- Add two new boolean fields to the project table: has_quality_control and has_annotations.
- Create a new Alembic migration to add these columns with appropriate defaults.
- Update the SQLAlchemy model for Project to include the new fields.
- Update the Pydantic schemas for Project (ProjectBase, ProjectCreate, ProjectUpdate, ProjectResponse) to include the new fields.
- Implement business logic to determine flag values based on whether any project channels contain "collection" in their name (case-insensitive substring match).
- Expose these flags in both GET /projects (list) and GET /projects/{id} (detail) endpoints.
- Optionally include these flags in ProjectShortResponse if it exists in InteractionDetailResponse.project.

3. Requirements
- has_quality_control and has_annotations must be boolean fields, never null, always present in API responses.
- Business logic: A project is considered a "collection project" (and both flags are true) if ANY of its channels has "collection" anywhere in the channel name (case-insensitive). If a project has no channels, both flags default to false.
- For collection projects: has_quality_control=true, has_annotations=true.
- For non-collection projects: has_quality_control=false, has_annotations=false.
- The flags must be computed dynamically based on current channel data, not stored as static values.
- The Alembic migration must include both upgrade and downgrade logic.
- All SQLAlchemy model changes must adhere to SQLAlchemy 2.x style.
- Pydantic schemas must be updated to reflect the new fields, following docs/adr/0003-validation-and-error-policy.md.
- The OpenAPI specification must be updated to reflect the changes in the API contract for Project endpoints.
- Add or update unit/integration tests to cover:
  - Projects with channels containing "collection" return both flags as true.
  - Projects with channels not containing "collection" return both flags as false.
  - Projects with no channels return both flags as false.
  - Case-insensitive matching (e.g., "Collection", "COLLECTION", "my-collection-bot" all match).
  - Mixed scenarios where some channels contain "collection" and others don't (should return true).

4. Deliverables
- New Alembic migration file in alembic/versions/ (note: these are computed fields, migration may just be for schema documentation).
- Updated SQLAlchemy model for Project (app/infra/db/models/project.py) if needed for computed properties.
- Updated Pydantic schemas for Project (app/schemas/project.py).
- Updated service layer logic to compute flags based on channel names (app/services/project.py).
- Updated repository layer to include channel data when fetching projects (app/infra/db/repositories/project.py).
- Updated API routes for GET /projects and GET /projects/{id} (app/api/routes/project.py).
- New or updated tests covering the collection project detection logic.
- Plan saved to .cursor/plans/033-project-feature-flags-qc-annotations.md before implementation.

5. Verification
- ruff format --check . passes
- ruff check . passes
- mypy . passes
- pytest passes, including new/updated tests for the feature flag logic.
- alembic upgrade head runs successfully, and alembic downgrade also runs successfully if schema changes were made.
- The new has_quality_control and has_annotations fields appear in the OpenAPI documentation for Project endpoints.
- Manual testing confirms:
  - Projects with channels containing "collection" (case-insensitive) return both flags as true.
  - Projects without "collection" channels return both flags as false.
  - Projects with no channels return both flags as false.
  - The flags are computed dynamically and reflect current channel state.