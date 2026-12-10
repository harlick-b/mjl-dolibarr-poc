from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.serializers.activity_detail import (
    AmendmentPlanningProjection,
    ExpenseCorrectionItem,
    TaskOutput,
    TransferSourceOutput,
)


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SubmissionInput(Input):
    expected_version: int = Field(gt=0, strict=True)


class DecisionInput(Input):
    expected_version: int = Field(gt=0, strict=True)
    decision: Literal["prevalidate", "approve", "return"]
    reason: str | None = Field(default=None, max_length=4000)
    requested_amount: str | None = Field(
        default=None, max_length=19, pattern=r"^(?:0|[1-9][0-9]*)$"
    )

    @field_validator("reason", mode="before")
    @classmethod
    def normalized_reason(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class SnapshotIdentity(Input):
    id: str
    email: str
    role: Literal["AGENT_SAISIE", "AGENT_VERIFICATEUR", "VALIDATEUR_DEFINITIF"]


class SnapshotPartner(Input):
    id: str
    name: str


class SnapshotProject(Input):
    id: str
    reference: str
    name: str


class SnapshotPTA(Input):
    id: str | None
    year: int


class SnapshotActivity(Input):
    id: str
    reference: str


class SnapshotOperation(TaskOutput):
    type_label: str


class WithdrawalRevisionFacts(Input):
    id: str = Field(
        pattern=r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
    )
    reason: str = Field(min_length=1, max_length=4000)
    base_approved_revision_id: str = Field(
        pattern=r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
    )


class TransferRevisionFacts(Input):
    id: str
    reason: str = Field(min_length=1, max_length=4000)
    base_approved_revision_id: str
    source_pta: TransferSourceOutput
    target_year: int = Field(ge=2000, le=2200)


class ExpenseCorrectionFacts(Input):
    old_amount: str = Field(pattern=r"^(?:0|[1-9][0-9]*)$")
    new_amount: str = Field(pattern=r"^(?:0|[1-9][0-9]*)$")
    items: list[ExpenseCorrectionItem]
    operations_before: list[dict[str, str | bool]]
    operations_after: list[dict[str, str | bool]]
    excluded_reviewer_ids: list[str]


class RevisionSnapshot(Input):
    context_id: Literal["MJL"]
    partner: SnapshotPartner
    project: SnapshotProject
    pta: SnapshotPTA
    activity: SnapshotActivity
    name: str
    description: str
    planned_start: str
    planned_end: str
    allocation: str
    tasks: list[SnapshotOperation]
    agent_ids: list[str]
    agents: list[SnapshotIdentity]
    submitter: SnapshotIdentity
    submitted_at: str
    contributors: list[SnapshotIdentity]
    amendment_id: str | None = None
    amendment_reason: str | None = None
    base_approved_revision_id: str | None = None
    withdrawal: WithdrawalRevisionFacts | None = None
    transfer: TransferRevisionFacts | None = None
    content_fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")
    expense_correction: ExpenseCorrectionFacts | None = None

    @model_validator(mode="after")
    def transfer_pta_identity(self) -> "RevisionSnapshot":
        if (self.pta.id is None) != (self.transfer is not None):
            raise ValueError("PTA identity may be absent only for a transfer revision")
        return self


class AmendmentCancellationOutput(Input):
    reason: str
    actor_id: str = Field(exclude=True)
    occurred_at: str


class AmendmentDetailOutput(Input):
    id: str
    activity_id: str
    reason: str
    base_approved_revision_id: str
    opened_by_id: str
    opened_at: str
    status: Literal["active", "approved", "cancelled"]
    candidate: AmendmentPlanningProjection
    last_revision_id: str | None
    cancellation: AmendmentCancellationOutput | None


class RevisionDecisionOutput(Input):
    id: str
    stage: Literal["supervisor", "validator"]
    outcome: Literal["prevalidated", "approved", "returned"]
    actor_id: str = Field(exclude=True)
    actor_role: Literal["AGENT_VERIFICATEUR", "VALIDATEUR_DEFINITIF"]
    decided_at: str
    reason: str | None
    requested_amount: str | None
    prevalidation_revision_id: str | None


class RevisionOutput(Input):
    id: str
    activity_id: str
    revision_number: int
    fingerprint: str
    submitter_id: str
    submitted_at: str
    snapshot: RevisionSnapshot | None = None
    decisions: list[RevisionDecisionOutput]
    activity_version: int | None = None


class HistoryOutput(Input):
    id: str
    kind: Literal[
        "revision",
        "amendment_open",
        "amendment_cancel",
        "withdrawal_cancel",
        "transfer_cancel",
    ]
    occurred_at: str
    activity_id: str | None = None
    revision_number: int | None = None
    fingerprint: str | None = None
    submitter_id: str | None = None
    submitted_at: str | None = None
    decisions: list[RevisionDecisionOutput] = Field(default_factory=list)
    amendment_id: str | None = None
    withdrawal_id: str | None = None
    transfer_id: str | None = None
    reason: str | None = None
    actor_id: str | None = None


class DecisionOutput(Input):
    id: str
    stage: Literal["supervisor", "validator"]
    outcome: Literal["prevalidated", "approved", "returned"]
    actor_id: str = Field(exclude=True)
    actor_role: Literal["AGENT_VERIFICATEUR", "VALIDATEUR_DEFINITIF"]
    decided_at: str
    reason: str | None
    requested_amount: str | None
    prevalidation_revision_id: str | None
    activity_version: int
