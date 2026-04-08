## Scope & assumptions
- Add a reproducible benchmark utility for `GET /interactions/dashboard/funnel-statistics`.
- Benchmark must support the problematic request parameters provided by the user.
- Profiling output must show where time is spent inside endpoint processing (service/repository methods and SQL statements).
- `docs/architecture/overview.md` and `docs/architecture/data-flow.md` are not present in repository; consulted `docs/adr/*.md` and existing dashboard implementation files instead.

## Files to change
- `app/benchmarks/funnel_statistics_benchmark.py` (new benchmark/profiling script)
- `tests/test_funnel_statistics_benchmark.py` (tests for benchmark helper logic)

## Commands to run
- `pytest tests/test_funnel_statistics_benchmark.py`
- `pytest --cov`
- `ruff format --check .`
- `ruff check .`
- `mypy .`

## Risks / rollback
- Risk: benchmark script may add minor maintenance overhead if internal method names change.
- Risk: SQL timing in script is observational and depends on runtime environment.
- Rollback: remove added benchmark module and test file with a single revert commit.
