from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Output(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ActivityContext(Output):
    partner: str
    project_reference: str
    project: str
    year: int


class SubtaskItem(Output):
    name: str
    description: str
    allocation: str
    weight: str | None
    planned_start: str | None
    planned_end: str | None
    final_spending: str | None
    progress: str | None


class TaskItem(Output):
    name: str
    description: str
    allocation: str
    weight: str | None
    planned_start: str | None
    planned_end: str | None
    final_spending: str | None
    progress: str | None
    subtasks: list[SubtaskItem]


class FinalDecision(Output):
    kind: Literal["initial", "amendment", "transfer"]
    revision: int
    decided_at: str


class CompletedFinance(Output):
    approved_allocation: str
    final_spending: str | None
    zero_spending: bool
    confirmed_transfer_amount: str | None
    confirmed_transfer_date: str | None
    reversement_required: str
    reversement_amount: str | None
    reversement_date: str | None
    closed_at: str


class PartnerActivityDetail(Output):
    id: str
    reference: str
    name: str
    description: str
    planned_start: str
    planned_end: str
    allocation: str
    state: Literal["approved", "closed"]
    context: ActivityContext = Field(exclude=True)
    tasks: list[TaskItem]
    progress: str | None
    decisions: list[FinalDecision]
    finance: CompletedFinance | None
