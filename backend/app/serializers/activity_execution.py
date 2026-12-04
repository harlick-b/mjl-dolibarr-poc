from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ClosureInput(Input):
    expected_version: int = Field(gt=0, strict=True)


class ExecutionMutation(Input):
    action: Literal["record"]
    expected_version: int = Field(gt=0, strict=True)
    expected_approved_revision_id: str = Field(max_length=36)
    actual_spent: str | None = Field(
        default=None, max_length=19, pattern=r"^(0|[1-9][0-9]*)$"
    )
    execution_completed: bool | None = None
    progress: str | None = Field(
        default=None, max_length=3, pattern=r"^(?:100|[1-9]?[0-9])$"
    )
    execution_observation: str | None = Field(default=None, max_length=4000)
    correction_reason: str | None = Field(default=None, max_length=4000)

    @field_validator("expected_approved_revision_id")
    @classmethod
    def revision_uuid(cls, value: str) -> str:
        return str(UUID(value))

    @field_validator("execution_observation", mode="before")
    @classmethod
    def normalized_observation(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("correction_reason", mode="before")
    @classmethod
    def normalized_reason(cls, value: object) -> object:
        return (value.strip() or None) if isinstance(value, str) else value

    @model_validator(mode="after")
    def action_shape(self) -> "ExecutionMutation":
        if self.execution_completed is None or self.execution_observation is None:
            raise ValueError("Record requires its complete shape")
        return self


class Output(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ClosureOutput(Output):
    closed_by_id: str
    closed_by_name: str
    closed_at: str


class ExecutionHistoryRead(Output):
    id: str
    action: str
    actor_id: str
    occurred_at: str
    task_id: str
    subtask_id: str | None
    approved_revision_id: str
    approved_allocation: str
    before: dict[str, Any]
    after: dict[str, Any]
    correction_reason: str | None


class ExecutionHistoryList(Output):
    object: Literal["list"]
    count: int
    data: list[ExecutionHistoryRead]
    next: str | None
    previous: str | None


class ExecutionSubtaskOutput(Output):
    id: str
    name: str
    description: str = Field(exclude=True)
    approved_allocation: str
    weight: str
    planned_start: str
    planned_end: str
    progress: str
    execution_started_at: str | None
    execution_completed: bool
    actual_spent: str | None
    execution_observation: str
    allowed_actions: list[str]


class ExecutionTaskOutput(Output):
    id: str
    type_id: str
    type_label: str
    name: str
    description: str = Field(exclude=True)
    approved_allocation: str
    weight: str | None
    planned_start: str | None
    planned_end: str | None
    progress: str | None
    position: int = Field(exclude=True)
    execution_started_at: str | None
    execution_completed: bool
    actual_spent: str | None
    execution_observation: str
    variance: str | None = Field(exclude=True)
    allowed_actions: list[str]
    subtasks: list[ExecutionSubtaskOutput]


class VirementContextOutput(Output):
    disbursement_request_id: str | None
    disbursement_state: str | None
    amount: str | None
    authorized_amount: str | None
    transferred_amount: str | None
    current_request_id: str | None
    current_state: str | None
    can_submit: bool
    unavailable_reason: str | None
    confirmation_revision: int | None


class ExecutionDetailOutput(Output):
    id: str
    pta_id: str = Field(exclude=True)
    project_id: str = Field(exclude=True)
    project_name: str = Field(exclude=True)
    partner_name: str = Field(exclude=True)
    pta_name: str = Field(exclude=True)
    approved_revision_number: int = Field(exclude=True)
    agents: list[str] = Field(exclude=True)
    reference: str
    name: str
    description: str = Field(exclude=True)
    planned_start: str = Field(exclude=True)
    planned_end: str
    approved_allocation: str
    approved_revision_id: str
    version: int
    state: str
    closure: ClosureOutput | None
    closure_blockers: list[str]
    execution_paused: bool
    pause_reason: str | None
    mutation_unavailable_reason: str | None
    completed_tasks: int
    task_count: int
    progress: str | None
    works_completed: bool
    spending_total: str | None
    disbursement_remaining_amount: str | None
    disbursement_can_submit: bool
    balance: str | None
    required_reversement: str | None
    reversement_status: Literal["not_required", "required", "declared"] | None
    realization_status: Literal[
        "not_started", "in_progress", "completed_pending_validation", "validated"
    ]
    tasks: list[ExecutionTaskOutput]
    virement_context: VirementContextOutput
    allowed_actions: list[str]
