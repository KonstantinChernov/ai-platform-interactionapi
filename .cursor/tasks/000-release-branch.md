# Task 000 — Build and push a release branch (prod ← test)

## 1. Goal

Produce a **release branch** that carries into production (`github/main`) everything that exists on the test/source line (`origin/main`) but is **not yet** on the production target, without pulling in unwanted `.deploy` content from source. Push that branch to GitHub for review/merge.

Use a **root prompt file** (see §3) so this workflow can be started consistently (same as using `basic-prompt.txt` for other tasks).

## 2. Branch and remote semantics (must match the prompt file)

| Role | Git ref | Meaning |
|------|---------|--------|
| **Production target** | `github/main` | The branch that represents what is (or will be) live on GitHub prod. |
| **Test / source** | `origin/main` | The branch to take changes **from** — commits here that are not on the target yet. |

**Direction of integration:** bring onto the release branch **everything that is on `origin/main` and not yet on `github/main`**, subject to the `.deploy` rule below.

### Release branch naming

Do **not** invent a new pattern. **Derive the convention from git history on the `prod` remote** (the remote that tracks production): e.g. `git fetch prod`, then inspect `git branch -r` / `git ls-remote prod` / recent release-related branches or merge commits on `prod` so the new branch name matches how previous releases were named. Record the chosen name and evidence (which refs you matched) in the plan.

## 3. Root prompt file to launch this task

Maintain a file in the **repository root**, e.g. `release-branch-prompt.txt`, alongside `basic-prompt.txt`. It should tell the executor to open **this** task file and follow it end-to-end.

**Required contents for that prompt (copy or keep in sync):**

- Open and execute: `.cursor/tasks/000-release-branch.md`.
- Work strictly according to Core Rules (plan in `.cursor/plans/` before implementation if any automation/scripts are added).
- **Refs:** production target = **`github/main`**; test/source = **`origin/main`** (both must be stated explicitly).
- **Integration goal:** include on the release branch all work that is on `origin/main` but not yet on `github/main`.
- **Exclude `.deploy`:** do not ship source’s `.deploy/` as the winning tree; keep production’s `.deploy` (from `github/main`) unless the task owner explicitly agrees otherwise.
- **Merge conflicts:** treat **`origin/main` as source of truth** for conflict resolution **except** under `.deploy/` (there, prefer `github/main`). For any non-trivial conflict or ambiguity, **stop and ask for human confirmation** before choosing hunks.
- **Deliverable:** create a **release branch** whose **naming follows the existing convention** looked up from the **`prod` remote’s git history** (see “Release branch naming” above), **push to `github`**, and ensure the branch is ready for PR/MR into `main` as per team process.

The actual checked-in file is: `release-branch-prompt.txt` (see repository root).

## 4. Procedure (high level)

1. **Fetch:** `git fetch github`, `git fetch origin`, and **`git fetch prod`** so `github/main`, `origin/main`, and `prod` refs are current.
2. **Name:** determine the new branch name from **`prod`** (see “Release branch naming”).
3. **Baseline:** create a branch from **`github/main`** with that name (e.g. `git checkout -b <name-from-prod-convention> github/main`).
4. **Integrate source:** merge or replay **`origin/main`** into that branch (or equivalent: merge `origin/main` so that missing commits and changes land on the release branch). Goal: net effect = “everything on `origin/main` not on `github/main`” is present, **except** `.deploy` handling below.
5. **`.deploy` folder:** after merge, ensure **`.deploy/` matches `github/main`** (e.g. `git checkout github/main -- .deploy` on the release branch, or resolve conflicts by taking the `github/main` side for paths under `.deploy/`). Do not silently overwrite prod `.deploy` with test content.
6. **Conflicts:** resolve using **`origin/main` as source of truth** for non-`.deploy` paths; for `.deploy`, use **`github/main`**. If unsure, **ask for confirmation** before completing the merge.
7. **Verify:** run the repo’s usual checks (lint, typecheck, tests) on the release branch if applicable.
8. **Publish:** push the release branch to **`github`**: `git push github <release-branch-name>`.

## 5. Deliverables

- [ ] Release branch name matches the convention inferred from the **`prod`** remote’s git history (documented in the plan).
- [ ] Release branch exists locally, based on `github/main`, with `origin/main` integrated per §4.
- [ ] `.deploy/` is not unintentionally replaced by test-only layout; prod baseline from `github/main` is preserved unless explicitly approved.
- [ ] Conflict policy applied; confirmations obtained where required.
- [ ] Branch pushed to GitHub (`github` remote).
- [ ] Plan file in `.cursor/plans/` if any scripts or one-off automation were added (optional for a pure-git workflow).

## 6. Verification

- [ ] `git log` / graph shows the release branch contains the intended commits from `origin/main` relative to `github/main`.
- [ ] `.deploy/` content matches policy (typically `github/main` for that tree).
- [ ] CI passes on the pushed branch if the project runs CI on branch push (check pipeline).

## 7. Risks / rollback

- Wrong remote or ref names can merge the wrong history — always verify with `git log github/main..origin/main` before and after.
- Force-pushing a shared release branch can disrupt others; prefer a new release branch name if history was wrong.
- Rollback: delete the remote release branch and recreate from `github/main` after fixing the procedure.
