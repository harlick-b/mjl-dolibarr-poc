from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.auth.permissions import EffectivePermissions
from app.planning.core.models import Partner
from app.planning.core.service import allowed


def partner_item(
    item: Partner,
    role: str,
    *,
    include_logo_metadata: bool = False,
    permissions: EffectivePermissions | None = None,
) -> dict[str, object]:
    payload: dict[str, object] = {
        "description": item.description,
        "id": item.id,
        "name": item.name,
        "active": item.active,
        "allowed_actions": allowed(role, resource="partner", permissions=permissions),
    }
    if include_logo_metadata:
        payload.update(
            {
                "has_logo": item.logo_byte_size is not None,
                "logo_version": item.logo_version,
            }
        )
    return payload


class PartnerWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=4000)

    @field_validator("name", mode="before")
    @classmethod
    def normalized_name(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("description", mode="before")
    @classmethod
    def normalized_description(cls, value: object) -> object:
        return (value.strip() or None) if isinstance(value, str) else value


class PartnerUpdate(PartnerWrite):
    expected: PartnerWrite


class PartnerRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: str | None
    id: str
    name: str
    active: bool
    allowed_actions: list[str]
    project_count: int | None = None
    has_logo: bool = False
    logo_version: int | None = None


class PartnerList(BaseModel):
    model_config = ConfigDict(extra="forbid")

    object: Literal["list"]
    count: int
    data: list[PartnerRead]
    next: str | None
    previous: str | None
