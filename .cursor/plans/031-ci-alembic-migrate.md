# 031 – CI: Alembic migrate stage

## Scope & assumptions
- Add an `alembic upgrade head` step to the GitLab CI pipeline.
- Runs only on `main` branch, after the `Build` job and before `Deploy`.
- Uses the existing `.python-base` template (Poetry + Python 3.12).
- `DATABASE_URL` must be set as a CI/CD variable in GitLab (or injected via Vault).
- `resource_group: db-migrations` prevents concurrent migration runs.

## Files to change
| File | Change |
|---|---|
| `.gitlab-ci.yml` | Add `migrate` stage, add `Migrate` job, update `Deploy.needs` |

## Risks / rollback
- If a migration fails, the pipeline stops before Deploy – no broken deploy.
- Rollback: remove the `migrate` stage and `Migrate` job; revert `Deploy.needs`.
- `DATABASE_URL` CI variable must be configured **before** merging, otherwise the job will fail.
