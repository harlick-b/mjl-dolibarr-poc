"""Ministry role mapping from the OIDC client's verified access-token claims."""

from app.auth.keycloak_contract import KeycloakContractError, map_verified_identity
from app.auth.keycloak_oidc import TokenResult
from app.controllers.keycloak_login import SSOIdentity

ROLE_MAPPING = {
    "sigre_admin": "ADMIN_PLATEFORME",
    "sigre_agent_saisie": "AGENT_SAISIE",
    "sigre_agent_verificateur": "AGENT_VERIFICATEUR",
    "sigre_validateur_definitif": "VALIDATEUR_DEFINITIF",
}


def ministry_identity(token: TokenResult, *, client_id: str) -> SSOIdentity:
    claims = token.authorization
    realm = claims.get("realm_access", {})
    resources = claims.get("resource_access", {})
    if not isinstance(realm, dict) or not isinstance(resources, dict):
        raise KeycloakContractError("role_claims_invalid")
    client = resources.get(client_id, {})
    if not isinstance(client, dict):
        raise KeycloakContractError("role_claims_invalid")
    roles: set[str] = set()
    for source in (realm, client):
        values = source.get("roles", [])
        if not isinstance(values, list) or not all(
            isinstance(value, str) and value for value in values
        ):
            raise KeycloakContractError("role_claims_invalid")
        roles.update(values)
    # Reader/custom/unknown SIGRE roles must not be ignored alongside a valid role.
    if any(role.startswith("sigre_") and role not in ROLE_MAPPING for role in roles):
        raise KeycloakContractError("role_unsupported")
    identity = map_verified_identity(
        {
            "iss": token.identity["iss"],
            "sub": token.identity["sub"],
            "roles": list(roles),
        },
        expected_issuer=token.identity["iss"],
        required_base_role="sigre",
        role_mapping=ROLE_MAPPING,
        allow_waiting=True,
    )
    # Ministry identity is trusted by the approved integration decision. No linking
    # by email and no dependency on an optional email_verified mapper.
    return SSOIdentity(
        identity.issuer,
        identity.subject,
        token.identity["email"],
        identity.application_role,
        token.identity.get("name"),
    )
