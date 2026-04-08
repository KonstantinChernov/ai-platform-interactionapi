"""Benchmark and profiling utility for dashboard funnel statistics endpoint."""

from __future__ import annotations

import argparse
import asyncio
import math
import time
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from httpx import ASGITransport, AsyncClient, Timeout
from sqlalchemy import event
from sqlalchemy.engine import Connection
from sqlalchemy.engine.interfaces import ExecutionContext

from app.infra.db.repositories.dashboard import DashboardRepository
from app.infra.db.session import engine
from app.main import app
from app.services.dashboard import DashboardService


def _parse_bool(value: str) -> bool:
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "y", "on"}:
        return True
    if normalized in {"0", "false", "no", "n", "off"}:
        return False
    raise argparse.ArgumentTypeError(f"Invalid boolean value: {value}")


def _normalize_sql(statement: str) -> str:
    return " ".join(statement.split())


def _percentile(sorted_values: list[float], percentile: float) -> float:
    if not sorted_values:
        return 0.0
    rank = math.ceil(len(sorted_values) * percentile / 100)
    index = min(max(rank - 1, 0), len(sorted_values) - 1)
    return sorted_values[index]


@dataclass
class StatsAccumulator:
    _data: dict[str, list[float]] = field(default_factory=lambda: defaultdict(list))

    def add(self, key: str, value_ms: float) -> None:
        self._data[key].append(value_ms)

    def summary(self, key: str) -> dict[str, float | int]:
        values = sorted(self._data.get(key, []))
        if not values:
            return {"count": 0, "avg_ms": 0.0, "p95_ms": 0.0, "max_ms": 0.0}
        avg = round(sum(values) / len(values), 2)
        p95 = round(_percentile(values, 95.0), 2)
        max_value = round(values[-1], 2)
        return {"count": len(values), "avg_ms": avg, "p95_ms": p95, "max_ms": max_value}

    def keys(self) -> list[str]:
        return sorted(self._data.keys())

    def has_key(self, key: str) -> bool:
        return key in self._data

    def sql_top(self, top_n: int) -> list[tuple[str, dict[str, float | int]]]:
        ranked: list[tuple[str, dict[str, float | int]]] = []
        for key in self.keys():
            if not key.startswith("sql:"):
                continue
            ranked.append((key, self.summary(key)))
        ranked.sort(key=lambda item: float(item[1]["avg_ms"]), reverse=True)
        return ranked[:top_n]


def _wrap_async_method(
    accumulator: StatsAccumulator,
    key: str,
    original: Callable[..., Any],
) -> Callable[..., Any]:
    async def wrapped(*args: Any, **kwargs: Any) -> Any:
        start = time.perf_counter()
        try:
            return await original(*args, **kwargs)
        finally:
            accumulator.add(key, (time.perf_counter() - start) * 1000)

    return wrapped


def _wrap_sync_method(
    accumulator: StatsAccumulator,
    key: str,
    original: Callable[..., Any],
) -> Callable[..., Any]:
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        start = time.perf_counter()
        try:
            return original(*args, **kwargs)
        finally:
            accumulator.add(key, (time.perf_counter() - start) * 1000)

    return wrapped


def _print_summary(accumulator: StatsAccumulator) -> None:
    print("\n=== Funnel statistics benchmark summary ===")
    print(f"{'Stage':55} {'count':>7} {'avg_ms':>10} {'p95_ms':>10} {'max_ms':>10}")
    print("-" * 95)
    for key in accumulator.keys():
        if key.startswith("sql:"):
            continue
        summary = accumulator.summary(key)
        print(
            f"{key:55} {summary['count']:>7} {summary['avg_ms']:>10.2f} "
            f"{summary['p95_ms']:>10.2f} {summary['max_ms']:>10.2f}"
        )


def _print_sql_summary(accumulator: StatsAccumulator, top_n: int) -> None:
    rows = accumulator.sql_top(top_n)
    if not rows:
        print("\nSQL profiling unavailable (run in in-process mode without --base-url).")
        return
    print(f"\n=== Top {len(rows)} SQL by avg latency ===")
    for index, (sql_key, summary) in enumerate(rows, start=1):
        sql = sql_key.removeprefix("sql:")
        print(
            f"{index}. avg={summary['avg_ms']:.2f}ms p95={summary['p95_ms']:.2f}ms "
            f"max={summary['max_ms']:.2f}ms count={summary['count']}"
        )
        print(f"   {sql[:220]}")


async def _run_benchmark(args: argparse.Namespace) -> int:
    params: dict[str, str] = {
        "project_id": args.project_id,
        "start_date": args.start_date,
        "end_date": args.end_date,
        "is_empty": "true" if args.is_empty else "false",
    }
    endpoint_path = "/interactions/dashboard/funnel-statistics"
    timeout = Timeout(args.timeout)
    accumulator = StatsAccumulator()

    run_in_process = not bool(args.base_url)

    repo_summary_original = DashboardRepository.get_funnel_summary_rows
    repo_daily_original = DashboardRepository.get_funnel_daily_rows
    service_fetch_original = DashboardService._fetch_funnel_data
    service_daily_compilation_original = DashboardService._daily_with_compilation
    service_group_by_date_original = DashboardService._group_daily_by_date

    def before_cursor_execute(
        conn: Connection,
        _cursor: Any,
        _statement: str,
        _parameters: Any,
        _context: ExecutionContext,
        _executemany: bool,
    ) -> None:
        conn.info.setdefault("_funnel_benchmark_start", []).append(time.perf_counter())

    def after_cursor_execute(
        conn: Connection,
        _cursor: Any,
        statement: str,
        _parameters: Any,
        _context: ExecutionContext,
        _executemany: bool,
    ) -> None:
        starts = conn.info.get("_funnel_benchmark_start", [])
        if not starts:
            return
        start = starts.pop()
        duration_ms = (time.perf_counter() - start) * 1000
        accumulator.add(f"sql:{_normalize_sql(statement)}", duration_ms)

    if run_in_process:
        DashboardRepository.get_funnel_summary_rows = _wrap_async_method(  # type: ignore[method-assign]
            accumulator,
            "repo.get_funnel_summary_rows",
            repo_summary_original,
        )
        DashboardRepository.get_funnel_daily_rows = _wrap_async_method(  # type: ignore[method-assign]
            accumulator,
            "repo.get_funnel_daily_rows",
            repo_daily_original,
        )
        DashboardService._fetch_funnel_data = _wrap_async_method(  # type: ignore[method-assign]
            accumulator,
            "service._fetch_funnel_data",
            service_fetch_original,
        )
        DashboardService._daily_with_compilation = staticmethod(  # type: ignore[method-assign]
            _wrap_sync_method(
                accumulator,
                "service._daily_with_compilation",
                service_daily_compilation_original,
            )
        )
        DashboardService._group_daily_by_date = staticmethod(  # type: ignore[method-assign]
            _wrap_sync_method(
                accumulator,
                "service._group_daily_by_date",
                service_group_by_date_original,
            )
        )
        event.listen(engine.sync_engine, "before_cursor_execute", before_cursor_execute)
        event.listen(engine.sync_engine, "after_cursor_execute", after_cursor_execute)

    try:
        if run_in_process:
            transport = ASGITransport(app=app)
            client = AsyncClient(transport=transport, base_url="http://benchmark.local", timeout=timeout)
        else:
            client = AsyncClient(base_url=args.base_url, timeout=timeout)

        async with client:
            for _ in range(args.warmup):
                response = await client.get(endpoint_path, params=params)
                response.raise_for_status()

            for _ in range(args.runs):
                start = time.perf_counter()
                response = await client.get(endpoint_path, params=params)
                elapsed_ms = (time.perf_counter() - start) * 1000
                response.raise_for_status()
                accumulator.add("endpoint.total_request", elapsed_ms)
                if args.print_response_size:
                    accumulator.add("endpoint.response_size_bytes", float(len(response.content)))
    finally:
        if run_in_process:
            DashboardRepository.get_funnel_summary_rows = repo_summary_original  # type: ignore[method-assign]
            DashboardRepository.get_funnel_daily_rows = repo_daily_original  # type: ignore[method-assign]
            DashboardService._fetch_funnel_data = service_fetch_original  # type: ignore[method-assign]
            DashboardService._daily_with_compilation = service_daily_compilation_original  # type: ignore[method-assign]
            DashboardService._group_daily_by_date = service_group_by_date_original  # type: ignore[method-assign]
            event.remove(engine.sync_engine, "before_cursor_execute", before_cursor_execute)
            event.remove(engine.sync_engine, "after_cursor_execute", after_cursor_execute)

    _print_summary(accumulator)
    if args.print_response_size and accumulator.has_key("endpoint.response_size_bytes"):
        response_size_summary = accumulator.summary("endpoint.response_size_bytes")
        print(
            "\nResponse size bytes: "
            f"avg={response_size_summary['avg_ms']:.2f}, "
            f"max={response_size_summary['max_ms']:.2f}"
        )
    _print_sql_summary(accumulator, args.top_sql)
    return 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Benchmark for /interactions/dashboard/funnel-statistics")
    parser.add_argument("--project-id", required=True, help="Project UUID")
    parser.add_argument("--start-date", required=True, help="ISO datetime/date value")
    parser.add_argument("--end-date", required=True, help="ISO datetime/date value")
    parser.add_argument("--is-empty", type=_parse_bool, default=False, help="is_empty query parameter")
    parser.add_argument("--runs", type=int, default=5, help="Measured benchmark runs")
    parser.add_argument("--warmup", type=int, default=1, help="Warmup requests")
    parser.add_argument("--timeout", type=float, default=120.0, help="Request timeout in seconds")
    parser.add_argument("--top-sql", type=int, default=5, help="How many SQL statements to show")
    parser.add_argument("--base-url", default="", help="External API base URL. Empty means in-process benchmark.")
    parser.add_argument(
        "--print-response-size",
        action="store_true",
        help="Print response size summary (bytes).",
    )
    return parser


def main() -> int:
    parser = _build_parser()
    args = parser.parse_args()
    return asyncio.run(_run_benchmark(args))


if __name__ == "__main__":
    raise SystemExit(main())
