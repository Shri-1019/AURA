
import json
import subprocess
import sys
import time
from pathlib import Path

import requests

BASE_DIR = Path(__file__).resolve().parent
REPORT_PATH = BASE_DIR / "phase2_validation_report.json"

results = []


def record(name, passed, details=""):
    results.append({
        "check": name,
        "status": "PASS" if passed else "FAIL",
        "details": details
    })
    symbol = "PASS" if passed else "FAIL"
    print(f"[{symbol}] {name}: {details}")


def check_url(name, url):
    try:
        response = requests.get(url, timeout=8)
        record(
            name,
            response.status_code == 200,
            f"HTTP {response.status_code}"
        )
        return response
    except requests.RequestException as error:
        record(name, False, str(error))
        return None


def main():
    print("\n===== AURA PHASE 2 VALIDATION =====\n")

    # 1. Backend health
    backend = check_url(
        "Backend health",
        "http://127.0.0.1:8000/"
    )

    if backend is not None and backend.status_code == 200:
        try:
            data = backend.json()
            record(
                "Backend response structure",
                data.get("status") == "Running",
                str(data)
            )
        except ValueError:
            record("Backend response structure", False, "Invalid JSON")

    # 2. Monitoring endpoint
    metrics = check_url(
        "Monitoring metrics endpoint",
        "http://127.0.0.1:8000/api/metrics"
    )

    if metrics is not None and metrics.status_code == 200:
        try:
            data = metrics.json()
            required = {
                "total_requests",
                "successful_requests",
                "failed_requests",
                "success_rate",
                "average_duration_ms"
            }
            record(
                "Monitoring response structure",
                required.issubset(data.keys()),
                f"Returned fields: {list(data.keys())}"
            )
        except ValueError:
            record("Monitoring response structure", False, "Invalid JSON")

    # 3. Frontend availability
    check_url(
        "Frontend availability",
        "http://localhost:5173/"
    )

    # 4. Routing dataset validation
    dataset_path = BASE_DIR / "evaluation" / "routing_dataset.json"

    try:
        with dataset_path.open("r", encoding="utf-8") as file:
            dataset = json.load(file)

        valid_routes = {
            "conversation",
            "research",
            "document",
            "task",
            "research_then_task"
        }

        valid_examples = (
            isinstance(dataset, list)
            and len(dataset) > 0
            and all(
                isinstance(item, dict)
                and isinstance(item.get("request"), str)
                and item.get("request").strip()
                and item.get("expected_route") in valid_routes
                for item in dataset
            )
        )

        record(
            "Routing dataset validation",
            valid_examples,
            f"{len(dataset)} examples found"
        )

    except (OSError, json.JSONDecodeError, TypeError) as error:
        record("Routing dataset validation", False, str(error))

    # 5. Automated test suite
    print("\nRunning automated tests...\n")

    test_process = subprocess.run(
        [sys.executable, "-m", "pytest", "-v"],
        cwd=BASE_DIR,
        text=True
    )

    record(
        "Automated backend test suite",
        test_process.returncode == 0,
        f"Pytest exit code: {test_process.returncode}"
    )

    # 6. Save report
    passed = sum(item["status"] == "PASS" for item in results)
    failed = len(results) - passed

    report = {
        "project": "AURA",
        "phase": "Phase 2",
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "summary": {
            "total_checks": len(results),
            "passed": passed,
            "failed": failed
        },
        "results": results
    }

    REPORT_PATH.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("\n===== VALIDATION SUMMARY =====")
    print(f"Total checks : {len(results)}")
    print(f"Passed       : {passed}")
    print(f"Failed       : {failed}")
    print(f"Report saved : {REPORT_PATH}")

    if failed:
        print("\nSome checks failed. We will investigate them before proceeding.")
        sys.exit(1)

    print("\nAll Phase 2 validation checks passed.")


if __name__ == "__main__":
    main()
