from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DisbursementSubmit(Input):
    expected_version: int = Field(gt=0, strict=True)
    expected_approved_revision_id: str = Field(max_length=36)
    amount: str = Field(pattern=r"^[1-9][0-9]*$")
    observation: str | None = Field(default=None, max_length=4000)

    @field_validator("expected_approved_revision_id")
    @classmethod
    def uuid(cls, value: str) -> str:
        return str(UUID(value))

    @field_validator("observation", mode="before")
    @classmethod
    def observation_text(cls, value: object) -> object:
        return (value.strip() or None) if isinstance(value, str) else value


class DisbursementDecision(Input):
    expected_version: int = Field(gt=0, strict=True)
    decision: Literal["prevalidate", "approve", "return"]
    reason: str | None = Field(default=None, max_length=4000)

    @field_validator("reason", mode="before")
    @classmethod
    def reason_text(cls, value: object) -> object:
        return (value.strip() or None) if isinstance(value, str) else value


class DisbursementCancellation(Input):
    expected_version: int = Field(gt=0, strict=True)
    reason: str = Field(min_length=1, max_length=4000)

    @field_validator("reason", mode="before")
    @classmethod
    def reason_text(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class AttachmentRead(Input):
    name: str
    media_type: str
    size: int


class DecisionRead(Input):
    id: str
    stage: str
    outcome: str
    actor_id: str = Field(exclude=True)
    actor_name: str
    actor_role: str
    decided_at: str
    reason: str | None
    prevalidation_decision_id: str | None


class CancellationRead(Input):
    actor_id: str = Field(exclude=True)
    occurred_at: str
    reason: str


class DisbursementRead(Input):
    id: str
    activity_id: str
    approved_revision_id: str = Field(exclude=True)
    amount: str
    observation: str | None
    attachment: AttachmentRead | None
    state: str
    submitter_id: str = Field(exclude=True)
    submitter_name: str
    submitted_at: str
    cancellation: CancellationRead | None
    decisions: list[DecisionRead]
    allowed_actions: list[str]


class DisbursementMutationRead(DisbursementRead):
    activity_version: int


class DisbursementList(Input):
    object: Literal["list"]
    count: int
    data: list[DisbursementRead]
    next: str | None
    previous: str | None
