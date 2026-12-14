from __future__ import annotations

import contextlib
import io
import json
import subprocess
import sys
import unittest
from pathlib import Path
from typing import Any


AI_DIR = Path(__file__).resolve().parent
REPOSITORY_ROOT = AI_DIR.parent
SUITES = {
    "api": ("AI API", AI_DIR / "api"),
    "recommendation": ("Recommendation", AI_DIR / "recommendation"),
    "evaluation": ("Evaluation", AI_DIR / "evaluation"),
}


def run_suite(suite_key: str) -> dict[str, Any]:
    suite_name, suite_directory = SUITES[suite_key]
    captured_output = io.StringIO()
    runner_output = io.StringIO()

    try:
        with contextlib.redirect_stdout(captured_output), contextlib.redirect_stderr(
            captured_output
        ):
            loader = unittest.TestLoader()
            tests = loader.discover(
                start_dir=str(suite_directory),
                pattern="test*.py",
                top_level_dir=str(suite_directory),
            )
            result = unittest.TextTestRunner(
                stream=runner_output,
                verbosity=2,
            ).run(tests)
    except Exception as error:
        return {
            "name": suite_name,
            "total": 0,
            "passed": 0,
            "failed": 0,
            "skipped": 0,
            "execution_error": f"{type(error).__name__}: {error}",
            "details": captured_output.getvalue() + runner_output.getvalue(),
        }

    failed = len(result.failures) + len(result.errors)
    skipped = len(result.skipped)
    total = result.testsRun
    return {
        "name": suite_name,
        "total": total,
        "passed": total - failed - skipped,
        "failed": failed,
        "skipped": skipped,
        "details": runner_output.getvalue() + captured_output.getvalue(),
    }


def run_child(suite_key: str) -> int:
    print(json.dumps(run_suite(suite_key), ensure_ascii=False))
    return 0


def print_summary(results: list[dict[str, Any]]) -> None:
    totals = {
        key: sum(int(result.get(key, 0)) for result in results)
        for key in ("total", "passed", "failed", "skipped")
    }
    rows = [
        [
            str(result["name"]),
            str(result["total"]),
            str(result["passed"]),
            str(result["failed"]),
            str(result["skipped"]),
            (
                f'{result["passed"] / result["total"]:.2%}'
                if result["total"]
                else "N/A"
            ),
        ]
        for result in results
    ]
    rows.append(
        [
            "Toàn hệ thống",
            str(totals["total"]),
            str(totals["passed"]),
            str(totals["failed"]),
            str(totals["skipped"]),
            (
                f'{totals["passed"] / totals["total"]:.2%}'
                if totals["total"]
                else "N/A"
            ),
        ]
    )
    headers = ["Bộ kiểm thử", "Tổng test", "Pass", "Fail", "Bỏ qua", "Tỷ lệ đạt"]
    widths = [
        max(len(headers[index]), *(len(row[index]) for row in rows))
        for index in range(len(headers))
    ]
    border = "+-" + "-+-".join("-" * width for width in widths) + "-+"

    def format_row(row: list[str]) -> str:
        return "| " + " | ".join(
            value.ljust(widths[index]) for index, value in enumerate(row)
        ) + " |"

    print("\nTỔNG KẾT KIỂM THỬ UNITTEST")
    print(border)
    print(format_row(headers))
    print(border)
    for row in rows:
        print(format_row(row))
    print(border)
    print("Tỷ lệ đạt = Pass / Tổng test (test bỏ qua không tính là Pass).")


def run_all_suites() -> int:
    results: list[dict[str, Any]] = []
    for suite_key, (suite_name, _) in SUITES.items():
        print(f"Đang chạy bộ kiểm thử: {suite_name}...", flush=True)
        process = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), "--run-suite", suite_key],
            cwd=str(REPOSITORY_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        try:
            result = json.loads(process.stdout)
        except json.JSONDecodeError:
            result = {
                "name": suite_name,
                "total": 0,
                "passed": 0,
                "failed": 0,
                "skipped": 0,
                "execution_error": (
                    f"Tiến trình unittest kết thúc với mã {process.returncode}; "
                    f"{process.stderr.strip() or process.stdout.strip() or 'không có output'}"
                ),
                "details": "",
            }
        results.append(result)
        if result.get("execution_error"):
            print(f"Lỗi chạy {suite_name}: {result['execution_error']}")
        else:
            print(
                f"{suite_name}: {result['passed']} Pass, "
                f"{result['failed']} Fail, {result['skipped']} bỏ qua."
            )

    print_summary(results)
    has_errors = any(
        result.get("execution_error") or result["failed"] for result in results
    )
    if has_errors:
        for result in results:
            if result.get("execution_error") or result["failed"]:
                print(f"\nChi tiết {result['name']}:")
                if result.get("execution_error"):
                    print(result["execution_error"])
                if result.get("details"):
                    print(result["details"])
        return 1
    return 0


def main() -> int:
    if len(sys.argv) == 3 and sys.argv[1] == "--run-suite":
        suite_key = sys.argv[2]
        if suite_key not in SUITES:
            print(f"Unknown test suite: {suite_key}", file=sys.stderr)
            return 2
        return run_child(suite_key)
    return run_all_suites()


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
