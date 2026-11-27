from typing import Literal

from pydantic import BaseModel, ConfigDict


class AgentOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    email: str
    full_name: str | None


class AssignmentAgentList(BaseModel):
    model_config = ConfigDict(extra="forbid")

    object: Literal["list"]
    count: int
    data: list[AgentOutput]
    next: str | None
    previous: str | None
