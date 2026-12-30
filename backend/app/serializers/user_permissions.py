from typing import Literal

from pydantic import Field

from app.serializers.authentication import Input


class PermissionChanges(Input):
    expected_version: int = Field(gt=0, strict=True)
    role_version: int = Field(ge=0, strict=True)
    exceptions: dict[str, Literal["allow", "deny"]] = Field(max_length=100)


class UserPermission(Input):
    key: str
    label: str
    group: str
    role_allowed: bool
    allowed: bool
    reason: str
    dependencies: list[str]


class UserPermissions(Input):
    user_id: str
    full_name: str | None
    email: str
    identity_source: str
    role_name: str | None
    version: int
    role_version: int
    editable: bool
    exceptions: dict[str, Literal["allow", "deny"]]
    permissions: list[UserPermission]
