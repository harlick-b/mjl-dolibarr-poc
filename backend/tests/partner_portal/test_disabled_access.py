from tests.auth.test_access import headers
from tests.execution.test_documents import upload
from tests.execution.test_execution import approved_execution_activity
from tests.planning.test_planning import admin as admin
from tests.planning.test_planning import planning as planning
from tests.planning.test_planning import references


def test_partner_invitation_and_document_sharing_are_disabled(planning):
    partner, _, _ = references(planning)
    invited = planning["admin"].post(
        "/api/v1/access/invitations",
        headers=headers(planning["admin"]),
        json={
            "email": "disabled@example.test",
            "full_name": "Disabled Partner",
            "role": "PARTENAIRE",
            "partner_id": partner["id"],
        },
    )
    assert invited.status_code == 422
    activity = approved_execution_activity(planning)
    document = upload(planning["agent"], activity["id"]).json()
    path = f"/api/v1/activities/{activity['id']}/documents/"
    listing = planning["validator"].get(path).json()["data"]
    assert not ({"share", "unshare"} & set(listing[0]["allowed_actions"]))
    denied = planning["validator"].patch(
        f"{path}{document['id']}/sharing/",
        headers=headers(planning["validator"]),
        json={"shared": True, "expected_version": 0},
    )
    assert denied.status_code == 403
    assert planning["agent"].get(f"{path}{document['id']}/download/").status_code == 200
    assert planning["validator"].get("/api/v1/partners/").status_code == 200
    assert planning["validator"].get("/api/v1/projects/").status_code == 200


def test_partner_login_and_existing_session_cannot_access_any_portal_route(planning):
    from fastapi.testclient import TestClient
    from sqlalchemy.orm import Session

    from app.auth.models import User
    from tests.auth.test_access import PASSWORD

    partner, _, project = references(planning)
    auth = planning["auth"]
    # Disposable historical identity: provisioning it through the app is forbidden.
    with Session(auth.engine) as db, db.begin():
        user = User(
            email="old-partner@example.test",
            full_name="Historical Partner",
            role="PARTENAIRE",
            partner_id=partner["id"],
            state="active",
            password_hash=auth.hasher.hash(PASSWORD),
        )
        db.add(user)
        db.flush()
        context, secret = auth.new_context(db, user)
        csrf = auth.csrf_token(context.id)
    with TestClient(planning["agent"].app, base_url="http://localhost") as client:
        client.cookies.set(auth.policy.cookie_name, secret)
        paths = [
            "profile/",
            "profile/logo/",
            "projects/",
            f"projects/{project['id']}/ptas/",
            "ptas/fixture/activities/",
            "activities/fixture/",
            "activities/fixture/fiche.pdf",
            "activities/fixture/documents/",
            "activities/fixture/documents/fixture/download/",
            "activities/fixture/documents/fixture/preview/",
        ]
        for path in paths:
            assert client.get(f"/api/v1/partner-portal/{path}").status_code in (
                401,
                403,
            )
        for path, body in [
            ("ptas/fixture/exports/", {"format": "csv"}),
        ]:
            response = client.post(
                f"/api/v1/partner-portal/{path}",
                headers={"Origin": "http://localhost", "X-CSRF-Token": csrf},
                json=body,
            )
            assert response.status_code in (401, 403), (path, response.text)
        for path in (
            "/api/v1/projects/",
            "/api/v1/audit-events/",
            "/api/v1/activities/fixture/",
        ):
            assert client.get(path).status_code == 401
        assert client.get("/api/v1/auth/session").status_code == 401
        client.cookies.clear()
        response = client.post(
            "/api/v1/auth/login",
            headers=headers(client),
            json={"email": "old-partner@example.test", "password": PASSWORD},
        )
        assert response.status_code == 401
        assert response.json()["code"] == "credentials_invalid"
