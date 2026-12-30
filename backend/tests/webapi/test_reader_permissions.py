# ruff: noqa: F401, F811
import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.models import User
from tests.execution.test_documents import upload
from tests.planning.test_amendments import (
    approved_activity,
    edit_amendment,
    open_amendment,
)
from tests.planning.test_planning import admin, planning


def reader(planning, role="OBSERVATEUR"):
    client = planning["agent2"]
    identifier = client.get("/api/v1/auth/session").json()["user"]["id"]
    with Session(planning["auth"].engine) as db, db.begin():
        user = db.get(User, identifier)
        user.role = role
        db.flush()
        _, secret = planning["auth"].new_context(db, user)
    client.cookies.set(planning["auth"].policy.cookie_name, secret)
    return client


@pytest.mark.parametrize("copied_profile", [None, "OBSERVATEUR", "GARDE_DES_SCEAUX"])
def test_oversight_reads_submitted_plan_without_amendment_text_or_files(
    planning, copied_profile
):
    item, category = approved_activity(planning)
    approved_file = upload(planning["agent"], item["id"], name="approved.png").json()
    draft = open_amendment(planning, item, reason="Confidential draft reason")
    changed = edit_amendment(
        planning, draft, category, "Unsubmitted secret description"
    )
    secret_file = upload(planning["agent"], item["id"], name="draft-secret.png").json()
    role = "OBSERVATEUR"
    if copied_profile:
        from tests.planning.test_planning import post

        original = (
            planning["admin"].get(f"/api/v1/access/roles/{copied_profile}/").json()
        )
        role = post(
            planning["admin"],
            "/api/v1/access/roles/",
            {
                "name": "Lecture protégée",
                "source_id": copied_profile,
                "source_version": original["version"],
                "permissions": original["permissions"],
            },
        ).json()["id"]
    client = reader(planning, role)
    path = f"/api/v1/activities/{item['id']}"
    response = client.get(path + "/")
    assert response.status_code == 200, response.text
    assert response.json()["description"] == item["description"]
    assert response.json()["amendment"] is None
    assert response.json()["candidate"] is None
    assert response.json()["allowed_actions"] == ["read"]
    execution = client.get(path + "/execution/")
    assert execution.status_code == 200, execution.text
    assert execution.json()["state"] == "approved"
    assert execution.json()["pause_reason"] != "amendment_pending"
    assert "secret" not in response.text.lower()
    documents = client.get(path + "/documents/")
    assert documents.status_code == 200, documents.text
    assert [row["id"] for row in documents.json()["data"]] == [approved_file["id"]]
    assert (
        client.get(path + f"/documents/{secret_file['id']}/download/").status_code
        == 404
    )
    # Searching a candidate-only name must not disclose its existence/counts.
    from app.planning.core.models import Activity

    with Session(planning["auth"].engine) as db, db.begin():
        db.get(Activity, item["id"]).name = "DraftOnlyNeedle"
    searched = client.get("/api/v1/audit-events/", params={"q": "DraftOnlyNeedle"})
    assert searched.status_code == 200, searched.text
    assert searched.json()["count"] == 0
    history = client.get("/api/v1/audit-events/", params={"activity": item["id"]})
    assert history.status_code == 200, history.text
    creation = [
        row for row in history.json()["data"] if row["action"] == "activity.create"
    ]
    assert creation and creation[0]["changes"] == []
    from tests.reports.test_annual_export import export
    from tests.reports.test_fiche import pdf_text

    fiche = client.get(path + "/fiche.pdf")
    assert fiche.status_code == 200, fiche.text
    exported_text = pdf_text(fiche)
    assert "draft-secret" not in exported_text and "Confidential" not in exported_text
    assert "approved.png" in exported_text
    annual = export(client, item["pta_id"])
    assert annual.status_code == 200, annual.text
    assert "DraftOnlyNeedle" not in annual.text
    assert "Modification en préparation" not in annual.text
    hidden = client.get(path + f"/amendments/{changed['amendment']['id']}/")
    assert hidden.status_code == 404, hidden.text


def test_gs_accounts_and_observer_boundaries_and_immediate_read_denial(planning):
    from tests.webapi.test_programming_permissions import grant

    item, _ = approved_activity(planning)
    client = reader(planning, "GARDE_DES_SCEAUX")
    accounts = client.get("/api/v1/access/users")
    assert accounts.status_code == 200, accounts.text
    assert accounts.json()["total"] >= 5
    assert all(
        not row.get("invitation") or not row["invitation"]["allowed_actions"]
        for row in accounts.json()["items"]
    )
    history = client.get("/api/v1/audit-events/")
    assert history.status_code == 200, history.text
    assert any(
        row["action"].startswith("invitation_") for row in history.json()["data"]
    )
    assert client.get("/api/v1/notifications/").status_code == 403
    client = reader(planning, "OBSERVATEUR")
    assert client.get("/api/v1/access/users").status_code == 403
    history = client.get("/api/v1/audit-events/")
    assert history.status_code == 200, history.text
    assert all(
        not row["action"].startswith("invitation_") for row in history.json()["data"]
    )
    grant(planning, "agent2", "history.activity_read", "deny")
    assert client.get(f"/api/v1/activities/{item['id']}/history/").status_code == 403
    assert client.get(f"/api/v1/activities/{item['id']}/revisions/").status_code == 403
    grant(planning, "agent2", "activity.export", "deny")
    assert client.get(f"/api/v1/activities/{item['id']}/fiche.pdf").status_code == 403
    grant(planning, "agent2", "dashboard.execution_read", "deny")
    grant(planning, "agent2", "dashboard.finance_read", "deny")
    assert client.get(f"/api/v1/ptas/{item['pta_id']}/dashboard/").status_code == 403


@pytest.mark.parametrize("copied", [False, True])
def test_ptf_reads_only_linked_approved_documents_without_sharing(planning, copied):
    from fastapi.testclient import TestClient

    from app.planning.core.models import Project
    from tests.auth.test_access import PASSWORD
    from tests.execution.test_documents import withdraw

    item, _ = approved_activity(planning)
    other, _ = approved_activity(planning)
    document = upload(planning["agent"], item["id"]).json()
    other_document = upload(planning["agent"], other["id"]).json()
    auth = planning["auth"]
    role = "PARTENAIRE"
    if copied:
        from tests.planning.test_planning import post

        original = planning["admin"].get("/api/v1/access/roles/PARTENAIRE/").json()
        role = post(
            planning["admin"],
            "/api/v1/access/roles/",
            {
                "name": "PTF copie",
                "source_id": "PARTENAIRE",
                "source_version": original["version"],
                "permissions": original["permissions"],
            },
        ).json()["id"]
    with Session(auth.engine) as db, db.begin():
        partner_id = db.get(Project, item["project_id"]).partner_id
        user = User(
            email="reader-partner@example.test",
            full_name="PTF test",
            role=role,
            partner_id=partner_id,
            state="active",
            password_hash=auth.hasher.hash(PASSWORD),
        )
        db.add(user)
        db.flush()
        _, secret = auth.new_context(db, user)
    with TestClient(planning["agent"].app, base_url="http://localhost") as client:
        client.app.state.auth = auth
        client.cookies.set(auth.policy.cookie_name, secret)
        path = f"/api/v1/partner-portal/activities/{item['id']}"
        response = client.get(path + "/")
        assert response.status_code == 200, response.text
        assert "agent_ids" not in response.json()
        assert "example.test" not in response.text
        assert (
            client.get(path + "/documents/").json()["data"][0]["id"] == document["id"]
        )
        assert (
            client.get(path + f"/documents/{document['id']}/download/").status_code
            == 200
        )
        other_path = f"/api/v1/partner-portal/activities/{other['id']}"
        for suffix in (
            "/",
            "/documents/",
            f"/documents/{other_document['id']}/download/",
            "/fiche.pdf",
        ):
            assert client.get(other_path + suffix).status_code == 404
        assert client.get(f"/api/v1/activities/{item['id']}/").status_code == 403
        assert (
            withdraw(planning["agent"], item["id"], document["id"]).status_code == 201
        )
        assert (
            client.get(path + f"/documents/{document['id']}/download/").status_code
            == 404
        )


def test_unlinked_ptf_has_no_data_and_admin_can_link_once_with_audit(planning):
    import pytest
    from sqlalchemy import select

    from app.auth.models import Audit
    from app.controllers.account_administration import link_partner
    from app.controllers.authentication import AuthError
    from tests.auth.test_access import headers
    from tests.planning.test_planning import references

    partner, _, _ = references(planning)
    other, _, _ = references(planning)
    auth = planning["auth"]
    with Session(auth.engine) as db, db.begin():
        user = User(
            password_hash=auth.hasher.hash("Synthetic!93"),
            email="unlinked@example.test",
            full_name="PTF",
            role="PARTENAIRE",
            state="active",
        )
        db.add(user)
        db.flush()
        user_id, version = user.id, user.version
        _, secret = auth.new_context(db, user)
    client = planning["agent2"]
    client.cookies.set(auth.policy.cookie_name, secret)
    assert client.get("/api/v1/partner-portal/projects/").status_code == 403
    admin = planning["admin"]
    credentials = (
        admin.cookies.get(auth.policy.cookie_name),
        headers(admin)["X-CSRF-Token"],
    )
    with pytest.raises(AuthError) as error:
        link_partner(user_id, partner["id"], version + 1, auth, *credentials)
    assert error.value.code == "account_stale"
    link_partner(user_id, partner["id"], version, auth, *credentials)
    assert client.get("/api/v1/partner-portal/projects/").status_code == 401
    with Session(auth.engine) as db, db.begin():
        _, secret = auth.new_context(db, db.get(User, user_id))
    client.cookies.set(auth.policy.cookie_name, secret)
    assert client.get("/api/v1/partner-portal/projects/").status_code == 200
    with pytest.raises(AuthError) as error:
        link_partner(user_id, other["id"], version + 1, auth, *credentials)
    assert error.value.code == "account_ineligible"
    with Session(auth.engine) as db:
        user = db.get(User, user_id)
        assert user.partner_id == partner["id"]
        events = list(
            db.scalars(
                select(Audit).where(
                    Audit.target == user_id, Audit.action == "account_partner_link"
                )
            )
        )
        assert len(events) == 1
        assert events[0].details["partner_name"] == partner["name"]


def test_dashboard_does_not_offer_declaration_to_request_only_actor(planning):
    from tests.execution.test_reversement import confirmed_virement
    from tests.webapi.test_programming_permissions import grant

    item, _, _, _, _ = confirmed_virement(planning)
    path = f"/api/v1/ptas/{item['pta_id']}/dashboard/"
    before = planning["agent"].get(path)
    assert before.status_code == 200, before.text
    assert any(
        row["action"] == "declare_reversement"
        for row in before.json()["attention"]["items"]
    )
    grant(planning, "agent", "repayment.declare", "deny")
    after = planning["agent"].get(path)
    assert after.status_code == 200, after.text
    assert all(
        row["action"] != "declare_reversement"
        for row in after.json()["attention"]["items"]
    )
    requests = planning["agent"].get(
        f"/api/v1/activities/{item['id']}/reversement-requests/"
    )
    assert requests.status_code == 200, requests.text
    assert requests.json()["allowed_actions"] == ["submit"]


def test_financial_attachments_require_upload_permission_without_blocking_plain_request(
    planning,
):
    import json

    from tests.auth.test_access import headers
    from tests.execution.test_documents import png
    from tests.execution.test_reversement import confirmed_virement
    from tests.planning.test_planning import post
    from tests.webapi.test_programming_permissions import grant

    item, source, _, confirmation, _ = confirmed_virement(planning)
    grant(planning, "agent", "document.upload", "deny")
    metadata = json.dumps(
        {"name": "preuve.png", "observation": "Justification"}
    ).encode()
    upload_headers = {
        **headers(planning["agent"]),
        "Content-Type": "image/png",
        "X-Request-Metadata-Length": str(len(metadata)),
        "X-Expected-Version": str(confirmation["activity_version"]),
        "X-Expected-Approved-Revision-Id": item["approved_revision_id"],
        "X-Request-Amount": "100",
        "X-Expected-Disbursement-Request-Id": source["id"],
    }
    for resource in (
        "disbursement-requests",
        "virement-requests",
        "reversement-requests",
    ):
        response = planning["agent"].post(
            f"/api/v1/activities/{item['id']}/{resource}/with-attachment/",
            headers=upload_headers,
            content=metadata + png(),
        )
        assert response.status_code == 403, response.text
    plain = post(
        planning["agent"],
        f"/api/v1/activities/{item['id']}/reversement-requests/",
        {
            "expected_version": confirmation["activity_version"],
            "expected_approved_revision_id": item["approved_revision_id"],
        },
    )
    assert plain.status_code == 201, plain.text
