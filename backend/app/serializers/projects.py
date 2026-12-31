from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.auth.permissions import EffectivePermissions
from app.planning.core.models import Project
from app.planning.core.service import allowed


def project_item(
    item: Project, role: str, *, permissions: EffectivePermissions | None = None
) -> dict[str, object]:
    return {
        "id": item.id,
        "partner_id": item.partner_id,
        "reference": item.reference,
        "name": item.name,
        "state": item.state,
        "version": item.version,
        "allowed_actions": allowed(
            role, resource="project", state=item.state, permissions=permissions
        ),
    }


class ProjectCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    partner_id: str = Field(max_length=36)
    name: str = Field(min_length=1, max_length=200)
    supervisor_ids: list[str] = Field(default_factory=list, max_length=100)
    supervisor_recipient_id: str | None = Field(default=None, max_length=36)

    @field_validator("name", mode="before")
    @classmethod
    def normalized_name(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class ProjectEdit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["edit"]
    name: str = Field(min_length=1, max_length=200)
    expected_version: int = Field(gt=0, strict=True)
    supervisor_id: str | None = Field(default=None, max_length=36)
    validator_recipient_id: str | None = Field(default=None, max_length=36)
    expected_reviewer_version: int | None = Field(default=None, gt=0, strict=True)
    supervisor_ids: list[str] | None = Field(default=None, max_length=100)
    supervisor_recipient_id: str | None = Field(default=None, max_length=36)

    @field_validator("supervisor_ids")
    @classmethod
    def non_null_memberships(cls, value: list[str] | None) -> list[str]:
        if value is None:
            raise ValueError("Use an empty list to remove assignments")
        return value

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
    supervisor_id: str | None = None
    supervisor_ids: list[str] = Field(default_factory=list)
    supervisor_recipient_id: str | None = None
    allowed_actions: list[str]
    partner_name: str | None = None


class ProjectListRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    reference: str
    name: str
    state: Literal["active", "closed"]
    version: int
    supervisor_id: str | None = None
    supervisor_ids: list[str] = Field(default_factory=list)
    supervisor_recipient_id: str | None = None
    allowed_actions: list[str]
    partner_name: str | None = None


class ProjectContextRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    partner_name: str | None = None


class ProjectList(BaseModel):
    model_config = ConfigDict(extra="forbid")

    object: Literal["list"]
    count: int
    data: list[ProjectListRead]
    next: str | None
    previous: str | None


class ReviewerOption(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    full_name: str | None
    eligible: bool = True


class ReviewerOptions(BaseModel):
    model_config = ConfigDict(extra="forbid")

    supervisors: list[ReviewerOption]
    validators: list[ReviewerOption]
    validator_recipient_id: str | None
    reviewer_version: int


class ReviewerSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    supervisor_id: str | None
    validator_recipient_id: str | None
    expected_project_version: int = Field(gt=0, strict=True)
    expected_reviewer_version: int = Field(gt=0, strict=True)
