from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SubtaskInput(Input):
    id: str | None = Field(default=None, max_length=36)
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=4000)
    allocation: str = Field(min_length=1, max_length=19, pattern=r"^[1-9][0-9]*$")
    weight: str | None = Field(default=None, max_length=6)
    planned_start: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    planned_end: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")


class TaskInput(Input):
    id: str | None = Field(default=None, max_length=36)
    type_id: str | None = Field(default=None, max_length=36)
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=4000)
    allocation: str = Field(min_length=1, max_length=19, pattern=r"^[1-9][0-9]*$")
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
    planned_start: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    planned_end: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    allocation: str = Field(min_length=1, max_length=19, pattern=r"^[1-9][0-9]*$")
    tasks: list[TaskInput] = Field(min_length=1, max_length=100)

    @field_validator("name", "description", mode="before")
    @classmethod
    def normalized_text(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class DraftPlanningInput(Input):
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=4000)
    planned_start: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    planned_end: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    allocation: str | None = Field(
        default=None, max_length=19, pattern=r"^[1-9][0-9]*$"
    )
    tasks: list[TaskInput] = Field(default_factory=list, max_length=100)

    @field_validator("name", "description", mode="before")
    @classmethod
    def normalized_draft_text(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class ActivityCreate(DraftPlanningInput):
    request_key: str = Field(max_length=36)

    @field_validator("request_key")
    @classmethod
    def uuid_key(cls, value: str) -> str:
        return str(UUID(value))


class ActivityBriefCreate(Input):
    request_key: str = Field(max_length=36)
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=4000)
    planned_start: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    planned_end: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    agent_ids: list[str] = Field(min_length=1, max_length=100)

    @field_validator("name", "description", mode="before")
    @classmethod
    def normalized_text(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("request_key")
    @classmethod
    def uuid_key(cls, value: str) -> str:
        return str(UUID(value))

    @field_validator("agent_ids")
    @classmethod
    def distinct_agents(cls, values: list[str]) -> list[str]:
        normalized = [str(UUID(value)) for value in values]
        if len(set(normalized)) != len(normalized):
            raise ValueError("Duplicate Agent")
        return sorted(normalized)


class ActivityReplace(DraftPlanningInput):
    expected_version: int = Field(gt=0, strict=True)


def planning_payload(body: PlanningInput | DraftPlanningInput) -> dict[str, object]:
    return body.model_dump(mode="json", exclude={"expected_version", "request_key"})
