
from pydantic import BaseModel, Field


class AgentResponse(BaseModel):
    """Standardised and validated response from AURA agents."""

    success: bool

    agent: str | None = None
    agent_name: str | None = None

    response: str

    agents_involved: list[str] = Field(default_factory=list)

    research_findings: str | None = None
    task_plan: str | None = None
