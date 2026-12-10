from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Submit(Input):
    expected_version: int = Field(gt=0, strict=True)
    expected_approved_revision_id: str = Field(min_length=1, max_length=36)
    observation: str | None = Field(default=None, max_length=4000)

    @field_validator("observation", mode="before")
    @classmethod
    def normalize(cls, value: object) -> object:
        return (value.strip() or None) if isinstance(value, str) else value


class Decision(Input):
    expected_version: int = Field(gt=0, strict=True)
    decision: Literal["prevalidate", "approve", "return"]
    reason: str | None = Field(default=None, max_length=4000)

    @field_validator("reason", mode="before")
    @classmethod
    def normalize(cls, value: object) -> object:
        return (value.strip() or None) if isinstance(value, str) else value


class Cancellation(Input):
    expected_version: int = Field(gt=0, strict=True)
    reason: str = Field(min_length=1, max_length=4000)

    @field_validator("reason", mode="before")
    @classmethod
    def normalize_reason(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class RequestRead(Input):
    id: str
    activity_id: str = Field(exclude=True)
    approved_revision_id: str = Field(exclude=True)
    amount: str
    state: str
    submitter_id: str = Field(exclude=True)
    submitted_at: str
    observation: str | None
    attachment: dict[str, object] | None
    snapshot: dict[str, object] = Field(exclude=True)
    decisions: list[dict[str, object]]
    cancellation: dict[str, object] | None
    allowed_actions: list[str]


class MutationRead(RequestRead):
    activity_version: int


class List(Input):
    allowed_actions: list[str]
    pending: list[dict[str, str]]
    activity_version: int
    approved_revision_id: str | None
    object: Literal["list"]
    count: int
    data: list[RequestRead]
    next: str | None
    previous: str | None
