"""Pure contract checks for a verified Keycloak identity.

This module does not fetch, decode or trust tokens. OIDC verification and claim
extraction belong to the later login slice. Callers must pass claims that have
already passed signature, issuer, audience, expiry and nonce checks.
"""

from collections.abc import Mapping
from dataclasses import dataclass

APP_ROLES = frozenset(
    {
        "ADMIN_PLATEFORME",
        "AGENT_SAISIE",
        "AGENT_VERIFICATEUR",
        "VALIDATEUR_DEFINITIF",
    }
)


class KeycloakContractError(ValueError):
    """The verified identity does not satisfy the application contract."""


@dataclass(frozen=True)
class KeycloakIdentity:
    issuer: str
    subject: str
    application_role: str | None


def map_verified_identity(
    claims: Mapping[str, object],
    *,
    expected_issuer: str,
    required_base_role: str,
    role_mapping: Mapping[str, str],
    allow_waiting: bool = False,
) -> KeycloakIdentity:
    """Map verified claims to exactly one existing application business role."""
    issuer = claims.get("iss")
    subject = claims.get("sub")
    roles = claims.get("roles")
    if (
        not isinstance(expected_issuer, str)
        or not expected_issuer
        or not isinstance(issuer, str)
        or issuer != expected_issuer
    ):
        raise KeycloakContractError("issuer_invalid")
    if not isinstance(subject, str) or not subject.strip():
        raise KeycloakContractError("subject_missing")
    if not isinstance(roles, list):
        raise KeycloakContractError("roles_missing")
    if not all(isinstance(role, str) and role for role in roles):
        raise KeycloakContractError("roles_invalid")
    if not isinstance(required_base_role, str) or not required_base_role:
        raise KeycloakContractError("base_role_invalid")
    if required_base_role not in roles:
        raise KeycloakContractError("application_access_missing")
    if any(
        marker in role.casefold()
        for role in roles
        for marker in ("partner", "partenaire")
    ):
        raise KeycloakContractError("partner_role_forbidden")

    mapped_roles = {
        role_mapping[role]
        for role in roles
        if role != required_base_role and role in role_mapping
    }
    if not mapped_roles and allow_waiting:
        return KeycloakIdentity(issuer, subject, None)
    if not mapped_roles or not mapped_roles <= APP_ROLES:
        raise KeycloakContractError("business_role_missing")
    if len(mapped_roles) != 1:
        raise KeycloakContractError("multiple_business_roles")
    return KeycloakIdentity(issuer, subject, next(iter(mapped_roles)))
