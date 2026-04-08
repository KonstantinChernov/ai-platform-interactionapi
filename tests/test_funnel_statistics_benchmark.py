from app.benchmarks.funnel_statistics_benchmark import (
    StatsAccumulator,
    _normalize_sql,
    _parse_bool,
)


def test_parse_bool_true_variants() -> None:
    assert _parse_bool("true") is True
    assert _parse_bool("1") is True
    assert _parse_bool("Yes") is True


def test_parse_bool_false_variants() -> None:
    assert _parse_bool("false") is False
    assert _parse_bool("0") is False
    assert _parse_bool("No") is False


def test_normalize_sql_collapses_whitespace() -> None:
    sql = "SELECT   *\nFROM   interaction\nWHERE  project_id = $1"
    assert _normalize_sql(sql) == "SELECT * FROM interaction WHERE project_id = $1"


def test_stats_accumulator_summary() -> None:
    acc = StatsAccumulator()
    for value in (10.0, 20.0, 30.0, 40.0, 50.0):
        acc.add("endpoint", value)

    summary = acc.summary("endpoint")
    assert summary["count"] == 5
    assert summary["avg_ms"] == 30.0
    assert summary["p95_ms"] == 50.0
    assert summary["max_ms"] == 50.0
