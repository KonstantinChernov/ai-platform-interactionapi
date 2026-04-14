# Plan: Release branch integration (interactionapi)

## Scope and assumptions

- **Production target:** remote `github`, branch `main` (`github/main`).
- **Test / source:** remote `origin`, branch `main` (`origin/main`).
- There is **no separate `prod` remote** in this clone; the task’s “prod” history was inspected on **`github`**, which tracks production (GitHub).

## Release branch naming (matched convention)

Evidence from `github` after `git fetch github`:

- Remote heads: `release/v1.0.10`, `release/v1.0.11` (see `git ls-remote --heads github 'release/*'`).
- Tags on GitHub include `v1.0.10`, `v1.0.11` (latest patch in series).

**Chosen branch name:** `release/v1.0.12` — follows `release/v<major>.<minor>.<patch>` matching existing `release/v1.0.10` and `release/v1.0.11`.

## Integration rules

1. Baseline: branch `release/v1.0.12` from `github/main`.
2. Merge `origin/main` to bring in commits in `github/main..origin/main` (7 commits at planning time).
3. **`.deploy/`:** after merge, reset tree under `.deploy/` to match `github/main` (`git checkout github/main -- .deploy`) unless task owner approves otherwise.
4. **Conflicts:** `origin/main` is source of truth except under `.deploy/` (prefer `github/main`).

## Files / git operations

- Git only; no application code edits unless merge conflict resolution requires it.

## Verification

- `git log github/main..HEAD` includes intended `origin/main` commits.
- `.deploy/` matches `github/main` for that path.
- `$(poetry env activate)` then: `ruff format --check .`, `ruff check .`, `mypy .`, `pytest`.

## Risks / rollback

- Divergent histories between GitHub and GitLab may produce merge conflicts; resolve per rules above.
- Rollback: delete local/remote `release/v1.0.12` and recreate from `github/main` if incorrect.

## Execution notes

- **`git fetch prod`:** no `prod` remote in this clone; history was read from **`github`** (production). `fetch prod` was not run because the remote does not exist.
- **`.deploy/`:** no `.deploy` path in `github/main` / merged tree for this repository; nothing to reset.
- **Merge:** `origin/main` merged into `release/v1.0.12` cleanly (no conflicts).
- **Push:** `git push github release/v1.0.12` succeeded.

## Verification results (2026-04-14)

- `ruff format --check .` — pass
- `ruff check .` — pass
- `mypy .` — pass (63 source files)
- `pytest` — 815 passed

## Reference

- Task: `.cursor/tasks/000-release-branch.md`
