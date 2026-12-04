from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.serializers.activity_execution import ClosureOutput


class PTAExecutionRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    project_name: str
    approved_revision_number: int = Field(exclude=True)
    id: str
    reference: str
    name: str
    planned_start: str
    planned_end: str
    approved_allocation: str
    approved_revision_id: str
    version: int
    state: str
    closure: ClosureOutput | None
    closure_blockers: list[str]
    reversement_status: Literal["not_required", "required", "declared"] | None
    execution_paused: bool
    pause_reason: str | None
    completed_tasks: int
    task_count: int
    progress: str | None
    works_completed: bool
    spending_total: str | None
    agents: list[str]


class PTAExecutionList(BaseModel):
    model_config = ConfigDict(extra="forbid")

    object: Literal["list"]
    count: int
    data: list[PTAExecutionRead]
    next: str | None
    previous: str | None


class PTAExecutionAgentRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    label: str


class PTAExecutionAgentList(BaseModel):
    model_config = ConfigDict(extra="forbid")

    object: Literal["list"]
    count: int
    data: list[PTAExecutionAgentRead]
    next: str | None
    previous: str | None
