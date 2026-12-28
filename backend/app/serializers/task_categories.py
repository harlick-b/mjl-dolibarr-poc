from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.auth.permissions import EffectivePermissions
from app.planning.core.models import OperationType
from app.planning.core.service import allowed


def task_category_item(
    item: OperationType, role: str, *, permissions: EffectivePermissions | None = None
) -> dict[str, object]:
    return {
        "id": item.id,
        "label": item.label,
        "description": item.description,
        "active": item.active,
        "allowed_actions": (
            ["read", "create"] if permissions.allows("category.create") else ["read"]
        )
        if permissions is not None
        else allowed(role, resource="type"),
    }


class TaskCategoryWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=4000)

    @field_validator("label", mode="before")
    @classmethod
    def normalized_label(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("description", mode="before")
    @classmethod
    def normalized_description(cls, value: object) -> object:
        return (value.strip() or None) if isinstance(value, str) else value


class TaskCategoryRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    label: str
    description: str | None
    active: bool
    allowed_actions: list[str]


class TaskCategoryList(BaseModel):
    model_config = ConfigDict(extra="forbid")

    object: Literal["list"]
    count: int
    data: list[TaskCategoryRead]
    next: str | None
    previous: str | None
