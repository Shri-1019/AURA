
import json
import logging
import threading
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger("aura.monitoring")


class MonitoringService:
    """Collects execution metrics without storing user prompts or responses."""

    def __init__(self, log_file=None):
        self.log_file = Path(
            log_file or Path(__file__).resolve().parents[1]
            / "logs" / "aura_metrics.jsonl"
        )

        self.lock = threading.Lock()
        self.events = []
        self.max_events = 1000

        self.log_file.parent.mkdir(parents=True, exist_ok=True)

    def record_event(
        self,
        event_type,
        success,
        duration_ms,
        route=None,
        agents_involved=None,
        error_type=None
    ):
        event = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event_type": event_type,
            "success": bool(success),
            "duration_ms": round(duration_ms, 2),
            "route": route,
            "agents_involved": agents_involved or [],
            "error_type": error_type
        }

        with self.lock:
            self.events.append(event)

            if len(self.events) > self.max_events:
                self.events = self.events[-self.max_events:]

            try:
                with self.log_file.open("a", encoding="utf-8") as file:
                    file.write(json.dumps(event) + "\n")
            except OSError:
                logger.exception("Could not write monitoring event.")

        logger.info("AURA metric: %s", event)
        return event

    def get_summary(self):
        with self.lock:
            events = list(self.events)

        total = len(events)
        successful = sum(event["success"] for event in events)
        failed = total - successful

        durations = [event["duration_ms"] for event in events]

        route_counts = Counter(
            event["route"] for event in events if event["route"]
        )

        return {
            "total_requests": total,
            "successful_requests": successful,
            "failed_requests": failed,
            "success_rate": round(
                successful / total, 4
            ) if total else 0,
            "average_duration_ms": round(
                sum(durations) / total, 2
            ) if total else 0,
            "route_distribution": dict(route_counts)
        }
