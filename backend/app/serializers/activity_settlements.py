from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class VirementConfirmationDeclaration(Input):
    expected_version: int = Field(gt=0, strict=True)
    transfer_date: date
    note: str | None = Field(default=None, max_length=4000)

    @field_validator("note", mode="before")
    @classmethod
    def normalized_note(cls, value: object) -> object:
        return (value.strip() or None) if isinstance(value, str) else value


class VirementConfirmationCorrection(VirementConfirmationDeclaration):
    reason: str = Field(min_length=1, max_length=4000)

    @field_validator("reason", mode="before")
    @classmethod
    def normalized_reason(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class VirementConfirmationRead(Input):
    id: str
    activity_id: str
    request_id: str
    revision: int
    amount: str
    transfer_date: str
    note: str | None
    actor_id: str = Field(exclude=True)
    recorded_at: str
    correction_reason: str | None


class VirementConfirmationMutationRead(VirementConfirmationRead):
    activity_version: int


class VirementConfirmationHistoryRead(VirementConfirmationRead):
    actor_name: str


class VirementConfirmationList(Input):
    object: Literal["list"]
    count: int
    data: list[VirementConfirmationHistoryRead]
    next: str | None
    previous: str | None


class ReversementDeclaration(Input):
    expected_version: int = Field(gt=0, strict=True)
    return_date: date
    note: str | None = Field(default=None, max_length=4000)

    @field_validator("note", mode="before")
    @classmethod
    def normalized_note(cls, value: object) -> object:
        return (value.strip() or None) if isinstance(value, str) else value


class ReversementCorrection(ReversementDeclaration):
    reason: str = Field(min_length=1, max_length=4000)

    @field_validator("reason", mode="before")
    @classmethod
    def normalized_reason(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class ReversementRead(Input):
    id: str
    activity_id: str
    request_id: str
    reversement_request_id: str | None
    confirmation_id: str
    revision: int
    returned_amount: str
    return_date: str
    note: str | None
    actor_id: str = Field(exclude=True)
    recorded_at: str
    correction_reason: str | None


class ReversementMutationRead(ReversementRead):
    activity_version: int


class ReversementHistoryRead(ReversementRead):
    actor_name: str


class ReversementList(Input):
    object: Literal["list"]
    count: int
    data: list[ReversementHistoryRead]
    next: str | None
    previous: str | None
