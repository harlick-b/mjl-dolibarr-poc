from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.serializers.assignment_agents import AgentOutput


class Output(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SubtaskOutput(Output):
    id: str
    name: str
    description: str
    allocation: str
    weight: str | None
    planned_start: str | None
    planned_end: str | None
    position: int


class TaskOutput(Output):
    id: str
    type_id: str | None
    type_label: str | None = None
    name: str
    description: str = ""
    allocation: str
    weight: str | None = None
    planned_start: str | None = None
    planned_end: str | None = None
    position: int
    subtasks: list[SubtaskOutput] = Field(default_factory=list)


class CorrectionOutput(Output):
    actor_id: str = Field(exclude=True)
    actor_role: Literal["AGENT_VERIFICATEUR", "VALIDATEUR_DEFINITIF"]
    reason: str
    requested_amount: str | None


class PlanningProjection(Output):
    name: str
    description: str
    planned_start: str
    planned_end: str
    allocation: str
    tasks: list[TaskOutput]


class AmendmentTaskOutput(TaskOutput):
    type_label: str | None = None


class AmendmentPlanningProjection(Output):
    name: str
    description: str
    planned_start: str | None
    planned_end: str | None
    allocation: str | None
    tasks: list[AmendmentTaskOutput]


class ExpenseCorrectionItem(Output):
    task_id: str
    subtask_id: str | None
    name: str
    old_amount: str
    new_amount: str


class AmendmentOutput(Output):
    id: str
    reason: str
    correction_amount: str | None = None
    expense_items: list[ExpenseCorrectionItem] = Field(default_factory=list)
    original_spending_amount: str | None = None


class ExpenseCorrectionPayment(Output):
    id: str
    amount: str
    state: str


class ExpenseCorrectionContext(Output):
    items: list[ExpenseCorrectionItem]
    payments: list[ExpenseCorrectionPayment]
    disbursement_pending: bool


class WithdrawalOutput(Output):
    id: str
    reason: str
    base_approved_revision_id: str
    current_revision_id: str
    status: Literal["pending", "withdrawn"]
    final_decision_at: str | None


class TransferSourceOutput(Output):
    id: str
    year: int


class TransferOutput(Output):
    id: str
    reason: str
    base_approved_revision_id: str
    source_pta: TransferSourceOutput
    target_year: int
    target_pta_id: str | None = None
    manual_dates: bool = False
    current_revision_id: str


class ActivityOutput(Output):
    id: str
    pta_id: str
    project_id: str
    reference: str
    name: str
    description: str
    planned_start: str | None
    planned_end: str | None
    allocation: str | None
    state: Literal[
        "draft",
        "amendment_draft",
        "submitted",
        "prevalidated",
        "returned_supervisor",
        "returned_validator",
        "approved",
        "withdrawn",
        "closed",
    ]
    version: int
    current_revision_id: str | None
    approved_revision_id: str | None
    approved_allocation: str | None
    approved: PlanningProjection | None
    candidate: AmendmentPlanningProjection | None
    amendment: AmendmentOutput | None
    withdrawal: WithdrawalOutput | None
    transfer: TransferOutput | None
    placement_year: int
    execution_paused: bool
    correction: CorrectionOutput | None
    tasks: list[TaskOutput]
    agent_ids: list[str]
    allowed_actions: list[str]
    closure: dict[str, str] | None


class ActivityDetailOutput(ActivityOutput):
    agent_ids: list[str] = Field(default_factory=list, exclude=True)
    expense_correction_context: ExpenseCorrectionContext | None = None
    agents: list[AgentOutput]
    creator: AgentOutput
    current_revision_number: int | None
    current_submitter: AgentOutput | None
    latest_decision_actor: AgentOutput | None
    project_name: str
    partner_name: str
    pta_name: str
