from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.models import Audit, User
from tests.auth.test_access import admin as admin_fixture
from tests.planning.test_planning import planning as planning_fixture
from tests.planning.test_planning import references

admin = admin_fixture
planning = planning_fixture


def test_activity_status_matches_execution_without_per_row_queries(planning):
    from sqlalchemy import event

    from app.audit.group_status import administrative_status
    from tests.execution.test_disbursement import finish_activity
    from tests.execution.test_execution import approved_execution_activity

    incomplete = approved_execution_activity(planning)
    completed = finish_activity(planning)
    overspent = finish_activity(planning, amounts=(100_000, 600_000))
    expected = {}
    for activity in (incomplete, completed, overspent):
        response = planning["agent"].get(
            f"/api/v1/activities/{activity['id']}/execution/"
        )
        assert response.status_code == 200, response.text
        expected[activity["id"]] = administrative_status(response.json())
    assert expected == {
        incomplete["id"]: "realization",
        completed["id"]: "disbursement",
        overspent["id"]: "funding",
    }

    from sqlalchemy import text

    from tests.planning.test_amendments import open_amendment
    from tests.planning.test_planning import post
    from tests.planning.test_transfers import approve_transfer

    with Session(planning["auth"].engine) as db, db.begin():
        db.execute(text("DELETE FROM auth_abuse"))
    open_amendment(planning, incomplete, "Comparer le brouillon aux faits approuvés")
    transfer_source = (
        planning["agent"].get(f"/api/v1/activities/{completed['id']}/").json()
    )
    target_year = int(transfer_source["placement_year"]) + 1
    destination = (
        planning["supervisor"]
        .get(f"/api/v1/projects/{transfer_source['project_id']}/ptas/{target_year}/")
        .json()["pta"]
    )
    assert destination is not None
    transfer = post(
        planning["agent2"],
        f"/api/v1/activities/{completed['id']}/transfers/",
        {
            "expected_version": transfer_source["version"],
            "expected_approved_revision_id": transfer_source["approved_revision_id"],
            "reason": "Conserver les dates exécutées dans le programme suivant.",
            "target_pta_id": destination["id"],
            "planned_start": transfer_source["planned_start"],
            "planned_end": f"{target_year}-12-31",
            "tasks": [
                {
                    "id": task["id"],
                    "planned_start": task["planned_start"],
                    "planned_end": task["planned_end"],
                    "subtasks": [],
                }
                for task in transfer_source["tasks"]
            ],
        },
    )
    assert transfer.status_code == 201, transfer.text
    approve_transfer(planning, transfer_source, transfer.json())
    # The page-loaded evidence must match the existing execution detail after
    # a draft amendment and an approved transfer, including prior approvals.
    for activity in (incomplete, completed):
        response = planning["agent"].get(
            f"/api/v1/activities/{activity['id']}/execution/"
        )
        assert response.status_code == 200, response.text
        expected[activity["id"]] = administrative_status(response.json())

    def page(limit):
        statements = []

        def record(_connection, _cursor, statement, *_args):
            statements.append(statement)

        engine = planning["auth"].engine
        event.listen(engine, "before_cursor_execute", record)
        try:
            response = planning["validator"].get(
                "/api/v1/audit-groups/",
                params={"record_type": "activity", "limit": limit},
            )
        finally:
            event.remove(engine, "before_cursor_execute", record)
        assert response.status_code == 200, response.text
        return len(statements), response.json()["data"]

    one_count, one = page(1)
    three_count, three = page(3)
    assert len(one) == 1
    assert {row["record_id"]: row["current_status"] for row in three} == expected
    assert three_count == one_count


def test_current_status_filter_is_not_offered_or_silently_ignored(planning):
    client = planning["validator"]
    assert client.get("/api/v1/audit-groups/?status=reversement").status_code == 422
    assert (
        client.get("/api/v1/audit-groups/filter-options/?kind=status").status_code
        == 422
    )
    options = client.get("/api/v1/audit-groups/filter-options/?kind=record_type")
    assert options.status_code == 200, options.text
    assert "activity" in {row["id"] for row in options.json()["data"]}


def test_group_navigation_and_unresolved_evidence(planning):
    # Retained audit shapes are seeded without inventing current request records.
    # API assertions check grouping and navigation of legacy evidence.
    request_ids = [str(uuid4()) for _ in range(4)]
    with Session(planning["auth"].engine) as db, db.begin():
        actor = db.scalar(select(User.id).where(User.role == "VALIDATEUR_DEFINITIF"))
        for identifier in request_ids:
            for action in (
                "zero_spending.submit",
                "zero_spending.prevalidated",
                "zero_spending.approved",
                "zero_spending.cancel",
            ):
                db.add(
                    Audit(
                        action=action,
                        actor=actor,
                        target=identifier,
                        occurred_at=datetime(2026, 12, 1, tzinfo=UTC),
                        outcome="ok",
                        request_id=str(uuid4()),
                        business={"declaration_id": identifier},
                    )
                )
        legacy = Audit(
            action="reversement.declared",
            actor=actor,
            target=str(uuid4()),
            occurred_at=datetime(2026, 12, 1, tzinfo=UTC),
            outcome="ok",
            request_id=str(uuid4()),
            business={"declaration_id": str(uuid4())},
        )
        db.add(legacy)
        db.flush()
        legacy_id = legacy.id
    client = planning["validator"]
    first = client.get("/api/v1/audit-groups/?limit=1")
    assert first.status_code == 200, first.text
    assert first.json()["count"] == 5
    assert first.json()["data"][0]["record_type"] == "event"
    assert first.json()["data"][0]["current_status"] is None
    assert (
        client.get(f"/api/v1/audit-groups/event/{legacy_id}/events/").json()["count"]
        == 1
    )
    pages = [first.json()]
    for _ in range(3):
        response = client.get(pages[-1]["next"])
        assert response.status_code == 200, response.text
        pages.append(response.json())
    previous = client.get(pages[-1]["previous"]).json()
    assert previous["data"] == pages[-2]["data"]
    assert previous["count"] == 5
    selected = pages[1]["data"][0]
    assert selected["event_count"] == 4
    path = (
        f"/api/v1/audit-groups/zero_spending_declaration/"
        f"{selected['record_id']}/events/?limit=1"
    )
    pages = [client.get(path).json()]
    for _ in range(3):
        pages.append(client.get(pages[-1]["next"]).json())
    assert client.get(pages[-1]["previous"]).json()["data"] == pages[-2]["data"]
    assert len({page["data"][0]["id"] for page in pages}) == 4
    assert (
        client.get("/api/v1/audit-groups/?record_type=pta&status=approved").status_code
        == 422
    )
    assert client.get("/api/v1/audit-groups/?status=made_up").status_code == 422
    assert client.get("/api/v1/audit-groups/?cursor=invalid").status_code == 422
    # More than 10,000 unrelated events must not disable a four-event drawer.
    from sqlalchemy import insert

    with Session(planning["auth"].engine) as db, db.begin():
        db.execute(
            insert(Audit),
            [
                {
                    "action": "pta.update",
                    "actor": actor,
                    "target": request_ids[0],
                    "occurred_at": datetime(2026, 12, 1, tzinfo=UTC),
                    "outcome": "ok",
                    "request_id": str(uuid4()),
                }
                for _ in range(10_001)
            ],
        )
    assert client.get(path).json()["count"] == 4
    assert client.get("/api/v1/audit-groups/?limit=1").json()["count"] == 6
    with Session(planning["auth"].engine) as db, db.begin():
        malformed_ids = []
        for identifier in ("", "invalid"):
            row = Audit(
                action="zero_spending.submit",
                actor=actor,
                target=str(uuid4()),
                occurred_at=datetime(2026, 12, 1, tzinfo=UTC),
                outcome="ok",
                request_id=str(uuid4()),
                business={"declaration_id": identifier},
            )
            db.add(row)
            db.flush()
            malformed_ids.append(str(row.id))
    fallback = client.get("/api/v1/audit-groups/?record_type=event").json()
    assert fallback["count"] == 3
    assert set(malformed_ids) <= {row["record_id"] for row in fallback["data"]}


def test_project_filter_keeps_pta_and_pta_has_no_status(planning):
    _partner, _category, project = references(planning)
    response = planning["validator"].get(
        "/api/v1/audit-groups/", params={"project": project["id"], "record_type": "pta"}
    )
    assert response.status_code == 200, response.text
    assert response.json()["count"] == 1
    row = response.json()["data"][0]
    assert row["name"] == "PTA 2027"
    assert row["project"] == {"id": project["id"], "name": project["name"]}
    assert row["current_status"] is None
    assert row["current_status_label"] is None
    options = planning["validator"].get(
        "/api/v1/audit-groups/filter-options/?kind=status&record_type=pta"
    )
    assert options.status_code == 422, options.text
    searched = planning["validator"].get(
        "/api/v1/audit-groups/", params={"q": "PTA 2027", "record_type": "pta"}
    )
    assert [item["record_id"] for item in searched.json()["data"]] == [row["record_id"]]


def test_request_completion_stays_together_and_activity_situation_is_current(planning):
    from tests.execution.test_reversement import confirmed_virement, reversement_path
    from tests.execution.test_reversement_requests import review, submit_request
    from tests.planning.test_planning import post

    activity, _source, virement, confirmation, _ = confirmed_virement(planning)
    client = planning["validator"]
    path = f"/api/v1/audit-groups/virement_request/{virement['id']}/events/"
    events = client.get(path)
    assert events.status_code == 200, events.text
    assert {row["action"] for row in events.json()["data"]} == {
        "virement.submit",
        "virement.prevalidated",
        "virement.approved",
        "virement_confirmation.declared",
    }
    pending = client.get(
        "/api/v1/audit-groups/",
        params={"record_type": "activity"},
    )
    assert pending.status_code == 200, pending.text
    assert [row["record_id"] for row in pending.json()["data"]] == [activity["id"]]
    assert pending.json()["data"][0]["current_status_label"] == "Reversement requis"
    request_path, request = submit_request(
        planning, activity, confirmation["activity_version"]
    )
    request = review(planning, request_path, request, "supervisor", "prevalidate")
    request = review(planning, request_path, request, "validator", "approve")
    declared = post(
        planning["agent"],
        reversement_path(activity, virement),
        {
            "expected_version": request["activity_version"],
            "return_date": datetime.now(UTC).date().isoformat(),
            "note": "Retour testé",
        },
    )
    assert declared.status_code == 201, declared.text
    events = client.get(
        f"/api/v1/audit-groups/reversement_request/{request['id']}/events/"
    )
    assert events.status_code == 200, events.text
    assert {row["action"] for row in events.json()["data"]} == {
        "reversement.submit",
        "reversement.prevalidated",
        "reversement.approved",
        "reversement.declared",
    }
    ready = client.get("/api/v1/audit-groups/", params={"record_type": "activity"})
    assert ready.status_code == 200, ready.text
    assert [row["record_id"] for row in ready.json()["data"]] == [activity["id"]]
    assert ready.json()["data"][0]["current_status"] == "ready"
    assert (
        ready.json()["data"][0]["activity_context"]["approved_revision_id"]
        == activity["approved_revision_id"]
    )
