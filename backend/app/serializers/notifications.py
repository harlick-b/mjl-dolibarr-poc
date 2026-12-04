from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class NotificationReadInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_version: int = Field(gt=0, strict=True)


class NotificationRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: Literal[
        "deadline",
        "assignment",
        "activity_review",
        "activity_correction",
        "activity_approved",
        "financial_review",
        "financial_correction",
        "financial_approved",
    ]
    id: str
    activity_id: str
    activity_reference: str
    activity_name: str
    approved_revision_id: str | None
    # The UI already receives the PTA label and activity context.
    pta_year: int = Field(exclude=True)
    planned_end: str | None
    # Scheduling uses this internally; the notification UI displays the
    # activity period instead.
    due_on: str | None = Field(exclude=True)
    pta_name: str | None = None
    project_name: str | None = None
    assigned_by: str | None = None
    stage: str | None = None
    reason: str | None = None
    handled_at: str | None = None
    request_kind: str | None = None
    # The UI links to the activity; the underlying financial request remains
    # available to internal validation and workflow code.
    request_id: str | None = Field(default=None, exclude=True)
    created_at: str
    read_at: str | None
    # Delivery state is retained internally for delivery/audit logic, but it is
    # not part of the notification contract consumed by the UI.
    email_status: str = Field(exclude=True)
    version: int


class NotificationList(BaseModel):
    model_config = ConfigDict(extra="forbid")

    object: Literal["list"]
    count: int
    data: list[NotificationRead]
    next: str | None
    previous: str | None
