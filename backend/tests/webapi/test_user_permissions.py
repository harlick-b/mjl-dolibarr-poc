# ruff: noqa: F401, F811
from tests.planning.test_planning import admin, patch, planning, post


def test_individual_exception_changes_next_request_and_preserves_session(planning):
    client, agent = planning["admin"], planning["agent"]
    user_id = agent.get("/api/v1/auth/session").json()["user"]["id"]
    path = f"/api/v1/access/users/{user_id}/permissions"
    initial = client.get(path)
    assert initial.status_code == 200, initial.text
    assert agent.get("/api/v1/partners/").status_code == 200
    saved = patch(
        client,
        path,
        {
            "expected_version": initial.json()["version"],
            "role_version": initial.json()["role_version"],
            "exceptions": {"partner.read": "deny"},
        },
    )
    assert saved.status_code == 200, saved.text
    assert agent.get("/api/v1/partners/").status_code == 403
    assert agent.get("/api/v1/auth/session").json()["state"] == "verified"
    inherited = patch(
        client,
        path,
        {
            "expected_version": saved.json()["version"],
            "role_version": saved.json()["role_version"],
            "exceptions": {},
        },
    )
    assert inherited.status_code == 200, inherited.text
    assert agent.get("/api/v1/partners/").status_code == 200
    assert inherited.json()["exceptions"] == {}
    assert (
        patch(
            client,
            path,
            {
                "expected_version": initial.json()["version"],
                "role_version": initial.json()["role_version"],
                "exceptions": {},
            },
        ).status_code
        == 409
    )
    assert agent.get(path).status_code == 403


def test_custom_assignment_clears_exceptions_and_blocks_used_role_deactivation(
    planning, auth_env
):
    from tests.planning.test_planning import login_existing

    client, agent = planning["admin"], planning["agent"]
    user_id = agent.get("/api/v1/auth/session").json()["user"]["id"]
    path = f"/api/v1/access/users/{user_id}"
    rights = client.get(path + "/permissions").json()
    assert (
        patch(
            client,
            path + "/permissions",
            {
                "expected_version": rights["version"],
                "role_version": rights["role_version"],
                "exceptions": {"partner.create": "allow"},
            },
        ).status_code
        == 200
    )
    role = post(
        client,
        "/api/v1/access/roles/",
        {"name": "Lecture projets", "permissions": ["partner.read", "project.read"]},
    ).json()
    user = next(
        u
        for u in client.get("/api/v1/access/users").json()["items"]
        if u["id"] == user_id
    )
    assigned = patch(
        client, path, {"expected_version": user["version"], "role": role["id"]}
    )
    assert assigned.status_code == 200, assigned.text
    assert client.get(path + "/permissions").json()["exceptions"] == {}
    from sqlalchemy import select
    from sqlalchemy.orm import Session

    from app.audit.presentation import public_changes
    from app.auth.models import Audit

    with Session(client.app.state.auth.engine) as db:
        event = db.scalar(
            select(Audit)
            .where(Audit.action == "account_role_change", Audit.target == user_id)
            .order_by(Audit.id.desc())
        )
        changes = public_changes(event)
        assert any(row["after"] == "Lecture projets" for row in changes)
        assert any(
            row["before"] == "Créer un partenaire : Autoriser"
            and row["after"] == "Selon le rôle"
            for row in changes
        )
        assert event.business["cleared_exceptions"] == {"partner.create": "allow"}
    assert agent.get("/api/v1/auth/session").status_code == 401
    from sqlalchemy import text

    with client.app.state.auth.engine.begin() as db:
        db.execute(
            text(
                "UPDATE auth_otp SET sent_at=sent_at-interval '2 minutes' "
                "WHERE user_id=:id"
            ),
            {"id": user_id},
        )
    login_existing(agent, auth_env.mailbox, "agent@example.test")
    session = agent.get("/api/v1/auth/session").json()["user"]
    assert session["role_name"] == "Lecture projets"
    assert session["role_profile"] == "AGENT_SAISIE"
    assert agent.get("/api/v1/partners/").status_code == 200
    assert post(agent, "/api/v1/partners/", {"name": "Forbidden"}).status_code == 403
    assert (
        patch(
            client,
            f"/api/v1/access/roles/{role['id']}/status/",
            {"expected_version": role["version"], "active": False},
        ).status_code
        == 409
    )
    listed = client.get("/api/v1/access/users?role=" + role["id"]).json()
    assert listed["total"] == 1 and listed["items"][0]["role_name"] == "Lecture projets"


def test_sso_exceptions_and_ptf_link_preserve_source_boundary(planning):
    from sqlalchemy import select
    from sqlalchemy.orm import Session

    from app.auth.models import User
    from app.controllers.roles import record_role_audit

    client = planning["admin"]
    source = client.get("/api/v1/access/roles/PARTENAIRE/").json()
    role = post(
        client,
        "/api/v1/access/roles/",
        {
            "name": "PTF lecture",
            "source_id": "PARTENAIRE",
            "source_version": source["version"],
            "permissions": source["permissions"],
        },
    ).json()
    # Seed an SSO account directly; identity-source conversion is forbidden.
    # This tests local permission ownership, not provider provisioning/mapping.
    with Session(client.app.state.auth.engine) as db, db.begin():
        user = User(
            email="ptf-sso@example.test",
            full_name="PTF Test",
            identity_source="keycloak",
            state="active",
            role=role["id"],
            application_access=True,
        )
        db.add(user)
        db.flush()
        user_id = user.id
    result = client.get(
        "/api/v1/access/users?identity_source=keycloak&application_access=true"
    ).json()
    assert result["total"] == 1 and result["items"][0]["id"] == user_id
    target = result["items"][0]
    path = f"/api/v1/access/users/{user_id}"
    denied_role = patch(
        client,
        path,
        {"expected_version": target["version"], "role": "AGENT_SAISIE"},
    )
    assert denied_role.status_code == 409
    assert denied_role.json()["code"] == "account_ineligible"
    assert (
        patch(
            client,
            path + "/application-access",
            {"expected_version": target["version"], "application_access": False},
        ).status_code
        == 403
    )
    rights = client.get(path + "/permissions").json()
    assert rights["editable"] is True
    changed = patch(
        client,
        path + "/permissions",
        {
            "expected_version": rights["version"],
            "role_version": rights["role_version"],
            "exceptions": {"document.download": "deny"},
        },
    )
    assert changed.status_code == 200, changed.text
    assert (
        patch(
            client,
            path + "/permissions",
            {
                "expected_version": changed.json()["version"],
                "role_version": rights["role_version"],
                "exceptions": {"partner.create": "allow"},
            },
        ).status_code
        == 422
    )
    retained = client.get(path + "/permissions").json()
    assert retained["exceptions"] == {"document.download": "deny"}
    assert retained["version"] == changed.json()["version"]
    partner = post(
        planning["validator"], "/api/v1/partners/", {"name": "Organisme lié"}
    ).json()
    options = client.get("/api/v1/access/partner-options/?q=Organisme").json()
    assert options["count"] == 1 and options["data"][0]["id"] == partner["id"]
    link = post(
        client,
        path + "/partner",
        {"expected_version": target["version"], "partner_id": partner["id"]},
    )
    assert link.status_code == 204, link.text
    import pytest
    from sqlalchemy import text
    from sqlalchemy.exc import IntegrityError

    for update in ("partner_id=NULL", "role='AGENT_SAISIE'"):
        with pytest.raises(IntegrityError), client.app.state.auth.engine.begin() as db:
            db.execute(
                text(f"UPDATE auth_user SET {update} WHERE id=:id"), {"id": user_id}
            )
    with client.app.state.auth.engine.begin() as db:
        db.execute(
            text("UPDATE auth_user SET full_name='PTF renommé' WHERE id=:id"),
            {"id": user_id},
        )
    other_id = planning["agent"].get("/api/v1/auth/session").json()["user"]["id"]
    with pytest.raises(IntegrityError), client.app.state.auth.engine.begin() as db:
        db.execute(
            text("UPDATE auth_user SET partner_id=:partner WHERE id=:id"),
            {"id": other_id, "partner": partner["id"]},
        )
    current = client.get("/api/v1/access/users?identity_source=keycloak").json()[
        "items"
    ][0]
    assert current["partner_name"] == "Organisme lié"
    assert "link_partner" not in current["allowed_actions"]
    assert (
        post(
            client,
            path + "/partner",
            {"expected_version": current["version"], "partner_id": partner["id"]},
        ).status_code
        == 409
    )


def test_pending_custom_invitation_locks_role_and_activates(planning, auth_env):
    from fastapi.testclient import TestClient

    from tests.auth.test_access import activate

    client = planning["admin"]
    role = post(
        client,
        "/api/v1/access/roles/",
        {"name": "Lecteur", "permissions": ["partner.read"]},
    ).json()
    invited = post(
        client,
        "/api/v1/access/invitations",
        {
            "email": "custom@example.test",
            "full_name": "Lecteur Test",
            "role": role["id"],
        },
    )
    assert invited.status_code == 201, invited.text
    detail = client.get(f"/api/v1/access/roles/{role['id']}/").json()
    assert detail["pending_invitation_count"] == 1 and detail["user_count"] == 1
    assert (
        patch(
            client,
            f"/api/v1/access/roles/{role['id']}/status/",
            {"expected_version": role["version"], "active": False},
        ).status_code
        == 409
    )
    with TestClient(client.app, base_url="http://localhost") as new:
        new.app.state.auth.policy = new.app.state.auth.policy.model_copy(
            update={"lifecycle_database": new.app.state.auth.engine.url.database}
        )
        activate(new, auth_env.mailbox, "custom@example.test")
        assert new.get("/api/v1/partners/").status_code == 200
        assert new.get("/api/v1/access/users").status_code == 403


def test_concurrent_permission_saves_and_role_changes_cannot_overwrite_choices(
    planning,
):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    from tests.auth.test_access import headers

    client = planning["admin"]
    user_id = planning["agent"].get("/api/v1/auth/session").json()["user"]["id"]
    path = f"/api/v1/access/users/{user_id}/permissions"
    original = client.get(path).json()
    request_headers = headers(client)
    barrier = Barrier(2)

    def save(effect):
        barrier.wait(timeout=10)
        return client.patch(
            path,
            headers=request_headers,
            json={
                "expected_version": original["version"],
                "role_version": original["role_version"],
                "exceptions": {"partner.read": effect},
            },
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(save, ["allow", "deny"]))
    assert sorted(r.status_code for r in results) == [200, 409]
    winner = next(r.json() for r in results if r.status_code == 200)
    current = client.get(path).json()
    assert current["exceptions"] == winner["exceptions"]
    assert current["version"] == original["version"] + 1
    events = client.get("/api/v1/audit-events/").json()["data"]
    assert len([e for e in events if e["action"] == "account_permissions_change"]) == 1
    expected = 403 if current["exceptions"]["partner.read"] == "deny" else 200
    assert planning["agent"].get("/api/v1/partners/").status_code == expected

    role_path = "/api/v1/access/roles/AGENT_SAISIE/"
    role = client.get(role_path).json()
    changed = patch(
        client, role_path, {"expected_version": role["version"], "permissions": []}
    )
    assert changed.status_code == 200, changed.text
    stale = client.patch(
        path,
        headers=request_headers,
        json={
            "expected_version": current["version"],
            "role_version": current["role_version"],
            "exceptions": {},
        },
    )
    assert stale.status_code == 409
    assert client.get(path).json()["exceptions"] == winner["exceptions"]
