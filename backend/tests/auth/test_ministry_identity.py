"""The production mapping consumes verified provider facts, never browser input."""

import pytest

from app.auth.keycloak_oidc import TokenResult
from app.auth.ministry_identity import ministry_identity


def test_confirmed_agent_is_mapped_without_requiring_email_verified():
    result = ministry_identity(
        TokenResult(
            identity={
                "iss": "https://sso.example.test/realms/Justice",
                "sub": "person",
                "email": "agent@example.test",
                "name": "Ministry Agent",
            },
            access_token="",
            refresh_token="",
            id_token="",
            expires_at=100,
            authorization={"realm_access": {"roles": ["sigre", "sigre_agent_saisie"]}},
        ),
        client_id="finex",
    )
    assert result.role == "AGENT_SAISIE"
    assert result.email == "agent@example.test"


@pytest.mark.parametrize(
    "roles",
    [
        ["sigre", "sigre_admin", "sigre_agent_saisie"],
        ["sigre", "sigre_admin", "sigre_gs"],
        ["sigre", "sigre_obs"],
        ["sigre", "sigre_ptf"],
        ["sigre", "sigre_custom"],
        ["sigre_admin"],
    ],
)
def test_unsupported_conflicting_or_unadmitted_roles_deny(roles):
    with pytest.raises(ValueError):
        ministry_identity(
            TokenResult(
                identity={
                    "iss": "issuer",
                    "sub": "person",
                    "email": "person@example.test",
                },
                access_token="",
                refresh_token="",
                id_token="",
                expires_at=100,
                authorization={"realm_access": {"roles": roles}},
            ),
            client_id="finex",
        )


@pytest.mark.parametrize(
    "claims",
    [
        {"realm_access": None},
        {"resource_access": []},
        {"realm_access": {"roles": "sigre"}},
        {"realm_access": {"roles": ["sigre", None]}},
        {"resource_access": {"other-client": {"roles": ["sigre", "sigre_admin"]}}},
    ],
)
def test_malformed_roles_and_another_clients_roles_never_grant_access(claims):
    with pytest.raises(ValueError):
        ministry_identity(
            TokenResult(
                identity={
                    "iss": "issuer",
                    "sub": "person",
                    "email": "person@example.test",
                },
                access_token="",
                refresh_token="",
                id_token="",
                expires_at=100,
                authorization=claims,
            ),
            client_id="finex",
        )


def test_current_client_roles_can_supply_admission_and_role():
    identity = ministry_identity(
        TokenResult(
            identity={"iss": "issuer", "sub": "person", "email": "person@example.test"},
            access_token="",
            refresh_token="",
            id_token="",
            expires_at=100,
            authorization={
                "resource_access": {
                    "finex": {"roles": ["sigre", "sigre_validateur_definitif"]}
                }
            },
        ),
        client_id="finex",
    )
    assert identity.role == "VALIDATEUR_DEFINITIF"
    assert identity.full_name is None
