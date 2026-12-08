from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.serializers.activity_revision import SubmissionInput


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SubtaskInput(Input):
    id: str | None = Field(default=None, max_length=36)
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=4000)
    allocation: str = Field(min_length=1, max_length=19, pattern=r"^(?:0|[1-9][0-9]*)$")
    weight: str | None = Field(default=None, max_length=6)
    planned_start: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    planned_end: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")


class TaskInput(Input):
    id: str | None = Field(default=None, max_length=36)
    type_id: str | None = Field(default=None, max_length=36)
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=4000)
    allocation: str = Field(min_length=1, max_length=19, pattern=r"^(?:0|[1-9][0-9]*)$")
    weight: str | None = Field(default=None, max_length=6)
    planned_start: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    planned_end: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    subtasks: list[SubtaskInput] = Field(default_factory=list, max_length=100)

    @field_validator("name", mode="before")
    @classmethod
    def normalized_name(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class PlanningInput(Input):
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=4000)
    planned_start: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    planned_end: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    allocation: str | None = Field(
        default=None, max_length=19, pattern=r"^(?:0|[1-9][0-9]*)$"
    )
    tasks: list[TaskInput] = Field(default_factory=list, max_length=100)

    @field_validator("name", "description", mode="before")
    @classmethod
    def normalized_text(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


def planning_payload(body: PlanningInput) -> dict[str, object]:
    return body.model_dump(mode="json", exclude={"expected_version", "request_key"})


class AssignmentReplace(Input):
    expected_version: int = Field(gt=0, strict=True)
    agent_ids: list[str] = Field(min_length=1, max_length=100)

    @field_validator("agent_ids")
    @classmethod
    def distinct_ids(cls, values: list[str]) -> list[str]:
        normalized = [str(UUID(value)) for value in values]
        if len(set(normalized)) != len(normalized):
            raise ValueError("Duplicate Agent")
        return normalized


class AmendmentReasonInput(SubmissionInput):
    expected_approved_revision_id: str = Field(max_length=36)
    reason: str = Field(min_length=1, max_length=4000)

    @field_validator("expected_approved_revision_id")
    @classmethod
    def approved_uuid(cls, value: str) -> str:
        return str(UUID(value))

    @field_validator("reason", mode="before")
    @classmethod
    def normalized_reason(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class ExpenseChangeInput(Input):
    task_id: str = Field(max_length=36)
    subtask_id: str | None = Field(default=None, max_length=36)
    amount: str = Field(max_length=19, pattern=r"^(?:0|[1-9][0-9]*)$")


class AmendmentInput(AmendmentReasonInput):
    expense_changes: list[ExpenseChangeInput] | None = Field(
        default=None, min_length=1, max_length=1000
    )


class WithdrawalInput(AmendmentReasonInput):
    withdrawal_id: str | None = Field(default=None, max_length=36)
    expected_revision_id: str | None = Field(default=None, max_length=36)

    @field_validator("withdrawal_id", "expected_revision_id")
    @classmethod
    def optional_uuid(cls, value: str | None) -> str | None:
        return str(UUID(value)) if value is not None else None


class WithdrawalCancellationInput(AmendmentReasonInput):
    expected_revision_id: str = Field(max_length=36)

    @field_validator("expected_revision_id")
    @classmethod
    def revision_uuid(cls, value: str) -> str:
        return str(UUID(value))


class TransferSubtaskDates(Input):
    id: str = Field(max_length=36)
    planned_start: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    planned_end: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")

    @field_validator("id")
    @classmethod
    def identifier_uuid(cls, value: str) -> str:
        return str(UUID(value))

    @model_validator(mode="after")
    def complete_date_pair(self) -> "TransferSubtaskDates":
        if (self.planned_start is None) != (self.planned_end is None):
            raise ValueError("Transfer dates must be a complete pair")
        return self


class TransferTaskDates(TransferSubtaskDates):
    subtasks: list[TransferSubtaskDates] = Field(max_length=100)


class TransferInput(AmendmentReasonInput):
    # The destination PTA is independent of the start year. The transfer rules
    # preserve the approved start once execution exists; otherwise it may move.
    planned_start: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    planned_end: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    tasks: list[TransferTaskDates] = Field(max_length=100)
    target_pta_id: str | None = Field(default=None, max_length=36)
    transfer_id: str | None = Field(default=None, max_length=36)
    expected_revision_id: str | None = Field(default=None, max_length=36)

    @field_validator("transfer_id", "expected_revision_id", "target_pta_id")
    @classmethod
    def optional_uuid(cls, value: str | None) -> str | None:
        return str(UUID(value)) if value is not None else None


class TransferCancellationInput(WithdrawalCancellationInput):
    pass


class ListOutput[Item](Input):
    object: Literal["list"]
    count: int
    data: list[Item]
    next: str | None
    previous: str | None
