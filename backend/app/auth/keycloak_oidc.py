"""Keycloak protocol boundary, without application accounts or role assumptions.

The login use case must bind and consume state/nonce/verifier in a server-side
session before exchanging a code. This client validates provider responses; it
does not authorize an application user or persist provider tokens.
"""

import hashlib
import re
import time
from base64 import urlsafe_b64encode
from dataclasses import dataclass, field
from typing import Any, Self, cast
from urllib.parse import quote, quote_plus, urlencode, urlsplit

import httpx
from authlib.oidc.core import CodeIDToken  # type: ignore[import-untyped]
from joserfc import jwt
from joserfc.errors import JoseError
from joserfc.jwk import KeySet, KeySetSerialization

from app.auth.keycloak_settings import KeycloakSettings

ASYMMETRIC_ALGORITHMS = frozenset(
    {"RS256", "RS384", "RS512", "PS256", "PS384", "PS512", "ES256", "ES384", "ES512"}
)


class KeycloakProtocolError(ValueError):
    """Safe error boundary: no HTTP response, token or credential in the message."""


@dataclass(frozen=True)
class Discovery:
    issuer: str
    authorization_endpoint: str
    token_endpoint: str
    jwks_uri: str
    algorithms: tuple[str, ...]
    client_auth_method: str
    end_session_endpoint: str | None = None


@dataclass(frozen=True)
class TokenResult:
    identity: dict[str, Any] = field(repr=False)
    access_token: str = field(repr=False)
    refresh_token: str = field(repr=False)
    id_token: str = field(repr=False)
    expires_at: float
    authorization: dict[str, Any] = field(default_factory=dict, repr=False)


def _text(values: dict[str, Any], name: str) -> str:
    value = values[name]
    if not isinstance(value, str) or not value:
        raise ValueError("Invalid provider field")
    return value


class KeycloakOIDC:
    def __init__(
        self,
        settings: KeycloakSettings,
        *,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.settings = settings
        self.issuer = settings.url + "/realms/" + quote(settings.realm, safe="")
        self.http = httpx.Client(
            trust_env=False, timeout=10, follow_redirects=False, transport=transport
        )

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_args: object) -> None:
        self.http.close()

    def _endpoint(self, value: str) -> str:
        parsed = urlsplit(value)
        base = urlsplit(self.issuer)
        if (
            parsed.scheme != "https"
            or (parsed.hostname, parsed.port) != (base.hostname, base.port)
            or parsed.username is not None
            or parsed.password is not None
            or parsed.query
            or parsed.fragment
            or "\\" in value
            or any(c.isspace() or ord(c) < 32 for c in value)
        ):
            raise ValueError("Invalid provider endpoint")
        return value

    @staticmethod
    def _json(response: httpx.Response) -> dict[str, Any]:
        response.raise_for_status()
        value = response.json()
        if not isinstance(value, dict):
            raise ValueError("Invalid provider response")
        return value

    def discover(self) -> Discovery:
        try:
            data = self._json(
                self.http.get(self.issuer + "/.well-known/openid-configuration")
            )
            if data["issuer"] != self.issuer:
                raise ValueError("Issuer mismatch")
            if "code" not in data["response_types_supported"]:
                raise ValueError("Authorization code unavailable")
            if "S256" not in data["code_challenge_methods_supported"]:
                raise ValueError("PKCE unavailable")
            advertised = data["id_token_signing_alg_values_supported"]
            if not isinstance(advertised, list):
                raise ValueError("Invalid signing algorithms")
            algorithms = tuple(a for a in advertised if a in ASYMMETRIC_ALGORITHMS)
            if not algorithms:
                raise ValueError("No asymmetric signing algorithm")
            methods = data.get(
                "token_endpoint_auth_methods_supported", ["client_secret_basic"]
            )
            method = next(
                (
                    m
                    for m in ("client_secret_basic", "client_secret_post")
                    if m in methods
                ),
                None,
            )
            if method is None:
                raise ValueError("Confidential client authentication unavailable")
            return Discovery(
                issuer=self.issuer,
                authorization_endpoint=self._endpoint(
                    _text(data, "authorization_endpoint")
                ),
                token_endpoint=self._endpoint(_text(data, "token_endpoint")),
                jwks_uri=self._endpoint(_text(data, "jwks_uri")),
                algorithms=algorithms,
                client_auth_method=method,
                end_session_endpoint=(
                    self._endpoint(_text(data, "end_session_endpoint"))
                    if "end_session_endpoint" in data
                    else None
                ),
            )
        except (httpx.HTTPError, ValueError, TypeError, KeyError):
            raise KeycloakProtocolError("Keycloak discovery failed") from None

    def authorization_url(
        self, discovery: Discovery, *, state: str, nonce: str, code_verifier: str
    ) -> str:
        if (
            not state
            or not nonce
            or not re.fullmatch(r"[A-Za-z0-9._~-]{43,128}", code_verifier)
        ):
            raise KeycloakProtocolError("Invalid authorization request")
        challenge = urlsafe_b64encode(hashlib.sha256(code_verifier.encode()).digest())
        return (
            discovery.authorization_endpoint
            + "?"
            + urlencode(
                {
                    "client_id": self.settings.client_id,
                    "redirect_uri": self.settings.redirect_uri,
                    "response_type": "code",
                    "scope": "openid profile email",
                    "state": state,
                    "nonce": nonce,
                    "code_challenge": challenge.rstrip(b"=").decode(),
                    "code_challenge_method": "S256",
                }
            )
        )

    def logout_url(self, discovery: Discovery) -> str:
        """Provider confirmation page, without tokens or an unregistered return URL."""
        if not discovery.end_session_endpoint:
            return ""
        return (
            discovery.end_session_endpoint
            + "?"
            + urlencode({"client_id": self.settings.client_id})
        )

    def exchange(
        self, discovery: Discovery, *, code: str, code_verifier: str, nonce: str
    ) -> TokenResult:
        if (
            not code
            or not nonce
            or not re.fullmatch(r"[A-Za-z0-9._~-]{43,128}", code_verifier)
        ):
            raise KeycloakProtocolError("Invalid authorization request")
        return self._tokens(
            discovery,
            {
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": self.settings.redirect_uri,
                "code_verifier": code_verifier,
            },
            nonce=nonce,
        )

    def _tokens(
        self,
        discovery: Discovery,
        form: dict[str, str],
        *,
        nonce: str,
        subject: str | None = None,
    ) -> TokenResult:
        try:
            started = time.time()
            secret = self.settings.client_secret.get_secret_value()
            auth: httpx.Auth = httpx.Auth()
            if discovery.client_auth_method == "client_secret_basic":
                # OAuth client credentials are form-encoded before HTTP Basic.
                auth = httpx.BasicAuth(
                    quote_plus(self.settings.client_id), quote_plus(secret)
                )
            else:
                form = {
                    **form,
                    "client_id": self.settings.client_id,
                    "client_secret": secret,
                }
            data = self._json(
                self.http.post(discovery.token_endpoint, data=form, auth=auth)
            )
            access = _text(data, "access_token")
            refresh = (
                _text(data, "refresh_token")
                if "refresh_token" in data
                else (_text(form, "refresh_token"))
            )
            encoded = _text(data, "id_token")
            lifetime = data["expires_in"]
            if (
                _text(data, "token_type").lower() != "bearer"
                or type(lifetime) is not int
                or lifetime <= 0
            ):
                raise ValueError("Invalid token lifetime")
            keys = KeySet.import_key_set(
                cast(KeySetSerialization, self._json(self.http.get(discovery.jwks_uri)))
            )
            token = jwt.decode(encoded, keys, algorithms=list(discovery.algorithms))
            # OIDC permits nonce omission on refresh, but any supplied nonce
            # must still identify the original login. The person cannot change.
            expected_nonce = (
                nonce if subject is None or "nonce" in token.claims else None
            )
            claims = CodeIDToken(
                token.claims,
                token.header,
                {
                    "iss": {"essential": True, "value": self.issuer},
                    "aud": {"essential": True, "value": self.settings.client_id},
                },
                {
                    "nonce": expected_nonce,
                    "client_id": self.settings.client_id,
                    "access_token": access,
                },
            )
            claims.validate(leeway=0)
            actual_subject = _text(dict(claims), "sub")
            if subject is not None and actual_subject != subject:
                raise ValueError("Identity changed during renewal")
            authorization = jwt.decode(
                access, keys, algorithms=list(discovery.algorithms)
            ).claims
            jwt.JWTClaimsRegistry(
                iss={"essential": True, "value": self.issuer},
                sub={"essential": True, "value": actual_subject},
                exp={"essential": True},
                iat={"essential": True},
            ).validate(authorization)
            # This token is obtained directly by this confidential client in the
            # bound code/refresh exchange, never accepted as an API bearer token.
            # Keycloak may omit this client's ID from aud; azp binds its requester.
            if (
                authorization.get("azp") != self.settings.client_id
                or authorization.get("typ") != "Bearer"
            ):
                raise ValueError("Access token client or type mismatch")
            return TokenResult(
                identity=dict(claims),
                access_token=access,
                refresh_token=refresh,
                id_token=encoded,
                expires_at=min(started + lifetime, claims["exp"], authorization["exp"]),
                authorization=authorization,
            )
        except (httpx.HTTPError, JoseError, ValueError, TypeError, KeyError):
            raise KeycloakProtocolError("Keycloak exchange failed") from None

    def refresh(
        self, discovery: Discovery, *, refresh_token: str, nonce: str, subject: str
    ) -> TokenResult:
        if not refresh_token or not nonce or not subject:
            raise KeycloakProtocolError("Invalid renewal request")
        return self._tokens(
            discovery,
            {
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
            },
            nonce=nonce,
            subject=subject,
        )
