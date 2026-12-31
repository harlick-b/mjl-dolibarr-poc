# ruff: noqa: F401, F811
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from tests.execution.test_reversement import confirmed_virement, reversement_path
from tests.planning.test_planning import admin, planning, post
from tests.planning.test_transfers import approve_transfer


def submit_request(clients, activity, version):
    path = f"/api/v1/activities/{activity['id']}/reversement-requests/"
    response = post(
        clients["agent"],
        path,
        {
            "expected_version": version,
            "expected_approved_revision_id": activity["approved_revision_id"],
        },
    )
    assert response.status_code == 201, response.text
    return path, response.json()


def review(clients, path, request, role, decision):
    response = post(
        clients[role],
        f"{path}{request['id']}/decisions/",
        {"expected_version": request["activity_version"], "decision": decision},
    )
    assert response.status_code == 201, response.text
    return response.json()


def approve_reversement(clients, activity, version):
    path, request = submit_request(clients, activity, version)
    request = review(clients, path, request, "supervisor", "prevalidate")
    return review(clients, path, request, "validator", "approve")


@pytest.mark.parametrize("view", ["list", "detail"])
def test_confirmed_virement_reads_follow_reversement_review(planning, view):
    activity, _source, virement, confirmation, _ = confirmed_virement(planning)
    path = f"/api/v1/activities/{activity['id']}/virement-requests/"
    if view == "detail":
        path += f"{virement['id']}/"

    def assert_read(state, actions):
        response = planning["agent"].get(path)
        assert response.status_code == 200, response.text
        payload = response.json()
        row = payload["data"][0] if view == "list" else payload
        assert row["id"] == virement["id"]
        assert row["reversement"]["request_state"] == state
        assert row["reversement"]["required_amount"] == "100000"
        assert row["reversement"]["allowed_actions"] == actions

    assert_read(None, ["read"])
    request_path, request = submit_request(
        planning, activity, confirmation["activity_version"]
    )
    assert_read("submitted", ["read"])
    request = review(planning, request_path, request, "supervisor", "prevalidate")
    assert_read("prevalidated", ["read"])
    review(planning, request_path, request, "validator", "approve")
    assert_read("approved", ["read", "declare"])


def transfer_request(clients, activity):
    current = clients["agent"].get(f"/api/v1/activities/{activity['id']}/").json()
    year = current["placement_year"] + 1
    pta_path = f"/api/v1/projects/{activity['project_id']}/ptas/"
    target = clients["supervisor"].get(f"{pta_path}{year}/").json()["pta"]
    if target is None:
        created = post(
            clients["supervisor"], pta_path, {"year": year, "name": f"PTA {year}"}
        )
        assert created.status_code == 201, created.text
        target = created.json()
    response = post(
        clients["agent"],
        f"/api/v1/activities/{activity['id']}/transfers/",
        {
            "expected_version": current["version"],
            "expected_approved_revision_id": current["approved_revision_id"],
            "target_pta_id": target["id"],
            "reason": "Reporter la programmation.",
            "planned_start": current["planned_start"],
            "planned_end": f"{year}-12-31",
            "tasks": [
                {
                    "id": task["id"],
                    "planned_start": task["planned_start"],
                    "planned_end": task["planned_end"],
                    "subtasks": [],
                }
                for task in current["tasks"]
            ],
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


@pytest.mark.parametrize("prevalidated", [False, True])
def test_transfer_pauses_reversement_review_and_cancels_pending_request(
    planning, prevalidated
):
    activity, _source, _virement, confirmation, _ = confirmed_virement(planning)
    path, request = submit_request(planning, activity, confirmation["activity_version"])
    if prevalidated:
        request = review(planning, path, request, "supervisor", "prevalidate")
    transfer = transfer_request(planning, activity)
    actor = "validator" if prevalidated else "supervisor"
    listed = planning[actor].get(path)
    assert listed.status_code == 200, listed.text
    assert listed.json()["data"][0]["allowed_actions"] == ["read"]
    blocked = post(
        planning[actor],
        f"{path}{request['id']}/decisions/",
        {
            "expected_version": transfer["activity_version"],
            "decision": "approve" if prevalidated else "prevalidate",
        },
    )
    assert blocked.status_code == 409, blocked.text
    moved = approve_transfer(planning, activity, transfer)
    after = planning["agent"].get(f"{path}{request['id']}/").json()
    assert after["state"] == "cancelled"
    assert after["cancellation"]["reason"]
    _, replacement = submit_request(planning, moved, moved["version"])
    assert replacement["id"] != request["id"]


def test_transfer_blocks_new_reversement_submission(planning):
    activity, _source, _virement, _confirmation, _ = confirmed_virement(planning)
    transfer = transfer_request(planning, activity)
    path = f"/api/v1/activities/{activity['id']}/reversement-requests/"
    assert planning["agent"].get(path).json()["allowed_actions"] == []
    denied = post(
        planning["agent"],
        path,
        {
            "expected_version": transfer["activity_version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
        },
    )
    assert denied.status_code == 409, denied.text


def test_reversement_database_preserves_approval_and_requires_reviewed_declaration(
    planning,
):
    activity, _source, virement, confirmation, _ = confirmed_virement(planning)
    path, request = submit_request(planning, activity, confirmation["activity_version"])
    with pytest.raises(DBAPIError):
        with Session(planning["auth"].engine) as db, db.begin():
            db.execute(
                text(
                    "UPDATE pta_reversement_request SET state='approved' WHERE id=:id"
                ),
                {"id": request["id"]},
            )
    # A pending request cannot authorize a repayment, even through direct SQL.
    with pytest.raises(DBAPIError):
        with Session(planning["auth"].engine) as db, db.begin():
            db.execute(
                text("""
              INSERT INTO pta_reversement_declaration
                (id,activity_id,request_id,confirmation_id,revision,amount,
                 return_date,actor_id,recorded_at,reversement_request_id)
              SELECT 'invalid-link',v.activity_id,v.id,c.id,1,100000,
                (clock_timestamp() AT TIME ZONE 'Africa/Porto-Novo')::date,
                c.actor_id,clock_timestamp(),:request_id
              FROM pta_virement_request v
              JOIN pta_virement_confirmation c ON c.request_id=v.id
              WHERE v.id=:virement_id
            """),
                {"request_id": request["id"], "virement_id": virement["id"]},
            )
    request = review(planning, path, request, "supervisor", "prevalidate")
    request = review(planning, path, request, "validator", "approve")
    for sql in (
        "UPDATE pta_reversement_request SET amount=amount+1 WHERE id=:id",
        "DELETE FROM pta_reversement_request WHERE id=:id",
        "UPDATE pta_reversement_decision "
        "SET decided_at=decided_at+interval '1 day' WHERE request_id=:id",
        "DELETE FROM pta_reversement_decision WHERE request_id=:id",
    ):
        with pytest.raises(DBAPIError):
            with Session(planning["auth"].engine) as db, db.begin():
                db.execute(text(sql), {"id": request["id"]})
    declared = post(
        planning["agent"],
        reversement_path(activity, virement),
        {
            "expected_version": request["activity_version"],
            "return_date": datetime.now(ZoneInfo("Africa/Porto-Novo"))
            .date()
            .isoformat(),
        },
    )
    assert declared.status_code == 201, declared.text
    assert declared.json()["returned_amount"] == "100000"
    with pytest.raises(RuntimeError, match="approval history"):
        command.downgrade(Config("alembic.ini"), "0057_project_supervisors")
    assert (
        planning["agent"].get(f"{path}{request['id']}/").json()["state"] == "approved"
    )


def test_reversement_attachment_accepts_30_mib_and_rejects_oversize(
    planning, financial_attachment_store
):
    import json

    from tests.auth.test_access import headers
    from tests.execution.test_documents import png

    activity, _, _, confirmation, _ = confirmed_virement(planning)
    path = f"/api/v1/activities/{activity['id']}/reversement-requests/"
    metadata = json.dumps({"name": "preuve.png", "observation": "Reversement"}).encode()
    content = png().ljust(31_457_280, b"\0")
    upload_headers = {
        **headers(planning["agent"]),
        "Content-Type": "image/png",
        "X-Request-Metadata-Length": str(len(metadata)),
        "X-Expected-Version": str(confirmation["activity_version"]),
        "X-Expected-Approved-Revision-Id": activity["approved_revision_id"],
    }
    oversized = planning["agent"].post(
        path + "with-attachment/",
        headers=upload_headers,
        content=metadata + content + b"x",
    )
    assert oversized.status_code == 422
    accepted = planning["agent"].post(
        path + "with-attachment/", headers=upload_headers, content=metadata + content
    )
    assert accepted.status_code == 201, accepted.text
    document = planning["validator"].get(f"{path}{accepted.json()['id']}/attachment/")
    assert document.status_code == 200
    assert document.content == content
    if financial_attachment_store is not None:
        from tests.webapi.test_programming_permissions import grant

        objects = financial_attachment_store
        objects.on_read = lambda: grant(
            planning, "validator", "document.download", "deny"
        )
        path = str(document.request.url)
        assert planning["validator"].get(path).status_code == 403
        reads = objects.reads
        assert planning["validator"].get(path).status_code == 403
        assert objects.reads == reads
