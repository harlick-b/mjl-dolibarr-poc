from typing import Literal

from pydantic import BaseModel, ConfigDict


class Output(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ActorOutput(Output):
    id: str
    email: str
    full_name: str | None


class ActivityActorOutput(Output):
    full_name: str
    role: str | None


class ChangeOutput(Output):
    field: str
    before: str | None
    after: str | None


class ActivityOutput(Output):
    id: str
    reference: str
    name: str
    approved_revision_id: str | None


class AuditOutput(Output):
    id: int
    occurred_at: str
    action: str
    label: str
    outcome: str
    actor: ActorOutput | None
    activity: ActivityOutput | None
    changes: list[ChangeOutput]
    subject: str | None
    reason: str | None
    milestone: bool
    amendment_id: str | None
    revision_id: str | None
    facts: list[ChangeOutput]


class AuditList(Output):
    object: Literal["list"]
    count: int
    data: list[AuditOutput]
    next: str | None
    previous: str | None


class ActivityAuditOutput(Output):
    id: int
    occurred_at: str
    action: str
    label: str
    outcome: str
    actor: ActivityActorOutput | None
    changes: list[ChangeOutput]
    subject: str | None
    reason: str | None
    milestone: bool
    amendment_id: str | None
    revision_id: str | None
    facts: list[ChangeOutput]


class ActivityAuditList(Output):
    object: Literal["list"]
    count: int
    data: list[ActivityAuditOutput]
    next: str | None
    previous: str | None


class GroupContext(Output):
    id: str
    name: str


class ActivityGroupContext(Output):
    state: str
    current_revision_id: str | None
    approved_revision_id: str | None
    amendment_id: str | None
    withdrawal_id: str | None
    transfer_id: str | None


class AuditGroupOutput(Output):
    record_type: str
    record_id: str
    label: str
    name: str
    reference: str | None
    current_status: str | None
    current_status_label: str | None
    activity_context: ActivityGroupContext | None
    project: GroupContext | None
    pta: GroupContext | None
    activity: ActivityOutput | None
    latest_event: AuditOutput
    event_count: int


class AuditGroupList(Output):
    object: Literal["list"]
    count: int
    data: list[AuditGroupOutput]
    next: str | None
    previous: str | None


class AuditGroupEventList(Output):
    object: Literal["list"]
    count: int
    data: list[AuditOutput]
    next: str | None
    previous: str | None
