from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class FundingInput(BaseModel):
    model_config = ConfigDict(extra="forbid")


class FundingSubmit(FundingInput):
    expected_version: int = Field(gt=0, strict=True)
    expected_approved_revision_id: str = Field(max_length=36)

    @field_validator("expected_approved_revision_id")
    @classmethod
    def uuid(cls, value: str) -> str:
        return str(UUID(value))


class FundingDecisionInput(FundingInput):
    expected_version: int = Field(gt=0, strict=True)
    decision: Literal["prevalidate", "approve", "return"]
    reason: str | None = Field(default=None, max_length=4000)

    @field_validator("reason", mode="before")
    @classmethod
    def reason_text(cls, value: object) -> object:
        return (value.strip() or None) if isinstance(value, str) else value


class FundingCancellation(FundingInput):
    expected_version: int = Field(gt=0, strict=True)
    reason: str = Field(min_length=1, max_length=4000)

    @field_validator("reason", mode="before")
    @classmethod
    def reason_text(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class FundingDecisionRead(FundingInput):
    id: str
    stage: str
    outcome: str
    actor_id: str = Field(exclude=True)
    actor_name: str
    actor_role: str
    decided_at: str
    reason: str | None
    prevalidation_decision_id: str | None


class FundingCancellationRead(FundingInput):
    actor_id: str = Field(exclude=True)
    occurred_at: str
    reason: str


class FundingRequestRead(FundingInput):
    id: str
    activity_id: str
    approved_revision_id: str
    amount: str
    state: str
    submitter_id: str = Field(exclude=True)
    submitted_at: str
    snapshot: dict[str, object]
    cancellation: FundingCancellationRead | None
    decisions: list[FundingDecisionRead]
    allowed_actions: list[str]


class FundingMutationRead(FundingRequestRead):
    activity_version: int


class FundingList(FundingInput):
    allowed_actions: list[str]
    pending: list[dict[str, str]]
    activity_version: int
    approved_revision_id: str | None
    object: Literal["list"]
    count: int
    data: list[FundingRequestRead]
    next: str | None
    previous: str | None
