
import pytest
from pydantic import ValidationError

from schemas.agent_response import AgentResponse


def test_valid_agent_response():
    result = AgentResponse(
        success=True,
        agent="research",
        agent_name="Research Agent",
        response="Research completed."
    )

    assert result.success is True
    assert result.agent == "research"
    assert result.response == "Research completed."


def test_default_agents_involved_is_empty():
    result = AgentResponse(
        success=True,
        response="Test response"
    )

    assert result.agents_involved == []


def test_multi_agent_response():
    result = AgentResponse(
        success=True,
        agent="research_then_task",
        agent_name="Research + Task Workflow",
        response="Combined result",
        agents_involved=["research", "task"],
        research_findings="Research findings",
        task_plan="Task plan"
    )

    assert result.agents_involved == ["research", "task"]
    assert result.research_findings == "Research findings"
    assert result.task_plan == "Task plan"


def test_missing_required_success_field():
    with pytest.raises(ValidationError):
        AgentResponse(response="Test response")


def test_missing_required_response_field():
    with pytest.raises(ValidationError):
        AgentResponse(success=True)
