
import json

from services.monitoring_service import MonitoringService


def test_monitoring_records_success_and_failure(tmp_path):
    log_file = tmp_path / "metrics.jsonl"
    monitoring = MonitoringService(log_file=log_file)

    monitoring.record_event(
        event_type="orchestrator_request",
        success=True,
        duration_ms=120,
        route="research",
        agents_involved=["research"]
    )

    monitoring.record_event(
        event_type="orchestrator_request",
        success=False,
        duration_ms=250,
        route="task",
        agents_involved=["task"],
        error_type="RuntimeError"
    )

    summary = monitoring.get_summary()

    assert summary["total_requests"] == 2
    assert summary["successful_requests"] == 1
    assert summary["failed_requests"] == 1
    assert summary["success_rate"] == 0.5
    assert summary["average_duration_ms"] == 185
    assert summary["route_distribution"] == {
        "research": 1,
        "task": 1
    }

    lines = log_file.read_text(encoding="utf-8").splitlines()

    assert len(lines) == 2
    assert json.loads(lines[0])["success"] is True
    assert json.loads(lines[1])["error_type"] == "RuntimeError"


def test_empty_monitoring_summary(tmp_path):
    monitoring = MonitoringService(
        log_file=tmp_path / "metrics.jsonl"
    )

    summary = monitoring.get_summary()

    assert summary["total_requests"] == 0
    assert summary["success_rate"] == 0
    assert summary["average_duration_ms"] == 0
