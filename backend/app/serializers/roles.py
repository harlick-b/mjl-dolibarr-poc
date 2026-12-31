from typing import Literal, Self

from pydantic import Field, field_validator, model_validator

from app.serializers.authentication import Input


class RoleCreate(Input):
    name: str = Field(min_length=1, max_length=200)
    source_id: str | None = Field(default=None, max_length=32)
    source_version: int | None = Field(default=None, ge=1)
    permissions: list[str] = Field(max_length=100)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Renseignez le nom du rôle.")
        return value

    @model_validator(mode="after")
    def source_pair(self) -> Self:
        if (self.source_id is None) != (self.source_version is None):
            raise ValueError("Le rôle source et sa version sont requis ensemble.")
        return self


class RoleUpdate(Input):
    expected_version: int = Field(ge=1)
    permissions: list[str] = Field(max_length=100)


class RoleVersion(Input):
    expected_version: int = Field(ge=1)


class RoleStatus(RoleVersion):
    active: bool


class RoleRead(Input):
    id: str
    name: str
    key: str
    profile: str
    native: bool
    active: bool
    version: int
    user_count: int
    pending_invitation_count: int
    permissions: list[str]
    allowed_actions: list[str]


class RoleList(Input):
    object: Literal["list"]
    count: int
    data: list[RoleRead]
    next: str | None
    previous: str | None


class PermissionRead(Input):
    key: str
    label: str
    group: str
    defaults: list[str]
    profiles: list[str]
    dependencies: list[str]


class RoleImpact(Input):
    version: int
    user_count: int
    exception_user_count: int
    added: list[str]
    removed: list[str]


class PermissionCatalogue(Input):
    permissions: list[PermissionRead]
