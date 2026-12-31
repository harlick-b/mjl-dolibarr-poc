# ruff: noqa: F401, F811
from tests.planning.test_planning import admin, planning, post


def test_admin_creates_independent_business_role_and_enforces_boundaries(planning):
    client = planning["admin"]
    roles = client.get("/api/v1/access/roles/")
    assert roles.status_code == 200, roles.text
    assert roles.json()["count"] == 7
    created = post(
        client,
        "/api/v1/access/roles/",
        {
            "name": "Lecture des projets",
            "permissions": ["partner.read", "project.read"],
        },
    )
    assert created.status_code == 201, created.text
    role = created.json()
    assert role["name"] == "Lecture des projets"
    assert role["key"].startswith("sigre_")
    assert role["permissions"] == ["partner.read", "project.read"]
    assert client.get(created.headers["location"]).json()["id"] == role["id"]
    assert (
        post(
            client,
            "/api/v1/access/roles/",
            {
                "name": "Accès interdit",
                "permissions": ["roles.manage"],
            },
        ).status_code
        == 422
    )
    assert (
        post(
            client,
            "/api/v1/access/roles/",
            {
                "name": "Dépendance manquante",
                "permissions": ["project.read"],
            },
        ).status_code
        == 422
    )
    assert (
        post(
            client,
            "/api/v1/access/roles/",
            {
                "name": "Copie interdite",
                "source_id": "ADMIN_PLATEFORME",
                "source_version": 1,
                "permissions": [],
            },
        ).status_code
        == 403
    )
    assert planning["agent"].get("/api/v1/access/roles/").status_code == 403


def test_role_edit_restoration_and_audit_apply_without_new_login(planning):
    from tests.planning.test_planning import patch
    from tests.webapi.test_programming_permissions import grant

    client, agent = planning["admin"], planning["agent"]
    path = "/api/v1/access/roles/AGENT_SAISIE/"
    original = client.get(path).json()
    grant(planning, "agent", "partner.create", "allow")
    grant(planning, "agent2", "partner.read", "deny")
    assert agent.get("/api/v1/partners/").status_code == 200
    impact = post(
        client,
        path + "impact/",
        {"expected_version": original["version"], "permissions": []},
    )
    assert impact.status_code == 200, impact.text
    assert impact.json()["user_count"] == original["user_count"]
    assert impact.json()["exception_user_count"] == 2
    changed = patch(
        client, path, {"expected_version": original["version"], "permissions": []}
    )
    assert changed.status_code == 200, changed.text
    assert agent.get("/api/v1/partners/").status_code == 403
    assert (
        patch(
            client,
            path,
            {
                "expected_version": original["version"],
                "permissions": original["permissions"],
            },
        ).status_code
        == 409
    )
    restored = post(
        client, path + "restore/", {"expected_version": changed.json()["version"]}
    )
    assert restored.status_code == 200, restored.text
    assert agent.get("/api/v1/partners/").status_code == 200
    # Restoration preserves both explicit grants and denials for the same role.
    assert planning["agent2"].get("/api/v1/partners/").status_code == 403
    created = post(
        agent, "/api/v1/partners/", {"name": "Exception conservée", "description": ""}
    )
    assert created.status_code == 201, created.text
    history = client.get("/api/v1/audit-events/").json()["data"]
    assert any(row["action"] == "role_restore" for row in history)
    assert (
        patch(
            client,
            "/api/v1/access/roles/ADMIN_PLATEFORME/",
            {"expected_version": 1, "permissions": []},
        ).status_code
        == 403
    )


def test_roles_pagination_copy_and_inactive_lifecycle(planning):
    from tests.planning.test_planning import patch

    client = planning["admin"]
    first = client.get("/api/v1/access/roles/?limit=2").json()
    second = client.get(first["next"]).json()
    assert not ({r["id"] for r in first["data"]} & {r["id"] for r in second["data"]})
    assert client.get(second["previous"]).json()["data"] == first["data"]
    assert client.get("/api/v1/access/roles/?limit=101").status_code == 422
    assert client.get("/api/v1/access/roles/?cursor=invalid").status_code == 422
    source = client.get("/api/v1/access/roles/OBSERVATEUR/").json()
    created = post(
        client,
        "/api/v1/access/roles/",
        {
            "name": "Observateur régional",
            "source_id": source["id"],
            "source_version": source["version"],
            "permissions": source["permissions"],
        },
    )
    assert created.status_code == 201, created.text
    role = created.json()
    path = f"/api/v1/access/roles/{role['id']}/"
    assert role["profile"] == "OBSERVATEUR"
    assert (
        patch(
            client,
            path,
            {
                "expected_version": role["version"],
                "permissions": source["permissions"] + ["partner.create"],
            },
        ).status_code
        == 422
    )
    updated = patch(
        client, path, {"expected_version": role["version"], "permissions": []}
    )
    assert updated.status_code == 200, updated.text
    role = client.get(path).json()
    assert role["permissions"] == []
    assert client.get("/api/v1/access/roles/OBSERVATEUR/").json() == source
    inactive = patch(
        client, path + "status/", {"expected_version": role["version"], "active": False}
    )
    assert inactive.status_code == 200, inactive.text
    assert "copy" not in inactive.json()["allowed_actions"]
    active = patch(
        client,
        path + "status/",
        {"expected_version": inactive.json()["version"], "active": True},
    )
    assert active.status_code == 200, active.text
    assert active.json()["active"] is True
    assert client.get("/api/v1/access/roles/OBSERVATEUR/").json() == source
    assert (
        patch(
            client,
            "/api/v1/access/roles/OBSERVATEUR/status/",
            {"expected_version": source["version"], "active": False},
        ).status_code
        == 403
    )


def test_assigned_user_invitation_counts_and_new_role_order(planning):
    from datetime import UTC, datetime, timedelta
    from uuid import uuid4

    from sqlalchemy.orm import Session

    from app.auth.models import Invitation, User
    from tests.planning.test_planning import patch

    client = planning["admin"]
    created = post(
        client, "/api/v1/access/roles/", {"name": "Rôle attribué", "permissions": []}
    ).json()
    path = "/api/v1/access/roles/AGENT_SAISIE/"
    before = client.get(path).json()
    with Session(client.app.state.auth.engine) as db, db.begin():
        target = User(
            email="role-assigned@example.test",
            role="AGENT_SAISIE",
            state="inactive",
            password_hash=client.app.state.auth.hasher.hash(uuid4().hex),
        )
        db.add(target)
        db.flush()
        identifier = target.id
    assert client.get(path).json()["user_count"] == before["user_count"] + 1
    with Session(client.app.state.auth.engine) as db, db.begin():
        target = db.get(User, identifier)
        target.state = "pending"
        db.add(
            Invitation(
                user_id=identifier,
                verifier="0" * 64,
                generation=str(uuid4()),
                expires_at=datetime.now(UTC) + timedelta(days=1),
            )
        )
    row = client.get(path).json()
    assert row["user_count"] == before["user_count"] + 1
    assert row["pending_invitation_count"] == before["pending_invitation_count"] + 1
    assert "deactivate" not in row["allowed_actions"]
    assert (
        patch(
            client,
            path + "status/",
            {"expected_version": row["version"], "active": False},
        ).status_code
        == 403
    )
    # The new role appears first by persisted creation order, not its random ID.
    assert (
        client.get("/api/v1/access/roles/?limit=1").json()["data"][0]["id"]
        == created["id"]
    )


def test_role_migration_preserves_native_configuration_and_refuses_data_loss(planning):
    import pytest
    from alembic import command
    from alembic.config import Config

    client = planning["admin"]
    native = client.get("/api/v1/access/roles/AGENT_SAISIE/").json()
    config = Config("alembic.ini")
    command.downgrade(config, "0066_action_permissions")
    command.upgrade(config, "head")
    assert client.get("/api/v1/access/roles/AGENT_SAISIE/").json() == native
    created = post(
        client,
        "/api/v1/access/roles/",
        {"name": "Conservation du rôle", "permissions": ["partner.read"]},
    ).json()
    with pytest.raises(RuntimeError, match="Cannot discard configured role metadata"):
        command.downgrade(config, "0066_action_permissions")
    retained = client.get(f"/api/v1/access/roles/{created['id']}/").json()
    assert retained["key"] == created["key"]
    assert retained["name"] == "Conservation du rôle"
    assert retained["permissions"] == ["partner.read"]
