
from unittest.mock import Mock

import pytest

from agents.orchestrator import Orchestrator
from services.gemini_service import GeminiServiceError


class FakeMonitoring:
    def __init__(self):
        self.events = []

    def record_event(self, **kwargs):
        self.events.append(kwargs)


def build_orchestrator():
    orchestrator = Orchestrator.__new__(Orchestrator)

    orchestrator.monitoring = FakeMonitoring()
    orchestrator.available_routes = [
        "conversation",
        "research",
        "document",
        "task",
        "research_then_task"
    ]

    orchestrator.agents = {
        "research": Mock(name="research_agent"),
        "task": Mock(name="task_agent"),
        "conversation": Mock(name="conversation_agent"),
        "document": Mock(name="document_agent")
    }

    return orchestrator


def test_research_runs_before_task():
    orchestrator = build_orchestrator()
    execution_order = []

    def research(*args, **kwargs):
        execution_order.append("research")
        return "Research findings"

    def task(prompt):
        execution_order.append("task")
        assert "Research findings" in prompt
        return "Generated plan"

    orchestrator.agents["research"].conduct_research.side_effect = research
    orchestrator.agents["task"].create_plan.side_effect = task

    result = orchestrator.execute_research_then_task(
        "Research and plan a machine learning project."
    )

    assert execution_order == ["research", "task"]
    assert result["success"] is True
    assert result["agents_involved"] == ["research", "task"]
    assert result["research_findings"] == "Research findings"
    assert result["task_plan"] == "Generated plan"


def test_research_failure_prevents_task_execution():
    orchestrator = build_orchestrator()

    orchestrator.agents["research"].conduct_research.side_effect = (
        RuntimeError("Research failed")
    )

    with pytest.raises(RuntimeError):
        orchestrator.execute_research_then_task("Research a topic.")

    orchestrator.agents["task"].create_plan.assert_not_called()


def test_task_failure_does_not_return_success():
    orchestrator = build_orchestrator()

    orchestrator.agents["research"].conduct_research.return_value = (
        "Research findings"
    )

    orchestrator.agents["task"].create_plan.side_effect = (
        RuntimeError("Planning failed")
    )

    with pytest.raises(RuntimeError):
        orchestrator.execute_research_then_task("Research and plan.")

    
def test_gemini_error_is_propagated():
    orchestrator = build_orchestrator()

    orchestrator.classify_intent = Mock(
        side_effect=GeminiServiceError(
            "Gemini unavailable",
            status_code=503
        )
    )

    with pytest.raises(GeminiServiceError):
        orchestrator.handle_request("Explain machine learning.")

    assert orchestrator.monitoring.events[-1]["success"] is False


def test_invalid_empty_request_is_rejected():
    orchestrator = build_orchestrator()

    with pytest.raises(ValueError):
        orchestrator.handle_request("   ")
