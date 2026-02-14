# Task 012 - Create develop branch & split CI/CD pipeline

Goal
Create a develop branch and split the CI/CD pipeline so that quality checks run on all branches while deploy runs only on main.

Scope
- Create and push a `develop` branch
- Uncomment Lint, Type Check, and Test CI jobs
- Lint, Type Check, Test stages run on ALL branches
- Build and Deploy stages run ONLY on `main`
- Fix any formatting issues caught by ruff format

Requirements
- Existing `.gitlab-ci.yml` structure preserved
- Build depends on Lint, Type Check, Test passing first
- Deploy depends on Build

Deliverables
- `develop` branch created and pushed to origin
- `.gitlab-ci.yml` updated with active lint/test/build/deploy stages and correct branch rules
- All code passes `ruff format --check`
- Plan saved to `.cursor/plans/012-develop-branch-ci.md` before implementation

Verification
- Pipeline on `develop` runs Lint, Type Check, Test — all green
- Build and Deploy do NOT run on `develop`
- `glab ci status` confirms pipeline success
