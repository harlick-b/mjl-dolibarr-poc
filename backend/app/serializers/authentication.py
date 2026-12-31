from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


BusinessRole = Literal["AGENT_SAISIE", "AGENT_VERIFICATEUR", "VALIDATEUR_DEFINITIF"]
InvitableRole = Literal[
    "ADMIN_PLATEFORME",
    "AGENT_SAISIE",
    "AGENT_VERIFICATEUR",
    "VALIDATEUR_DEFINITIF",
]
Role = Literal[
    "ADMIN_PLATEFORME",
    "AGENT_SAISIE",
    "AGENT_VERIFICATEUR",
    "VALIDATEUR_DEFINITIF",
    "PARTENAIRE",
    "GARDE_DES_SCEAUX",
    "OBSERVATEUR",
]


class ErrorResponse(BaseModel):
    code: str
    message: str
    fields: list[dict[str, object]] | None = None


class SessionIdentity(BaseModel):
    permissions: list[str] = Field(default_factory=list)
    full_name: str | None = None
    id: str
    email: str
    role: str | None
    role_profile: str | None = None
    role_name: str | None = None
    application_access: bool = True
    identity_source: Literal["standard", "keycloak"] = "standard"


class Identity(SessionIdentity):
    partner_id: str | None = None


class Anonymous(BaseModel):
    state: Literal["anonymous"]
    csrf: str
    sso: Literal["disabled", "unavailable", "ready"] = "disabled"
    standard_login_enabled: bool = True


class Pending(BaseModel):
    state: Literal["pending"]
    csrf: str
    email: str
    standard_login_enabled: bool = True


class Verified(BaseModel):
    state: Literal["verified"]
    csrf: str
    user: SessionIdentity
    expires_at: datetime
    standard_login_enabled: bool = True


class Invited(BaseModel):
    email: str


class PasswordSet(BaseModel):
    state: Literal["password_set"]


class ChallengeSent(BaseModel):
    state: Literal["pending"]
    email: str | None = None


class RecoveryRequested(BaseModel):
    state: Literal["request_received"]


class PasswordReset(BaseModel):
    state: Literal["password_reset"]


class InvitationInput(Input):
    selector: str = Field(max_length=36)
    verifier: str = Field(max_length=128)


class Acceptance(InvitationInput):
    password: str = Field(max_length=128)
    confirmation: str = Field(max_length=128)


class Login(Input):
    email: str = Field(max_length=254)
    password: str = Field(max_length=128)


class Code(Input):
    code: str = Field(max_length=128)


class RecoveryRequest(Input):
    email: str = Field(max_length=254)


class RecoveryProof(Input):
    selector: str = Field(max_length=36)
    verifier: str = Field(max_length=128)


class RecoveryCompletion(RecoveryProof):
    password: str = Field(max_length=128)
    confirmation: str = Field(max_length=128)
