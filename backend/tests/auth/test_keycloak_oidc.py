"""Protocol checks use generated keys and a local HTTP transport, never the DSI."""

import time
import traceback
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from joserfc import jwt
from joserfc.jwk import RSAKey

from app.auth.keycloak_oidc import KeycloakOIDC, KeycloakProtocolError
from app.auth.keycloak_settings import KeycloakSettings


@pytest.fixture
def provider():
    settings = KeycloakSettings(
        client_id="sigre_backend",
        client_secret="local-test-client-secret",
        realm="Justice",
        redirect_uri="https://app.example.com/api/v1/auth/keycloak/callback",
        url="https://sso.example.com",
    )
    issuer = "https://sso.example.com/realms/Justice"
    key = RSAKey.generate_key(2048, parameters={"kid": "test-key"})
    claims = {
        "iss": issuer,
        "sub": "person-1",
        "aud": "sigre_backend",
        "iat": int(time.time()),
        "exp": int(time.time()) + 300,
        "nonce": "expected-nonce",
        "email": "person@example.com",
        "email_verified": True,
    }
    metadata = {
        "issuer": issuer,
        "authorization_endpoint": issuer + "/protocol/openid-connect/auth",
        "token_endpoint": issuer + "/protocol/openid-connect/token",
        "jwks_uri": issuer + "/protocol/openid-connect/certs",
        "response_types_supported": ["code"],
        "code_challenge_methods_supported": ["S256"],
        "token_endpoint_auth_methods_supported": ["client_secret_basic"],
        "id_token_signing_alg_values_supported": ["RS256"],
    }
    requests = []
    jwks = {"keys": [key.as_dict(private=False)]}

    def respond(request):
        requests.append(request)
        if request.url.path.endswith("/.well-known/openid-configuration"):
            return httpx.Response(200, json=metadata)
        if request.url.path.endswith("/certs"):
            return httpx.Response(200, json=jwks)
        if request.url.path.endswith("/token"):
            return httpx.Response(
                200,
                json={
                    "access_token": jwt.encode(
                        {"alg": "RS256", "kid": "test-key"},
                        {
                            "iss": issuer,
                            "sub": claims["sub"],
                            "azp": settings.client_id,
                            "typ": "Bearer",
                            "iat": int(time.time()),
                            "exp": int(time.time()) + 300,
                            **claims.get("_access", {}),
                        },
                        key,
                    ),
                    "refresh_token": "local-refresh-token",
                    "token_type": "Bearer",
                    "expires_in": 300,
                    "id_token": jwt.encode(
                        {"alg": "RS256", "kid": "test-key"}, claims, key
                    ),
                },
            )
        raise AssertionError("Unexpected external request")

    with KeycloakOIDC(settings, transport=httpx.MockTransport(respond)) as client:
        yield client, metadata, claims, requests, jwks


def test_code_exchange_validates_identity_and_keeps_credentials_server_side(provider):
    client, _, _, requests, _ = provider
    discovery = client.discover()
    url = client.authorization_url(
        discovery,
        state="expected-state",
        nonce="expected-nonce",
        code_verifier="x" * 64,
    )
    query = parse_qs(urlsplit(url).query)
    assert query["response_type"] == ["code"]
    assert query["code_challenge_method"] == ["S256"]
    assert query["state"] == ["expected-state"]
    assert query["nonce"] == ["expected-nonce"]
    assert "secret" not in query and "client_secret" not in query
    assert "code_verifier" not in query
    result = client.exchange(
        discovery,
        code="one-use-code",
        code_verifier="x" * 64,
        nonce="expected-nonce",
    )
    assert result.identity["sub"] == "person-1"
    assert result.identity["email_verified"] is True
    assert result.expires_at <= time.time() + 300
    assert "local-refresh-token" not in repr(result)
    token_request = next(r for r in requests if r.method == "POST")
    body = parse_qs(token_request.content.decode())
    assert body["redirect_uri"] == [client.settings.redirect_uri]
    assert body["code_verifier"] == ["x" * 64]


@pytest.mark.parametrize(
    "claim,value",
    [
        ("iss", "https://other.example.com"),
        ("aud", "another-client"),
        ("nonce", "another-login"),
        ("exp", 1),
        ("azp", "another-client"),
    ],
)
def test_invalid_identity_is_rejected(provider, claim, value):
    client, _, claims, _, _ = provider
    claims[claim] = value
    with pytest.raises(KeycloakProtocolError, match="^Keycloak exchange failed$"):
        client.exchange(
            client.discover(),
            code="code",
            code_verifier="x" * 64,
            nonce="expected-nonce",
        )


def test_discovery_cannot_redirect_client_secret_to_another_host(provider):
    client, metadata, _, requests, _ = provider
    metadata["token_endpoint"] = "https://other.example.com/token"
    with pytest.raises(KeycloakProtocolError):
        client.discover()
    assert all(r.method == "GET" for r in requests)


def test_refresh_keeps_same_identity_without_requiring_nonce_to_be_repeated(provider):
    client, _, claims, requests, _ = provider
    claims.pop("nonce")
    result = client.refresh(
        client.discover(),
        refresh_token="previous-refresh",
        nonce="expected-nonce",
        subject="person-1",
    )
    assert result.identity["sub"] == "person-1"
    request = next(r for r in requests if r.method == "POST")
    assert parse_qs(request.content.decode())["grant_type"] == ["refresh_token"]


@pytest.mark.parametrize(
    "claim,value",
    [
        ("sub", "another-person"),
        ("nonce", "another-login"),
    ],
)
def test_refresh_cannot_change_person_or_login_binding(provider, claim, value):
    client, _, claims, _, _ = provider
    claims[claim] = value
    with pytest.raises(KeycloakProtocolError):
        client.refresh(
            client.discover(),
            refresh_token="previous-refresh",
            nonce="expected-nonce",
            subject="person-1",
        )


def test_forged_signature_is_rejected_without_exposing_tokens(provider):
    client, _, _, _, jwks = provider
    jwks["keys"] = [
        RSAKey.generate_key(2048, parameters={"kid": "test-key"}).as_dict(private=False)
    ]
    with pytest.raises(KeycloakProtocolError) as error:
        client.exchange(
            client.discover(),
            code="private-code",
            code_verifier="x" * 64,
            nonce="expected-nonce",
        )
    rendered = "".join(traceback.format_exception(error.value))
    for secret in (
        "local-access-token",
        "local-refresh-token",
        "local-test-client-secret",
        "private-code",
    ):
        assert secret not in rendered


def test_discovery_rejects_symmetric_only_signing(provider):
    client, metadata, _, _, _ = provider
    metadata["id_token_signing_alg_values_supported"] = ["HS256", "none"]
    with pytest.raises(KeycloakProtocolError):
        client.discover()


def test_exchange_verifies_access_token_for_role_mapping(provider):
    client, _, claims, _, _ = provider
    claims["_access"] = {"realm_access": {"roles": ["sigre", "sigre_admin"]}}
    result = client.exchange(
        client.discover(), code="code", code_verifier="x" * 64, nonce="expected-nonce"
    )
    assert result.authorization["realm_access"]["roles"] == ["sigre", "sigre_admin"]


@pytest.mark.parametrize(
    "claim,value",
    [
        ("iss", "https://other.example.test"),
        ("sub", "other-person"),
        ("azp", "other-client"),
        ("azp", ["sigre_backend"]),
        ("typ", "ID"),
        ("exp", 1),
        ("exp", None),
        ("nbf", 9999999999),
    ],
)
def test_access_token_claims_are_verified_before_authorization(provider, claim, value):
    client, _, claims, _, _ = provider
    claims["_access"] = {claim: value}
    with pytest.raises(KeycloakProtocolError):
        client.exchange(
            client.discover(),
            code="code",
            code_verifier="x" * 64,
            nonce="expected-nonce",
        )
