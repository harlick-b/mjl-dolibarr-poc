from datetime import datetime
from typing import Literal

from pydantic import Field, field_validator, model_validator

from app.auth.policy import normalize_email, normalize_full_name
from app.serializers.authentication import (
    Identity,
    Input,
)


class InvitationSummary(Input):
    id: str
    state: Literal["prepared", "delivered", "revoked"]
    delivery_status: Literal["delivered", "failed", "unconfirmed"]
    expires_at: datetime
    version: int
    allowed_actions: list[Literal["resend", "revoke"]]


class UserItem(Identity):
    full_name: str | None
    state: Literal["pending", "active", "inactive"]
    version: int
    invitation: InvitationSummary | None = None
    partner_name: str | None = None
    allowed_actions: list[str] = Field(default_factory=list)


class InvitationItem(Input):
    id: str
    email: str
    full_name: str | None
    role: str | None
    state: Literal["prepared", "delivered", "consumed", "revoked"]
    delivery_status: Literal["delivered", "failed", "unconfirmed"]
    expires_at: datetime
    version: int
    allowed_actions: list[Literal["resend", "revoke"]]


class Users(Input):
    items: list[UserItem]
    total: int
    page: int
    size: int


class Invitations(Input):
    items: list[InvitationItem]
    total: int
    page: int
    size: int


class Invite(Input):
    email: str = Field(max_length=254)
    full_name: str = Field(max_length=200)
    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    role: str | None = Field(default=None, max_length=32)
    partner_id: str | None = Field(default=None, max_length=36)

    @field_validator("email")
    @classmethod
    def normalized_email(cls, value: str) -> str:
        return normalize_email(value)

    @field_validator("full_name")
    @classmethod
    def normalized_full_name(cls, value: str) -> str:
        return normalize_full_name(value)

    @model_validator(mode="after")
    def binding_matches_role(self) -> "Invite":
        if self.first_name is not None or self.last_name is not None:
            if not self.first_name or not self.last_name:
                raise ValueError("Both names are required")
            self.first_name = normalize_full_name(self.first_name)
            self.last_name = normalize_full_name(self.last_name)
            if self.full_name != f"{self.first_name} {self.last_name}":
                raise ValueError("Names must match")
        if self.partner_id is not None:
            raise ValueError("Use the separate partner association action")
        return self


class Version(Input):
    expected_version: int = Field(gt=0, strict=True)


class RoleChange(Version):
    role: str = Field(min_length=1, max_length=32)


class Deactivation(Version):
    deactivate: bool = Field(strict=True)

    @field_validator("deactivate")
    @classmethod
    def only_deactivate(cls, value: bool) -> bool:
        if not value:
            raise ValueError("Only deactivation is supported")
        return value


class UserFilters(Input):
    page: int = Field(default=1, ge=1, le=1000000)
    size: int = Field(default=20, ge=1, le=50)
    q: str = Field(default="", max_length=200)
    email: str = Field(default="", max_length=254)
    role: str | None = Field(default=None, min_length=1, max_length=32)
    state: Literal["pending", "active", "inactive"] | None = None
    identity_source: Literal["standard", "keycloak"] | None = None
    application_access: bool | None = None


class PartnerLink(Version):
    partner_id: str = Field(min_length=1, max_length=36)


class InvitationFilters(Input):
    page: int = Field(default=1, ge=1, le=1000000)
    size: int = Field(default=20, ge=1, le=50)
    email: str = Field(default="", max_length=254)
    state: Literal["prepared", "delivered", "consumed", "revoked"] | None = None


class ApplicationAccess(Version):
    application_access: bool = Field(strict=True)


class PartnerOption(Input):
    id: str
    name: str


class PartnerOptions(Input):
    object: Literal["list"]
    count: int
    data: list[PartnerOption]
    next: str | None
    previous: str | None
