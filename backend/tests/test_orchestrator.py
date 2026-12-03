
from unittest.mock import MagicMock

import pytest

from agents.orchestrator import Orchestrator


@pytest.fixture
def orchestrator():
    # Avoid creating a real Gemini client.
    instance = Orchestrator.__new__(Orchestrator)

    instance.name = "AURA Orchestrator"

    instance.available_routes = [
        "conversation",
        "research",
        "document",
        "task",
        "research_then_task"
    ]

    instance.available_agents = [
        "conversation",
        "research",
        "document",
        "task"
    ]

    instance.gemini_service = MagicMock()

    # Provide a fake monitoring service for testing.
    instance.monitoring = MagicMock()

    instance.agents = {
        "research": MagicMock(),
        "task": MagicMock()
    }

    return instance


def test_valid_route(orchestrator):
    assert orchestrator.validate_route("research") is True


def test_invalid_route(orchestrator):
    assert orchestrator.validate_route("unknown") is False


def test_create_structured_result(orchestrator):
    result = orchestrator.create_result(
        success=True,
        agent="research",
        agent_name="Research Agent",
        response="Test result"
    )

    assert result["success"] is True
    assert result["agent"] == "research"
    assert result["response"] == "Test result"


def test_research_then_task_delegation(orchestrator):
    orchestrator.agents["research"].conduct_research.return_value = (
        "Machine learning research findings"
    )

    orchestrator.agents["task"].create_plan.return_value = (
        "A 30-day learning roadmap"
    )

    result = orchestrator.execute_research_then_task(
        "Research machine learning and create a roadmap."
    )

    # Verify both agents executed.
    orchestrator.agents["research"].conduct_research.assert_called_once()
    orchestrator.agents["task"].create_plan.assert_called_once()

    # Verify research findings were passed to the Task Agent.
    planning_request = (
        orchestrator.agents["task"].create_plan.call_args.args[0]
    )

    assert "Machine learning research findings" in planning_request

    # Verify final structured result.
    assert result["success"] is True
    assert result["agents_involved"] == ["research", "task"]

    assert result["research_findings"] == (
        "Machine learning research findings"
    )

    assert result["task_plan"] == "A 30-day learning roadmap"

    # Verify both agent executions were monitored.
    assert orchestrator.monitoring.record_event.call_count == 2


def test_empty_user_message(orchestrator):
    with pytest.raises(ValueError):
        orchestrator.handle_request("")
