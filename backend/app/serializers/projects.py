from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.planning.core.models import Project
from app.planning.core.service import allowed


def project_item(item: Project, role: str) -> dict[str, object]:
    return {
        "id": item.id,
        "partner_id": item.partner_id,
        "reference": item.reference,
        "name": item.name,
        "state": item.state,
        "version": item.version,
        "allowed_actions": allowed(role, resource="project", state=item.state),
    }


class ProjectCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    partner_id: str = Field(max_length=36)
    name: str = Field(min_length=1, max_length=200)

    @field_validator("name", mode="before")
    @classmethod
    def normalized_name(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class ProjectEdit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["edit"]
    name: str = Field(min_length=1, max_length=200)
    expected_version: int = Field(gt=0, strict=True)

    @field_validator("name", mode="before")
    @classmethod
    def normalized_name(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class ProjectClose(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["close"]
    expected_version: int = Field(gt=0, strict=True)


class ProjectRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    partner_id: str
    reference: str
    name: str
    state: Literal["active", "closed"]
    version: int
    allowed_actions: list[str]
    partner_name: str | None = None


class ProjectList(BaseModel):
    model_config = ConfigDict(extra="forbid")

    object: Literal["list"]
    count: int
    data: list[ProjectRead]
    next: str | None
    previous: str | None
