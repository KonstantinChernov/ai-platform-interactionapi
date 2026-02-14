# 012 – Create develop branch & split CI/CD stages

## Scope & assumptions
- Uncomment lint, type-check, and test stages so they run on **all** branches.
- Build and Deploy stages remain restricted to **main** only.
- Create and push a `develop` branch.

## Files to change
- `.gitlab-ci.yml` – uncomment lint/test stages, add branch rules for build/deploy.

## Commands to run
- `ruff check .` / `mypy` / `pytest` – not applicable (CI config change only)
- `git checkout -b develop && git push -u origin develop`

## Risks / rollback
- Low risk: purely CI config change.
- Rollback: revert the commit on `develop` or re-comment stages.
