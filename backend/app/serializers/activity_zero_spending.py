from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ZeroSpendingInput(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ZeroSpendingSubmit(ZeroSpendingInput):
    expected_version: int = Field(gt=0, strict=True)
    expected_approved_revision_id: str = Field(max_length=36)
    reason: str = Field(min_length=1, max_length=4000)

    @field_validator("expected_approved_revision_id")
    @classmethod
    def uuid(cls, value: str) -> str:
        return str(UUID(value))

    @field_validator("reason", mode="before")
    @classmethod
    def reason_text(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class ZeroSpendingDecision(ZeroSpendingInput):
    expected_version: int = Field(gt=0, strict=True)
    decision: Literal["prevalidate", "approve", "return"]
    reason: str | None = Field(default=None, max_length=4000)

    @field_validator("reason", mode="before")
    @classmethod
    def reason_text(cls, value: object) -> object:
        return (value.strip() or None) if isinstance(value, str) else value


class ZeroSpendingCancellation(ZeroSpendingInput):
    expected_version: int = Field(gt=0, strict=True)
    reason: str = Field(min_length=1, max_length=4000)

    @field_validator("reason", mode="before")
    @classmethod
    def reason_text(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class ZeroSpendingCancellationRead(ZeroSpendingInput):
    actor_id: str = Field(exclude=True)
    occurred_at: str
    reason: str


class ZeroSpendingDecisionRead(ZeroSpendingInput):
    id: str
    stage: str
    outcome: str
    actor_id: str = Field(exclude=True)
    actor_name: str
    actor_role: str
    decided_at: str
    reason: str | None
    prevalidation_decision_id: str | None


class ZeroSpendingDeclarationRead(ZeroSpendingInput):
    id: str
    activity_id: str = Field(exclude=True)
    approved_revision_id: str = Field(exclude=True)
    reason: str
    state: str
    submitter_id: str = Field(exclude=True)
    submitted_at: str
    decisions: list[ZeroSpendingDecisionRead]
    cancellation: ZeroSpendingCancellationRead | None
    allowed_actions: list[str]


class ZeroSpendingMutationRead(ZeroSpendingDeclarationRead):
    activity_version: int


class ZeroSpendingList(ZeroSpendingInput):
    object: Literal["list"]
    count: int
    data: list[ZeroSpendingDeclarationRead]
    next: str | None
    previous: str | None
