"""Complete browser flows against generated identities, never ministry accounts."""

import json
from contextlib import nullcontext
from datetime import timedelta
from urllib.parse import parse_qs, urlsplit
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.keycloak_contract import map_verified_identity
from app.auth.models import Audit, Context, User
from app.auth.sso_models import SSOIdentityBinding, SSORequest, SSOSession
from app.controllers.keycloak_login import KeycloakLogin, SSOIdentity
from AppMain.asgi import create_app
from tests.auth.test_keycloak_oidc import provider as provider_fixture
from tests.planning.test_planning import admin as admin_fixture
from tests.planning.test_planning import planning as planning_fixture

provider = provider_fixture
planning = planning_fixture
admin = admin_fixture
ORIGIN = "https://127.0.0.1"


def synthetic_identity(token):
    claims = token.identity
    if claims.get("email_verified") is not True:
        raise ValueError("Untrusted synthetic email")
    identity = map_verified_identity(
        claims,
        expected_issuer="https://sso.example.com/realms/Justice",
        required_base_role="test_access",
        role_mapping={"test_agent": "AGENT_SAISIE", "test_admin": "ADMIN_PLATEFORME"},
    )
    return SSOIdentity(
        identity.issuer,
        identity.subject,
        claims["email"],
        identity.application_role,
        "Synthetic User",
    )


@pytest.fixture
def browser(auth_env, provider, monkeypatch, tmp_path):
    protocol, metadata, claims, _, _ = provider
    protocol.settings = protocol.settings.model_copy(
        update={"redirect_uri": ORIGIN + "/api/v1/auth/keycloak/callback"}
    )
    claims["roles"] = ["test_access", "test_agent"]
    metadata["end_session_endpoint"] = (
        metadata["issuer"] + "/protocol/openid-connect/logout"
    )
    # Build middleware and handlers with the same HTTPS cookie policy.
    policy_file = tmp_path / "sso-policy.json"
    policy_file.write_text(json.dumps({**auth_env.config, "origin": ORIGIN}))
    with monkeypatch.context() as policy_env:
        policy_env.setenv("MJL_AUTH_POLICY_FILE", str(policy_file))
        application = create_app(auth_env.url)
    with TestClient(application, base_url=ORIGIN) as client:
        auth = client.app.state.auth
        auth.policy = auth.policy.model_copy(
            update={"lifecycle_database": auth.engine.url.database}
        )
        auth.provision_context("test-operator", "Synthetic SSO journey")
        auth.sso = KeycloakLogin(
            auth,
            protocol.settings,
            resolve_identity=synthetic_identity,
            client_factory=lambda: nullcontext(protocol),
        )
        yield client, auth, claims


def start(client, claims):
    session = client.get("/api/v1/auth/session").json()
    response = client.post(
        "/api/v1/auth/keycloak/start",
        json={},
        headers={"Origin": ORIGIN, "X-CSRF-Token": session["csrf"]},
    )
    assert response.status_code == 200
    query = parse_qs(urlsplit(response.json()["authorization_url"]).query)
    claims["nonce"] = query["nonce"][0]
    return "/api/v1/auth/keycloak/callback?code=test&state=" + query["state"][0]


def login(client, claims):
    result = client.get(start(client, claims), follow_redirects=False)
    assert result.status_code == 303 and result.headers["location"] == "/"
    return client.get("/api/v1/auth/session").json()


def assert_login_failure(response, reason):
    location = urlsplit(response.headers["location"])
    query = parse_qs(location.query)
    assert response.status_code == 303
    assert location.path == "/login"
    assert query["sso"] == [reason]
    assert len(query["sso_ref"]) == 1
    UUID(query["sso_ref"][0])


def expire_token(auth):
    with Session(auth.engine) as db, db.begin():
        for stored in db.scalars(select(SSOSession)):
            stored.valid_until = auth.now(db) - timedelta(seconds=1)


def test_login_enrollment_refresh_logout_and_replay(browser):
    client, auth, claims = browser
    callback = start(client, claims)
    result = client.get(callback, follow_redirects=False)
    assert result.headers["location"] == "/"
    signed_in = client.get("/api/v1/auth/session").json()
    assert signed_in["state"] == "verified"
    assert signed_in["user"]["role"] == "AGENT_SAISIE"
    with Session(auth.engine) as db:
        stored = db.scalar(select(SSOSession))
        assert "local-refresh-token" not in stored.credentials
        user = db.scalar(select(User))
        assert user.password_hash is None and user.identity_source == "keycloak"
    expire_token(auth)
    assert client.get("/api/v1/auth/session").json()["state"] == "verified"
    replay = client.get(callback, follow_redirects=False)
    replay_query = parse_qs(urlsplit(replay.headers["location"]).query)
    assert replay_query["sso"] == ["request_expired"]
    assert len(replay_query["sso_ref"]) == 1
    logout = client.post(
        "/api/v1/auth/logout",
        json={},
        headers={"Origin": ORIGIN, "X-CSRF-Token": signed_in["csrf"]},
    )
    assert logout.status_code == 204
    assert logout.headers["X-MJL-Logout-URL"].endswith(
        "/logout?client_id=sigre_backend"
    )
    assert client.get("/api/v1/auth/session").json()["state"] == "anonymous"
    with Session(auth.engine) as db:
        assert db.scalar(select(SSOSession)) is None
        actions = list(db.scalars(select(Audit.action)))
        assert "sso_enroll" in actions
        assert not {"sso_start", "sso_callback", "sso_login", "sso_renew"}.intersection(
            actions
        )


@pytest.mark.parametrize(
    "change",
    ["expired", "stale", "provider_rejected", "roles_removed", "email_untrusted"],
)
def test_expired_session_can_sign_in_again(browser, change):
    client, auth, claims = browser
    login(client, claims)
    with Session(auth.engine) as db, db.begin():
        if change == "expired":
            db.scalar(select(Context).where(Context.state == "verified")).expires_at = (
                auth.now(db) - timedelta(seconds=1)
            )
        elif change == "stale":
            db.scalar(select(User)).version += 1
    if change in {"provider_rejected", "roles_removed", "email_untrusted"}:
        if change == "provider_rejected":
            claims["sub"] = "changed-person"
        elif change == "roles_removed":
            claims["roles"] = []
        else:
            claims["email_verified"] = False
        expire_token(auth)
    failed = client.get("/api/v1/auth/session")
    assert failed.status_code == 401
    assert "Max-Age=0" in failed.headers["set-cookie"]
    assert client.get("/api/v1/auth/session").json()["state"] == "anonymous"
    assert start(client, claims)


@pytest.mark.parametrize(
    ("roles", "reason"),
    [
        ([], "access_missing"),
        (["test_agent"], "access_missing"),
        (["test_access"], "role_incompatible"),
        (["test_access", "test_agent", "test_admin"], "role_incompatible"),
    ],
)
def test_denied_roles_never_create_account(browser, roles, reason):
    client, auth, claims = browser
    claims["roles"] = roles
    result = client.get(start(client, claims), follow_redirects=False)
    assert_login_failure(result, reason)
    with Session(auth.engine) as db:
        assert db.scalar(select(User)) is None
    assert client.get("/api/v1/auth/session").json()["state"] == "anonymous"


def test_email_collision_never_links_accounts(browser):
    client, auth, claims = browser
    with Session(auth.engine) as db, db.begin():
        db.add(
            User(
                email=claims["email"],
                full_name="Local Person",
                role="AGENT_SAISIE",
                state="active",
                password_hash="synthetic-unused-hash",
            )
        )
    result = client.get(start(client, claims), follow_redirects=False)
    assert_login_failure(result, "email_conflict")
    with Session(auth.engine) as db:
        users = list(db.scalars(select(User)))
        assert len(users) == 1 and users[0].identity_source == "standard"
        assert db.scalar(select(SSOSession)) is None


@pytest.mark.parametrize("failure", ["state", "cookie", "cancelled", "duplicate"])
def test_callback_binding_and_cancellation(browser, failure):
    client, auth, claims = browser
    callback = start(client, claims)
    if failure == "state":
        callback = callback.rsplit("=", 1)[0] + "=wrong"
    elif failure == "cookie":
        client.cookies.clear()
    elif failure == "cancelled":
        callback = callback.replace("code=test", "error=access_denied")
    else:
        callback += "&state=duplicate"
    result = client.get(callback, follow_redirects=False)
    expected = "cancelled" if failure == "cancelled" else "request_expired"
    assert_login_failure(result, expected)
    with Session(auth.engine) as db:
        assert db.scalar(select(User)) is None


def test_vm_sso_only_blocks_standard_auth_without_blocking_ministry_sso(browser):
    client, auth, claims = browser
    auth.policy = auth.policy.model_copy(update={"standard_login_enabled": False})
    session = client.get("/api/v1/auth/session").json()
    assert session["standard_login_enabled"] is False
    headers = {"Origin": ORIGIN, "X-CSRF-Token": session["csrf"]}
    requests = [
        (
            "/api/v1/auth/login",
            {"email": claims["email"], "password": "Synthetic!93"},
        ),
        ("/api/v1/auth/otp/verify", {"code": "123456"}),
        ("/api/v1/auth/otp/resend", {}),
        (
            "/api/v1/auth/invitations/inspect",
            {"selector": "test", "verifier": "test"},
        ),
        (
            "/api/v1/auth/invitations/accept",
            {
                "selector": "test",
                "verifier": "test",
                "password": "Synthetic!93",
                "confirmation": "Synthetic!93",
            },
        ),
        ("/api/v1/auth/password-reset/requests", {"email": claims["email"]}),
        (
            "/api/v1/auth/password-reset/inspect",
            {"selector": "test", "verifier": "test"},
        ),
        (
            "/api/v1/auth/password-reset/complete",
            {
                "selector": "test",
                "verifier": "test",
                "password": "Synthetic!93",
                "confirmation": "Synthetic!93",
            },
        ),
    ]
    for path, body in requests:
        response = client.post(path, json=body, headers=headers)
        assert response.status_code == 403, path
        assert response.json()["code"] == "authentication_method_disabled", path

    signed_in = login(client, claims)
    assert signed_in["state"] == "verified"
    assert signed_in["user"]["identity_source"] == "keycloak"


def test_vm_sso_only_rejects_existing_standard_session(browser):
    client, auth, _ = browser
    with Session(auth.engine) as db, db.begin():
        user = User(
            email="standard@example.test",
            full_name="Standard User",
            role="AGENT_SAISIE",
            state="active",
            password_hash="existing-test-hash",
            identity_source="standard",
        )
        db.add(user)
        db.flush()
        _, secret = auth.new_context(db, user)
    auth.policy = auth.policy.model_copy(update={"standard_login_enabled": False})
    client.cookies.set(auth.policy.cookie_name, secret, domain="127.0.0.1", path="/")

    response = client.get("/api/v1/auth/session")

    assert response.status_code == 401
    assert "Max-Age=0" in response.headers["set-cookie"]

    refreshed = client.get("/api/v1/auth/session")

    assert refreshed.status_code == 200
    assert refreshed.json()["state"] == "anonymous"
    assert refreshed.json()["standard_login_enabled"] is False


def test_gateway_callback_keeps_external_uri_through_login(browser, provider):
    client, auth, claims = browser
    protocol, _, _, requests, _ = provider
    settings = protocol.settings.model_copy(
        update={"redirect_uri": ORIGIN + "/auth/callback"}
    )
    protocol.settings = auth.sso.settings = settings
    session = client.get("/api/v1/auth/session").json()
    response = client.post(
        "/api/v1/auth/keycloak/start",
        json={},
        headers={"Origin": ORIGIN, "X-CSRF-Token": session["csrf"]},
    )
    assert response.status_code == 200
    query = parse_qs(urlsplit(response.json()["authorization_url"]).query)
    assert query["redirect_uri"] == [ORIGIN + "/auth/callback"]
    claims["nonce"] = query["nonce"][0]
    # Nginx internally routes the external callback to this existing handler.
    callback = "/api/v1/auth/keycloak/callback?code=test&state=" + query["state"][0]
    result = client.get(callback, follow_redirects=False)
    assert result.status_code == 303 and result.headers["location"] == "/"
    assert client.get("/api/v1/auth/session").json()["state"] == "verified"
    token_request = next(r for r in requests if r.url.path.endswith("/token"))
    assert parse_qs(token_request.content.decode())["redirect_uri"] == [
        ORIGIN + "/auth/callback"
    ]
    replay = client.get(callback, follow_redirects=False)
    replay_query = parse_qs(urlsplit(replay.headers["location"]).query)
    assert replay_query["sso"] == ["request_expired"]
    assert len(replay_query["sso_ref"]) == 1


def test_missing_ministry_access_has_a_clear_message_status_and_log_reference(browser):
    client, auth, claims = browser
    claims["roles"] = ["test_agent"]
    callback = start(client, claims)
    events = []
    auth.security_log.emit = lambda *args: events.append(args)

    result = client.get(callback, follow_redirects=False)

    assert result.status_code == 303
    query = parse_qs(urlsplit(result.headers["location"]).query)
    assert query["sso"] == ["access_missing"]
    assert len(query["sso_ref"]) == 1
    assert events[0][0:3] == (
        "authentication_failure",
        "anonymous",
        "sso_application_access_missing",
    )
    assert events[0][3] == query["sso_ref"][0]


@pytest.mark.parametrize(
    ("roles", "outcome", "public_reason"),
    [
        (["test_agent"], "sso_application_access_missing", "access_missing"),
        (
            ["test_access", "test_agent", "test_admin"],
            "sso_multiple_business_roles",
            "role_incompatible",
        ),
    ],
)
def test_sso_logs_distinguish_identity_contract_failures_without_claim_values(
    browser, roles, outcome, public_reason
):
    client, auth, claims = browser
    claims["roles"] = roles
    callback = start(client, claims)
    events = []
    auth.security_log.emit = lambda *args: events.append(args)

    result = client.get(callback, follow_redirects=False)

    query = parse_qs(urlsplit(result.headers["location"]).query)
    assert result.status_code == 303
    assert query["sso"] == [public_reason]
    assert events[0][2] == outcome
    assert events[0][3] == query["sso_ref"][0]
    assert all(role not in repr(events) for role in roles)


def test_sso_state_mismatch_has_its_own_safe_log_outcome(browser):
    client, auth, claims = browser
    callback = start(client, claims)
    callback = callback.rsplit("=", 1)[0] + "=different-state"
    events = []
    auth.security_log.emit = lambda *args: events.append(args)

    result = client.get(callback, follow_redirects=False)

    query = parse_qs(urlsplit(result.headers["location"]).query)
    assert query["sso"] == ["request_expired"]
    assert events[0][2] == "sso_state_mismatch"
    assert events[0][3] == query["sso_ref"][0]


@pytest.mark.parametrize(
    ("flow_change", "outcome"),
    [("missing", "sso_flow_missing"), ("expired", "sso_flow_expired")],
)
def test_sso_callback_logs_missing_and_expired_flows_separately(
    browser, flow_change, outcome
):
    client, auth, claims = browser
    callback = start(client, claims)
    with Session(auth.engine) as db, db.begin():
        flow = db.scalar(select(SSORequest))
        if flow_change == "missing":
            db.delete(flow)
        else:
            flow.expires_at = auth.now(db) - timedelta(seconds=1)
    events = []
    auth.security_log.emit = lambda *args: events.append(args)

    result = client.get(callback, follow_redirects=False)

    query = parse_qs(urlsplit(result.headers["location"]).query)
    assert query["sso"] == ["request_expired"]
    assert events[0][2] == outcome
    assert events[0][3] == query["sso_ref"][0]


def test_sso_login_method_mismatch_is_not_reported_as_disabled(browser):
    client, auth, claims = browser
    # Exercise an inconsistent binding without changing an immutable login type.
    with Session(auth.engine) as db, db.begin():
        user = User(
            email=claims["email"],
            full_name="Standard User",
            role="AGENT_SAISIE",
            state="active",
            identity_source="standard",
            password_hash="synthetic-unused-hash",
        )
        db.add(user)
        db.flush()
        db.add(
            SSOIdentityBinding(
                user_id=user.id, issuer=claims["iss"], subject=claims["sub"]
            )
        )
    callback = start(client, claims)
    events = []
    auth.security_log.emit = lambda *args: events.append(args)

    result = client.get(callback, follow_redirects=False)

    query = parse_qs(urlsplit(result.headers["location"]).query)
    assert query["sso"] == ["account_login_method_mismatch"]
    assert events[0][2] == "sso_account_auth_type_mismatch"
    assert events[0][3] == query["sso_ref"][0]


def test_sso_start_failure_returns_a_request_reference_and_safe_log(browser, provider):
    from app.auth.keycloak_oidc import KeycloakProtocolError

    client, auth, _ = browser
    protocol = provider[0]
    session = client.get("/api/v1/auth/session").json()
    events = []
    auth.security_log.emit = lambda *args: events.append(args)

    def unavailable():
        raise KeycloakProtocolError("private provider detail")

    protocol.discover = unavailable
    response = client.post(
        "/api/v1/auth/keycloak/start",
        json={},
        headers={"Origin": ORIGIN, "X-CSRF-Token": session["csrf"]},
    )

    reference = response.headers["x-request-id"]
    assert response.status_code == 503
    assert response.json()["code"] == "sso_unavailable"
    assert response.json()["message"] == "Service indisponible."
    assert len(reference) == 36
    assert "private provider detail" not in response.text
    assert events[0][0:3] == (
        "authentication_failure",
        "anonymous",
        "sso_start_provider_failure",
    )
    assert events[0][3] == reference


@pytest.mark.parametrize(
    "redirect_uri",
    [ORIGIN + "/wrong", "https://other.example.com/auth/callback"],
)
def test_incompatible_callback_disables_sso_without_provider_request(
    browser, provider, redirect_uri
):
    client, auth, _ = browser
    auth.sso.settings = auth.sso.settings.model_copy(
        update={"redirect_uri": redirect_uri}
    )
    assert client.get("/api/v1/auth/session").json()["sso"] == "unavailable"
    assert provider[3] == []


def test_unconfigured_sso_does_not_change_standard_login(auth_env):
    with TestClient(create_app(auth_env.url), base_url="http://localhost") as client:
        session = client.get("/api/v1/auth/session").json()
        assert session["sso"] == "disabled"
        response = client.post(
            "/api/v1/auth/keycloak/start",
            json={},
            headers={"Origin": "http://localhost", "X-CSRF-Token": session["csrf"]},
        )
        assert response.status_code == 503
        assert client.get("/api/v1/auth/session").json()["state"] == "anonymous"


def test_role_change_on_business_request_requires_fresh_login(browser):
    client, auth, claims = browser
    claims["roles"] = ["test_access", "test_admin"]
    first = login(client, claims)
    assert client.get("/api/v1/access/users").status_code == 200
    first_cookie = client.cookies.get(auth.policy.cookie_name)
    client.cookies.clear()
    login(client, claims)
    claims.pop("nonce")
    claims["roles"] = ["test_access", "test_agent"]
    expire_token(auth)
    response = client.get("/api/v1/access/users")
    assert response.status_code == 401
    assert response.json()["code"] == "session_expired"
    assert client.cookies.get(auth.policy.cookie_name) is None
    assert client.get("/api/v1/auth/session").json()["state"] == "anonymous"
    renewed = login(client, claims)
    assert renewed["user"]["role"] == "AGENT_SAISIE"
    assert renewed["user"]["id"] == first["user"]["id"]
    assert client.get("/api/v1/access/users").status_code == 403
    client.cookies.clear()
    client.cookies.set(auth.policy.cookie_name, first_cookie)
    assert client.get("/api/v1/auth/session").status_code == 401
    with Session(auth.engine) as db:
        assert len(list(db.scalars(select(User)))) == 1


def test_refresh_email_collision_closes_session_without_merging(browser):
    client, auth, claims = browser
    login(client, claims)
    with Session(auth.engine) as db, db.begin():
        db.add(
            User(
                email="local@example.test",
                full_name="Local Person",
                role="AGENT_SAISIE",
                state="pending",
            )
        )
    claims["email"] = "local@example.test"
    expire_token(auth)
    assert client.get("/api/v1/auth/session").status_code == 401
    with Session(auth.engine) as db:
        sso_user = db.scalar(select(User).where(User.identity_source == "keycloak"))
        assert sso_user.email == "person@example.com"
        assert db.scalar(select(SSOSession)) is None


def test_concurrent_refresh_exchanges_token_only_once(browser, provider):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    client, auth, claims = browser
    login(client, claims)
    expire_token(auth)
    entered, release = Event(), Event()
    protocol = provider[0]
    original = protocol.refresh

    def paused(*args, **kwargs):
        entered.set()
        assert release.wait(10)
        return original(*args, **kwargs)

    protocol.refresh = paused
    with ThreadPoolExecutor(max_workers=1) as pool:
        first = pool.submit(client.get, "/api/v1/auth/session")
        try:
            assert entered.wait(10)
            overlapping = client.get("/api/v1/auth/session")
            assert overlapping.status_code == 503
            assert overlapping.json()["code"] == "sso_renewing"
            assert overlapping.headers["Retry-After"] == "1"
        finally:
            release.set()
        assert first.result(timeout=15).json()["state"] == "verified"
    token_posts = [r for r in provider[3] if r.method == "POST"]
    assert len(token_posts) == 2  # Original login and exactly one refresh.
    assert client.get("/api/v1/auth/session").json()["state"] == "verified"


def test_sso_migration_refuses_to_discard_bound_identity(browser, alembic_head):
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import text

    client, auth, claims = browser
    login(client, claims)
    with pytest.raises(RuntimeError, match="Refusing to discard SSO identity"):
        command.downgrade(Config("alembic.ini"), "0071_sso_credentials")
    with Session(auth.engine) as db:
        assert (
            db.scalar(text("SELECT version_num FROM alembic_version")) == alembic_head
        )
        assert db.scalar(select(SSOSession)) is not None


def test_sso_agent_resource_access_still_requires_assignment(browser, planning):
    from uuid import uuid4

    from tests.planning.test_planning import post, put, references

    client, _, claims = browser
    signed_in = login(client, claims)
    _, _, project = references(planning)
    local_agent = planning["agent"].get("/api/v1/auth/session").json()["user"]["id"]
    created = post(
        planning["supervisor"],
        f"/api/v1/projects/{project['id']}/ptas/2027/activities/",
        {
            "request_key": str(uuid4()),
            "name": "Assigned brief",
            "agent_ids": [local_agent],
        },
    )
    assert created.status_code == 201, created.text
    activity = created.json()
    path = f"/api/v1/activities/{activity['id']}"
    assert client.get(path + "/").status_code == 404
    assigned = put(
        planning["supervisor"],
        path + "/assignments/",
        {
            "expected_version": activity["version"],
            "agent_ids": activity["agent_ids"] + [signed_in["user"]["id"]],
        },
    )
    assert assigned.status_code == 200, assigned.text
    visible = client.get(path + "/")
    assert visible.status_code == 200
    assert "edit" in visible.json()["allowed_actions"]


@pytest.fixture
def ministry_browser(browser, provider):
    from functools import partial

    from app.auth.ministry_identity import ministry_identity

    client, auth, claims = browser
    claims["name"] = "Ministry Person"
    claims.pop("email_verified")
    claims["_access"] = {"realm_access": {"roles": ["sigre"]}}
    auth.sso.resolve_identity = partial(
        ministry_identity, client_id=provider[0].settings.client_id
    )
    return client, auth, claims


def test_ministry_admission_without_role_waits_without_business_access(
    ministry_browser,
):
    client, auth, claims = ministry_browser
    signed_in = login(client, claims)
    assert signed_in["state"] == "verified"
    assert signed_in["user"]["role"] is None
    assert signed_in["user"]["application_access"] is True
    for path in ("/api/v1/access/users", "/api/v1/auth/profile/", "/api/v1/partners/"):
        assert client.get(path).status_code == 403
    logout = client.post(
        "/api/v1/auth/logout",
        json={},
        headers={"Origin": ORIGIN, "X-CSRF-Token": signed_in["csrf"]},
    )
    assert logout.status_code == 204
    assert client.get("/api/v1/auth/session").json()["state"] == "anonymous"


@pytest.mark.parametrize(
    "role,expected",
    [
        ("sigre_admin", "ADMIN_PLATEFORME"),
        ("sigre_agent_saisie", "AGENT_SAISIE"),
        ("sigre_agent_verificateur", "AGENT_VERIFICATEUR"),
        ("sigre_validateur_definitif", "VALIDATEUR_DEFINITIF"),
    ],
)
def test_ministry_supported_roles_and_read_only_identity(
    ministry_browser, role, expected
):
    client, _, claims = ministry_browser
    claims["_access"]["realm_access"]["roles"].append(role)
    signed_in = login(client, claims)
    assert signed_in["user"]["role"] == expected
    assert signed_in["user"]["identity_source"] == "keycloak"
    profile = client.get("/api/v1/auth/profile/")
    assert profile.status_code == 200
    result = client.patch(
        "/api/v1/auth/profile/",
        json={
            "first_name": "Local",
            "last_name": "Replacement",
            "expected": {
                key: profile.json()[key]
                for key in ("full_name", "first_name", "last_name")
            },
        },
        headers={"Origin": ORIGIN, "X-CSRF-Token": signed_in["csrf"]},
    )
    assert result.status_code == 403
    assert client.get("/api/v1/auth/profile/").json()["full_name"] == "Ministry Person"
    accounts = client.get("/api/v1/access/users")
    assert accounts.status_code == (200 if role == "sigre_admin" else 403)
    if role == "sigre_admin":
        assert accounts.json()["items"][0]["identity_source"] == "keycloak"


def test_ministry_role_removal_waiting_and_admission_withdrawal(ministry_browser):
    client, auth, claims = ministry_browser
    claims["_access"]["realm_access"]["roles"] = ["sigre", "sigre_admin"]
    first = login(client, claims)
    assert client.get("/api/v1/access/users").status_code == 200
    claims["_access"]["realm_access"]["roles"] = ["sigre"]
    expire_token(auth)
    assert client.get("/api/v1/access/users").status_code == 401
    waiting = login(client, claims)
    assert waiting["user"]["id"] == first["user"]["id"]
    assert waiting["user"]["role"] is None
    assert client.get("/api/v1/access/users").status_code == 403
    claims["_access"]["realm_access"]["roles"] = ["sigre_admin"]
    expire_token(auth)
    assert client.get("/api/v1/auth/session").status_code == 401
    result = client.get(start(client, claims), follow_redirects=False)
    assert_login_failure(result, "access_missing")
    assert client.get("/api/v1/auth/session").json()["state"] == "anonymous"


def test_ministry_conflicting_reader_role_never_enrolls(ministry_browser):
    client, auth, claims = ministry_browser
    claims["_access"]["realm_access"]["roles"] = ["sigre", "sigre_admin", "sigre_gs"]
    result = client.get(start(client, claims), follow_redirects=False)
    assert_login_failure(result, "role_incompatible")
    with Session(auth.engine) as db:
        assert db.scalar(select(User)) is None


def test_provider_role_change_clears_individual_exceptions(browser):
    from app.auth.models import PermissionException

    client, auth, claims = browser
    signed_in = login(client, claims)
    user_id = signed_in["user"]["id"]
    with Session(auth.engine) as db, db.begin():
        db.add(
            PermissionException(
                user_id=user_id, permission="document.download", effect="deny"
            )
        )
        before_version = db.get(User, user_id).permissions_version
    # An unchanged provider identity preserves administrator-managed exceptions.
    expire_token(auth)
    assert client.get("/api/v1/auth/session").status_code == 200
    with Session(auth.engine) as db:
        assert db.get(PermissionException, (user_id, "document.download")) is not None
    claims.pop("nonce", None)
    claims["roles"] = ["test_access", "test_admin"]
    expire_token(auth)
    assert client.get("/api/v1/auth/session").status_code == 401
    with Session(auth.engine) as db:
        assert db.get(PermissionException, (user_id, "document.download")) is None
        assert db.get(User, user_id).permissions_version == before_version + 1
