import pytest

from app.auth.keycloak_contract import (
    KeycloakContractError,
    map_verified_identity,
)

ISSUER = "https://authenticate.justice.bj/realms/Justice"
BASE_ROLE = "finex"
ROLE_MAPPING = {
    "finex_adm": "ADMIN_PLATEFORME",
    "finex_agent": "AGENT_SAISIE",
    "finex_supervisor": "AGENT_VERIFICATEUR",
    "finex_validator": "VALIDATEUR_DEFINITIF",
}


def claims(*roles: str) -> dict[str, object]:
    return {"iss": ISSUER, "sub": "keycloak-subject-1", "roles": list(roles)}


def test_maps_one_business_role_with_required_application_access():
    identity = map_verified_identity(
        claims(BASE_ROLE, "finex_validator"),
        expected_issuer=ISSUER,
        required_base_role=BASE_ROLE,
        role_mapping=ROLE_MAPPING,
    )

    assert identity.subject == "keycloak-subject-1"
    assert identity.application_role == "VALIDATEUR_DEFINITIF"


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        (
            {"iss": "https://wrong.example", "sub": "s", "roles": [BASE_ROLE]},
            "issuer_invalid",
        ),
        ({"iss": ISSUER, "roles": [BASE_ROLE]}, "subject_missing"),
        ({"iss": ISSUER, "sub": "s", "roles": []}, "application_access_missing"),
        (
            {
                "iss": ISSUER,
                "sub": "s",
                "roles": [BASE_ROLE, "finex_agent", "finex_validator"],
            },
            "multiple_business_roles",
        ),
        (
            {"iss": ISSUER, "sub": "s", "roles": [BASE_ROLE, "unknown"]},
            "business_role_missing",
        ),
        ({"iss": ISSUER, "sub": "s", "roles": [BASE_ROLE, 42]}, "roles_invalid"),
        (
            {
                "iss": ISSUER,
                "sub": "s",
                "roles": {BASE_ROLE: False, "finex_adm": False},
            },
            "roles_missing",
        ),
        ({"iss": ISSUER, "sub": " ", "roles": [BASE_ROLE]}, "subject_missing"),
        ({"iss": ISSUER, "sub": "s", "roles": [BASE_ROLE]}, "business_role_missing"),
    ],
)
def test_rejects_invalid_or_unusable_roles(payload, expected):
    with pytest.raises(KeycloakContractError, match=expected):
        map_verified_identity(
            payload,
            expected_issuer=ISSUER,
            required_base_role=BASE_ROLE,
            role_mapping=ROLE_MAPPING,
        )


def test_partner_role_is_not_a_business_role():
    for partner_role in ("finex_partner", "finex_partenaire"):
        with pytest.raises(KeycloakContractError, match="partner_role_forbidden"):
            map_verified_identity(
                claims(BASE_ROLE, partner_role),
                expected_issuer=ISSUER,
                required_base_role=BASE_ROLE,
                role_mapping={partner_role: "AGENT_SAISIE"},
            )


def test_base_access_cannot_grant_admin_even_when_misconfigured():
    with pytest.raises(KeycloakContractError, match="business_role_missing"):
        map_verified_identity(
            claims(BASE_ROLE),
            expected_issuer=ISSUER,
            required_base_role=BASE_ROLE,
            role_mapping={BASE_ROLE: "ADMIN_PLATEFORME"},
        )
