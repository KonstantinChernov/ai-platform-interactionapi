# 013 — Auto-tag release on deploy

## Scope & assumptions
- Add a `tag` stage after `deploy` in `.gitlab-ci.yml`.
- New job `Tag Release` queries GitLab API for latest `v*` tag, increments minor, creates new tag.
- Uses `CI_JOB_TOKEN` — requires project setting: Settings > CI/CD > Token Access > allow `write_repository`.
- If `CI_JOB_TOKEN` lacks permission, a project access token stored as `TAG_TOKEN` CI variable can be used instead.

## Files to change
- `.gitlab-ci.yml` — add `tag` stage and `Tag Release` job.

## Commands to run
- No local lint/test needed (CI config change only).

## Risks / rollback
- Low risk: tag job runs after deploy; failure doesn't affect deployment.
- If `CI_JOB_TOKEN` doesn't have write access, job will fail with 403 — fix by adding a project access token.
- Rollback: remove `tag` stage from CI config.
