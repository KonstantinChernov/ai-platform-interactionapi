# Task 013 - Auto-tag release on deploy

Goal
Automatically create an incrementing git tag (v1.0, v1.1, v1.2, ...) after each successful deploy to main.

Scope
- Add a `tag` stage after `deploy` in CI/CD pipeline
- New job finds the latest `v*` tag, increments minor version, creates a new tag via GitLab API
- Runs only on `main`, only after successful Deploy

Requirements
- Tag format: `v<major>.<minor>` (e.g. v1.0, v1.1, v1.2)
- First tag starts at v1.0 if no tags exist
- Uses GitLab API with CI_JOB_TOKEN (requires write_repository permission for the token)

Deliverables
- `.gitlab-ci.yml` updated with `tag` stage and `Tag Release` job
- Plan saved to `.cursor/plans/013-auto-tag-on-deploy.md`

Verification
- Pipeline on `main` creates a new tag after deploy
- Tag visible in Repository > Tags in GitLab
