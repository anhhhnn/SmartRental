"""Reproducible strict regression and response-time summary for AI Search."""

from __future__ import annotations

import json
import statistics
import sys
import time
from pathlib import Path

from fastapi.testclient import TestClient


AI_DIR = Path(__file__).resolve().parents[1]
API_DIR = AI_DIR / "api"
for path in (AI_DIR, API_DIR, Path(__file__).parent):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import main  # noqa: E402
from run_search_demo import OUTPUT_DEFAULTS  # noqa: E402
from test_search_extended import CASES  # noqa: E402


OUTPUT_PATH = Path(__file__).with_name("search_upgrade_results.json")
DEMO_PATH = Path(__file__).with_name("search_demo_queries.json")


def percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, round((len(ordered) - 1) * fraction)))
    return ordered[index]


def strict_expected(case: dict) -> dict:
    result = {**OUTPUT_DEFAULTS, **case["expected"]}
    if "tienNghiContains" in result:
        result["tienNghi"] = result.pop("tienNghiContains")
    return result


def main_evaluation() -> dict:
    demo_cases = json.loads(DEMO_PATH.read_text(encoding="utf-8"))
    demo_failures = []
    for case in demo_cases:
        actual = main.parse_search(case["query"])
        wanted = strict_expected(case)
        if actual != wanted:
            demo_failures.append({"id": case["id"], "expected": wanted, "actual": actual})

    extended_failures = []
    direct_times = []
    for query, wanted in CASES:
        started = time.perf_counter()
        actual = main.parse_search(query)
        direct_times.append((time.perf_counter() - started) * 1000)
        if actual != wanted:
            extended_failures.append({"query": query, "expected": wanted, "actual": actual})

    api_times = []
    api_failures = []
    with TestClient(main.app) as client:
        # Warm model/vectorizer caches before measuring.
        client.post("/parse-search", json={"text": CASES[0][0]}).raise_for_status()
        for query, wanted in CASES:
            started = time.perf_counter()
            response = client.post("/parse-search", json={"text": query})
            api_times.append((time.perf_counter() - started) * 1000)
            if response.status_code != 200 or response.json() != wanted:
                api_failures.append(
                    {"query": query, "status": response.status_code, "actual": response.json()}
                )

    def timing(values: list[float]) -> dict:
        return {
            "samples": len(values),
            "mean_ms": statistics.fmean(values),
            "median_ms": statistics.median(values),
            "p95_ms": percentile(values, 0.95),
            "max_ms": max(values),
        }

    return {
        "demo_26": {
            "total": len(demo_cases),
            "passed": len(demo_cases) - len(demo_failures),
            "failed": len(demo_failures),
            "unsupported": 0,
            "failures": demo_failures,
        },
        "extended": {
            "total": len(CASES),
            "passed": len(CASES) - len(extended_failures),
            "failed": len(extended_failures),
            "failures": extended_failures,
        },
        "api": {
            "passed": len(CASES) - len(api_failures),
            "failed": len(api_failures),
            "failures": api_failures,
        },
        "performance": {
            "direct_parser": timing(direct_times),
            "fastapi_testclient_round_trip": timing(api_times),
        },
    }


if __name__ == "__main__":
    results = main_evaluation()
    OUTPUT_PATH.write_text(
        json.dumps(results, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(results, ensure_ascii=False, indent=2))
    raise SystemExit(
        1
        if results["demo_26"]["failed"]
        or results["extended"]["failed"]
        or results["api"]["failed"]
        else 0
    )
