import pytest
from fastapi.testclient import TestClient

from AppMain.asgi import create_app
from tests.auth.test_access import activate, headers
from tests.auth.test_access import admin as admin


@pytest.fixture(autouse=True)
def configured_access(admin):
    auth = admin.app.state.auth
    auth.policy = auth.policy.model_copy(
        update={"lifecycle_database": auth.engine.url.database}
    )
    auth.provision_context("test-operator", "Application access tests")


def test_access_without_role_waits_and_access_revocation_ends_session(admin, auth_env):
    response = admin.post(
        "/api/v1/access/invitations",
        headers=headers(admin),
        json={
            "email": "waiting@example.test",
            "full_name": "Waiting User",
            "role": None,
        },
    )
    assert response.status_code == 201
    with TestClient(create_app(auth_env.url), base_url="http://localhost") as waiting:
        session = activate(waiting, auth_env.mailbox, "waiting@example.test")
        assert session["user"]["role"] is None
        assert session["user"]["application_access"] is True
        for path in [
            "/api/v1/projects/",
            "/api/v1/access/users",
            "/api/v1/auth/profile/",
        ]:
            assert waiting.get(path).status_code == 403
        user = next(
            x
            for x in admin.get("/api/v1/access/users").json()["items"]
            if x["email"] == "waiting@example.test"
        )
        changed = admin.patch(
            f"/api/v1/access/users/{user['id']}/application-access",
            headers=headers(admin),
            json={"expected_version": user["version"], "application_access": False},
        )
        assert changed.status_code == 200
        assert changed.json()["application_access"] is False
        assert waiting.get("/api/v1/auth/session").status_code == 401
        current = next(
            x
            for x in admin.get("/api/v1/access/users").json()["items"]
            if x["id"] == user["id"]
        )
        assert current["application_access"] is False
        assert current["state"] == "active"


def test_access_removal_overrides_retained_role_and_can_be_restored(admin, auth_env):
    admin.app.state.auth.provision_context("test", "Access test")
    from tests.auth.test_access import PASSWORD

    invited = admin.post(
        "/api/v1/access/invitations",
        headers=headers(admin),
        json={
            "email": "agent-access@example.test",
            "full_name": "Access Agent",
            "role": "AGENT_SAISIE",
        },
    )
    assert invited.status_code == 201
    with TestClient(create_app(auth_env.url), base_url="http://localhost") as agent:
        activate(agent, auth_env.mailbox, "agent-access@example.test")
        user = next(
            x
            for x in admin.get("/api/v1/access/users").json()["items"]
            if x["email"] == "agent-access@example.test"
        )
        path = f"/api/v1/access/users/{user['id']}/application-access"
        assert (
            agent.patch(
                path,
                headers=headers(agent),
                json={"expected_version": user["version"], "application_access": False},
            ).status_code
            == 403
        )
        before = user["version"]
        changed = admin.patch(
            path,
            headers=headers(admin),
            json={"expected_version": before, "application_access": False},
        )
        assert changed.status_code == 200
        assert changed.json()["role"] == "AGENT_SAISIE"
        assert agent.get("/api/v1/projects/").status_code == 401
        agent.cookies.clear()
        assert (
            agent.post(
                "/api/v1/auth/login",
                headers=headers(agent),
                json={"email": user["email"], "password": PASSWORD},
            ).status_code
            == 401
        )
        assert (
            admin.patch(
                path,
                headers=headers(admin),
                json={"expected_version": before, "application_access": True},
            ).status_code
            == 409
        )
        restored = admin.patch(
            path,
            headers=headers(admin),
            json={
                "expected_version": changed.json()["version"],
                "application_access": True,
            },
        )
        assert restored.status_code == 200
        from datetime import UTC, datetime, timedelta

        auth = admin.app.state.auth
        instant = datetime.now(UTC) + timedelta(seconds=61)
        auth.clock = lambda: instant
        agent.app.state.auth.clock = lambda: instant
        session = activate_login(agent, auth_env.mailbox, user["email"])
        assert session["user"]["role"] == "AGENT_SAISIE"
        history = admin.get("/api/v1/audit-events/").json()
        assert "Accès à SIGRE modifié" in str(history)


def activate_login(client, mailbox, email):
    from tests.auth.test_access import PASSWORD

    h = headers(client)
    previous_files = set(mailbox.glob("*.json"))
    assert (
        client.post(
            "/api/v1/auth/login", headers=h, json={"email": email, "password": PASSWORD}
        ).status_code
        == 202
    )
    import json

    delivered = [
        json.loads(p.read_text()) for p in set(mailbox.glob("*.json")) - previous_files
    ]
    code = next(
        m["value"] for m in delivered if m["recipient"] == email and m["kind"] == "otp"
    )
    response = client.post("/api/v1/auth/otp/verify", headers=h, json={"code": code})
    assert response.status_code == 200
    return response.json()


def test_no_role_deactivation_preserves_removed_access(admin, auth_env):
    admin.app.state.auth.provision_context("test", "Access test")
    admin.post(
        "/api/v1/access/invitations",
        headers=headers(admin),
        json={"email": "no-role@example.test", "full_name": "No Role", "role": None},
    )
    with TestClient(
        create_app(auth_env.url), base_url="http://localhost"
    ) as user_client:
        activate(user_client, auth_env.mailbox, "no-role@example.test")
    user = next(
        x
        for x in admin.get("/api/v1/access/users").json()["items"]
        if x["email"] == "no-role@example.test"
    )
    path = f"/api/v1/access/users/{user['id']}"
    changed = admin.patch(
        path + "/application-access",
        headers=headers(admin),
        json={"expected_version": user["version"], "application_access": False},
    ).json()
    deactivated = admin.patch(
        path,
        headers=headers(admin),
        json={"expected_version": changed["version"], "deactivate": True},
    )
    assert deactivated.status_code == 200
    assert deactivated.json()["application_access"] is False
    assert deactivated.json()["role"] is None
    assert deactivated.json()["state"] == "inactive"
    current = next(
        x
        for x in admin.get("/api/v1/access/users").json()["items"]
        if x["id"] == user["id"]
    )
    assert current["state"] == "inactive"
    assert current["application_access"] is False


def test_local_admin_cannot_override_keycloak_access_or_own_access(admin, auth_env):
    from sqlalchemy.orm import Session

    from app.auth.models import User
    from tests.auth.test_access import PASSWORD

    auth = admin.app.state.auth
    with Session(auth.engine) as db, db.begin():
        target = User(
            email="directory@example.test",
            full_name="Directory User",
            role="AGENT_SAISIE",
            state="active",
            identity_source="keycloak",
        )
        db.add(target)
        db.flush()
        identifier, version = target.id, target.version
    response = admin.patch(
        f"/api/v1/access/users/{identifier}/application-access",
        headers=headers(admin),
        json={"expected_version": version, "application_access": False},
    )
    assert response.status_code == 403
    current = next(
        x
        for x in admin.get("/api/v1/access/users").json()["items"]
        if x["id"] == identifier
    )
    assert current["application_access"] is True
    own = admin.get("/api/v1/auth/session").json()["user"]["id"]
    own_row = next(
        x for x in admin.get("/api/v1/access/users").json()["items"] if x["id"] == own
    )
    assert (
        admin.patch(
            f"/api/v1/access/users/{own}/application-access",
            headers=headers(admin),
            json={"expected_version": own_row["version"], "application_access": False},
        ).status_code
        == 403
    )
    with TestClient(create_app(auth_env.url), base_url="http://localhost") as directory:
        assert (
            directory.post(
                "/api/v1/auth/login",
                headers=headers(directory),
                json={"email": "directory@example.test", "password": PASSWORD},
            ).status_code
            == 401
        )


def test_application_access_migration_preserves_existing_accounts_and_refuses_loss(
    admin, auth_env
):
    import pytest
    from alembic import command
    from alembic.config import Config

    config = Config("alembic.ini")
    before = admin.get("/api/v1/access/users").json()["items"][0]
    command.downgrade(config, "0060_attachment_limit")
    command.upgrade(config, "head")
    after = admin.get("/api/v1/access/users").json()["items"][0]
    assert after["id"] == before["id"]
    assert after["role"] == "ADMIN_PLATEFORME"
    assert after["application_access"] is True
    assert after["identity_source"] == "standard"
    response = admin.post(
        "/api/v1/access/invitations",
        headers=headers(admin),
        json={
            "email": "migration-waiting@example.test",
            "full_name": "Migration Waiting",
            "role": None,
        },
    )
    assert response.status_code == 201
    with pytest.raises(
        RuntimeError, match="Refusing to discard application access decisions"
    ):
        command.downgrade(config, "0060_attachment_limit")
    assert any(
        x["email"] == "migration-waiting@example.test" and x["role"] is None
        for x in admin.get("/api/v1/access/users").json()["items"]
    )


def test_unassigned_account_cannot_have_partner_binding(admin):
    from datetime import UTC, datetime

    from sqlalchemy.exc import IntegrityError
    from sqlalchemy.orm import Session

    from app.auth.models import User
    from app.planning.core.models import Partner

    auth = admin.app.state.auth
    auth.provision_context("test", "Binding constraint test")
    with Session(auth.engine) as db, db.begin():
        partner = Partner(
            context_id="MJL",
            name="Disposable organization",
            creator_id=admin.get("/api/v1/auth/session").json()["user"]["id"],
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        db.add(partner)
        db.flush()
        partner_id = partner.id
    with (
        Session(auth.engine) as db,
        pytest.raises(IntegrityError, match="Partner scope requires a partner profile"),
        db.begin(),
    ):
        db.add(
            User(
                email="invalid-binding@example.test",
                full_name="Invalid Binding",
                role=None,
                partner_id=partner_id,
            )
        )
        db.flush()


@pytest.mark.parametrize("admitted", [True, False])
def test_admin_assigns_waiting_account_without_changing_admission(
    admin, auth_env, admitted
):
    from sqlalchemy.orm import Session

    from app.auth.models import User
    from tests.auth.test_access import PASSWORD

    admin.app.state.auth.provision_context("test", "Role assignment")
    email = "waiting-role@example.test"
    assert (
        admin.post(
            "/api/v1/access/invitations",
            headers=headers(admin),
            json={"email": email, "full_name": "Waiting Role", "role": None},
        ).status_code
        == 201
    )
    with TestClient(create_app(auth_env.url), base_url="http://localhost") as waiting:
        activate(waiting, auth_env.mailbox, email)
        item = next(
            x
            for x in admin.get("/api/v1/access/users").json()["items"]
            if x["email"] == email
        )
        if not admitted:
            item = admin.patch(
                f"/api/v1/access/users/{item['id']}/application-access",
                headers=headers(admin),
                json={"expected_version": item["version"], "application_access": False},
            ).json()
        response = admin.patch(
            f"/api/v1/access/users/{item['id']}",
            headers=headers(admin),
            json={"expected_version": item["version"], "role": "AGENT_SAISIE"},
        )
        assert response.status_code == 200, response.text
        assert response.json()["role"] == "AGENT_SAISIE"
        assert response.json()["application_access"] is admitted
        assert waiting.get("/api/v1/auth/session").status_code == 401
        if not admitted:
            assert (
                waiting.post(
                    "/api/v1/auth/login",
                    headers=headers(waiting),
                    json={"email": email, "password": PASSWORD},
                ).status_code
                == 401
            )
        stored = next(
            x
            for x in admin.get("/api/v1/access/users").json()["items"]
            if x["id"] == item["id"]
        )
        assert stored["role"] == "AGENT_SAISIE"
        history = admin.get("/api/v1/audit-events/?action=account_role_change")
        assert history.status_code == 200
        assert {
            "field": "Rôle",
            "before": None,
            "after": "Agent de saisie",
        } in history.json()["data"][0]["changes"]
        with Session(admin.app.state.auth.engine) as db, db.begin():
            sso = User(
                email="sso-role@example.test",
                role="AGENT_SAISIE",
                state="active",
                identity_source="keycloak",
            )
            db.add(sso)
            db.flush()
            sso_id = sso.id
        denied = admin.patch(
            f"/api/v1/access/users/{sso_id}",
            headers=headers(admin),
            json={
                "expected_version": 1,
                "role": "VALIDATEUR_DEFINITIF",
            },
        )
        assert denied.status_code == 409
        current = next(
            x
            for x in admin.get("/api/v1/access/users").json()["items"]
            if x["id"] == sso_id
        )
        assert current["role"] == "AGENT_SAISIE"
