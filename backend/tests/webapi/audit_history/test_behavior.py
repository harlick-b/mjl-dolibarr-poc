from urllib.parse import parse_qs, urlsplit

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.models import Audit, User
from tests.auth.test_access import admin as admin_fixture
from tests.auth.test_access import headers
from tests.planning.test_planning import plan, post, references
from tests.planning.test_planning import planning as planning_fixture

planning = planning_fixture
admin = admin_fixture


def test_record_type_filter_matches_flat_history_and_export(planning):
    import csv
    from io import StringIO

    references(planning)
    client = planning["admin"]
    page = client.get("/api/v1/audit-events/?record_type=pta")
    assert page.status_code == 200, page.text
    assert page.json()["data"]
    assert all(row["action"].startswith("pta.") for row in page.json()["data"])
    exported = client.post(
        "/api/v1/reports/audit/exports/?record_type=pta",
        headers=headers(client),
        json={"format": "csv"},
    )
    assert exported.status_code == 200, exported.text
    rows = list(
        csv.reader(StringIO(exported.content.decode("utf-8-sig")), delimiter=";")
    )
    header = next(
        index
        for index, row in enumerate(rows)
        if row and row[0] == "Identifiant événement"
    )
    records = rows[header + 1 :]
    assert {int(row[0]) for row in records} == {
        row["id"] for row in page.json()["data"]
    }
    assert client.get("/api/v1/audit-events/?record_type=unknown").status_code == 422
    assert (
        client.post(
            "/api/v1/reports/audit/exports/?record_type=unknown",
            headers=headers(client),
            json={"format": "csv"},
        ).status_code
        == 422
    )


def test_global_history_is_bounded_newest_first_and_activity_aware(planning):
    _partner, operation_type, project = references(planning)
    created = post(
        planning["agent"],
        f"/api/v1/projects/{project['id']}/ptas/2027/activities/",
        {
            **plan(
                operation_type,
                name="Historique synthétique",
                description="Vérifier la projection globale.",
                planned_start="2027-01-10",
                planned_end="2027-02-10",
                allocation="1000",
                tasks=[
                    {
                        "type_id": operation_type["id"],
                        "name": "Action",
                        "allocation": "1000",
                    }
                ],
            ),
            "request_key": "97107dc0-11af-4c09-b09f-c9203ee90729",
        },
    )
    assert created.status_code == 201, created.text

    page = planning["admin"].get("/api/v1/audit-events/?limit=2")
    assert page.status_code == 200, page.text
    payload = page.json()
    assert payload["object"] == "list"
    assert payload["count"] >= 3
    assert len(payload["data"]) == 2
    assert payload["next"] and payload["previous"] is None
    assert payload["data"][0]["id"] > payload["data"][1]["id"]
    assert all(
        "details" not in row and "business" not in row for row in payload["data"]
    )
    all_rows = planning["admin"].get("/api/v1/audit-events/").json()["data"]
    assert not {"login", "otp_verify", "access_denied", "logout"} & {
        row["action"] for row in all_rows
    }
    activity = next(
        row for row in payload["data"] if row["action"] == "activity.create"
    )
    assert activity["activity"] == {
        "id": created.json()["id"],
        "reference": created.json()["reference"],
        "name": "Historique synthétique",
        "approved_revision_id": None,
    }
    assert activity["actor"]["email"] == "agent@example.test"
    assert set(activity["actor"]) == {"id", "email", "full_name"}
    assert activity["label"] == "Activité créée"
    assert {
        "field": "Nom",
        "before": None,
        "after": "Historique synthétique",
    } in activity["changes"]

    with Session(planning["auth"].engine) as db, db.begin():
        agent = db.scalar(select(User).where(User.email == "agent@example.test"))
        assert agent
        agent.role = "AGENT_VERIFICATEUR"
    unchanged = planning["admin"].get("/api/v1/audit-events/?limit=2").json()
    historical_actor = next(
        row for row in unchanged["data"] if row["action"] == "activity.create"
    )["actor"]
    assert historical_actor == {
        "id": activity["actor"]["id"],
        "email": "agent@example.test",
        "full_name": activity["actor"]["full_name"],
    }

    following = planning["admin"].get(page.json()["next"])
    assert following.status_code == 200, following.text
    assert following.json()["previous"]
    assert {row["id"] for row in following.json()["data"]}.isdisjoint(
        {row["id"] for row in payload["data"]}
    )
    back = planning["admin"].get(following.json()["previous"])
    assert back.status_code == 200, back.text
    assert [row["id"] for row in back.json()["data"]] == [
        row["id"] for row in payload["data"]
    ]


def test_global_history_allows_only_validator_and_admin(planning):
    assert planning["validator"].get("/api/v1/audit-events/").status_code == 200
    assert planning["admin"].get("/api/v1/audit-events/").status_code == 200
    assert planning["agent"].get("/api/v1/audit-events/").status_code == 403
    assert planning["supervisor"].get("/api/v1/audit-events/").status_code == 403


def test_validator_history_groups_visible_activity_without_raw_audit_payload(planning):
    _partner, operation_type, project = references(planning)
    created = post(
        planning["agent"],
        f"/api/v1/projects/{project['id']}/ptas/2027/activities/",
        {
            **plan(
                operation_type,
                name="Dossier lisible",
                description="Regrouper les événements métier.",
                planned_start="2027-03-01",
                planned_end="2027-03-02",
                allocation="1000",
                tasks=[
                    {
                        "type_id": operation_type["id"],
                        "name": "Action",
                        "allocation": "1000",
                    }
                ],
            ),
            "request_key": "a9f9a7fd-67cf-4d1d-a8a0-84b83c28d53c",
        },
    )
    assert created.status_code == 201, created.text
    hidden = planning["validator"].get("/api/v1/audit-groups/?record_type=activity")
    assert hidden.json()["count"] == 0
    submitted = post(
        planning["agent"],
        f"/api/v1/activities/{created.json()['id']}/submissions/",
        {"expected_version": created.json()["version"]},
    )
    assert submitted.status_code == 201, submitted.text
    response = planning["validator"].get(
        "/api/v1/audit-groups/", params={"record_type": "activity"}
    )
    assert response.status_code == 200, response.text
    group = next(
        row
        for row in response.json()["data"]
        if row["record_id"] == created.json()["id"]
    )
    assert group["name"] == "Dossier lisible"
    assert group["activity"]["reference"] == created.json()["reference"]
    assert group["event_count"] >= 1
    assert "business" not in group and "details" not in group
    details = planning["validator"].get(
        f"/api/v1/audit-groups/activity/{created.json()['id']}/events/"
    )
    assert details.status_code == 200, details.text
    assert all(
        "business" not in row and "details" not in row for row in details.json()["data"]
    )
    creation = next(
        row for row in details.json()["data"] if row["action"] == "activity.create"
    )
    assert any(change["after"] == "Dossier lisible" for change in creation["changes"])
    assert any(
        change["field"] == "Tâche Action · Nom" for change in creation["changes"]
    )
    assert not any(
        created.json()["tasks"][0]["id"] in change["field"]
        for change in creation["changes"]
    )

    from datetime import UTC, datetime
    from uuid import uuid4

    with Session(planning["auth"].engine) as db, db.begin():
        actor_id = db.scalar(select(User.id).where(User.email == "agent@example.test"))
        routine_actor = db.scalar(
            select(User.id).where(User.role == "AGENT_VERIFICATEUR")
        )
        for facts in ({}, {"amendment": {"id": str(uuid4())}}):
            db.add(
                Audit(
                    action="activity.replace",
                    actor=actor_id if facts else routine_actor,
                    target=created.json()["id"],
                    occurred_at=datetime(2026, 12, 2, tzinfo=UTC),
                    outcome="ok",
                    request_id=str(uuid4()),
                    business={"activity_id": created.json()["id"], **facts},
                )
            )
    for viewer in (planning["admin"], planning["validator"]):
        options = viewer.get("/api/v1/audit-events/filter-options/?kind=actor").json()
        assert routine_actor not in {row["id"] for row in options["data"]}
    path = f"/api/v1/audit-groups/activity/{created.json()['id']}/events/"
    group_events = planning["validator"].get(path).json()["data"]
    assert sum(row["action"] == "activity.replace" for row in group_events) == 1
    assert (
        sum(
            row["action"] == "activity.replace"
            for row in planning["admin"]
            .get("/api/v1/audit-events/", params={"activity": created.json()["id"]})
            .json()["data"]
        )
        == 1
    )
    timeline = planning["agent"].get(
        f"/api/v1/activities/{created.json()['id']}/history/"
    )
    assert timeline.status_code == 200, timeline.text
    assert (
        sum(row["action"] == "activity.replace" for row in timeline.json()["data"]) == 2
    )


def test_grouped_history_is_validator_only_and_rejects_unknown_group(planning):
    assert planning["admin"].get("/api/v1/audit-groups/").status_code == 403
    assert planning["agent"].get("/api/v1/audit-groups/").status_code == 403
    assert (
        planning["validator"].get("/api/v1/audit-groups/not-a-record-type/").status_code
        == 404
    )
    assert (
        planning["validator"]
        .get("/api/v1/audit-groups/activity/not-a-real-id/events/")
        .status_code
        == 404
    )


def test_global_history_rejects_invalid_pagination(planning):
    assert planning["validator"].get("/api/v1/audit-events/?limit=0").status_code == 422
    assert (
        planning["validator"].get("/api/v1/audit-events/?cursor=invalid").status_code
        == 422
    )
    first = planning["admin"].get("/api/v1/audit-events/?limit=1").json()
    token = parse_qs(urlsplit(first["next"]).query)["cursor"][0]
    tampered = ("A" if token[0] != "A" else "B") + token[1:]
    assert (
        planning["validator"]
        .get(f"/api/v1/audit-events/?limit=1&cursor={tampered}")
        .status_code
        == 422
    )
    assert (
        planning["validator"]
        .get(f"/api/v1/audit-events/?limit=2&cursor={token}")
        .status_code
        == 422
    )
    foreign = planning["validator"].get("/api/v1/assignment-agents/?limit=1").json()
    foreign_token = parse_qs(urlsplit(foreign["next"]).query)["cursor"][0]
    assert (
        planning["validator"]
        .get(f"/api/v1/audit-events/?limit=1&cursor={foreign_token}")
        .status_code
        == 422
    )
    assert (
        planning["admin"]
        .get("/api/v1/audit-events/", headers=headers(planning["admin"]))
        .status_code
        == 200
    )


def test_openapi_exposes_only_the_sanitized_history_shape(planning):
    schema = planning["validator"].get("/openapi.json").json()
    assert "/api/v1/audit-events/" in schema["paths"]
    item = schema["components"]["schemas"]["AuditOutput"]
    assert set(item["properties"]) == {
        "id",
        "occurred_at",
        "changes",
        "subject",
        "action",
        "label",
        "outcome",
        "actor",
        "activity",
        "reason",
        "facts",
        "milestone",
        "revision_id",
        "amendment_id",
    }


def test_history_filters_apply_before_pagination_and_bind_cursors(planning):
    client = planning["admin"]
    options = client.get(
        "/api/v1/audit-events/filter-options/",
        params={"kind": "action", "q": "Activité créée"},
    )
    assert options.status_code == 200, options.text
    assert options.json()["count"] == 1
    assert options.json()["data"] == [
        {"id": "activity.create", "label": "Activité créée"}
    ]
    options = client.get(
        "/api/v1/audit-events/filter-options/",
        params={"kind": "action", "q": "Activité", "limit": 1},
    )
    assert options.json()["next"]
    changed = parse_qs(urlsplit(options.json()["next"]).query)
    changed["q"] = ["Projet"]
    assert (
        client.get(
            "/api/v1/audit-events/filter-options/",
            params={key: value[0] for key, value in changed.items()},
        ).status_code
        == 422
    )
    for name in ["Recherche cible A", "Recherche cible B", "Sans rapport"]:
        assert (
            post(planning["validator"], "/api/v1/partners/", {"name": name}).status_code
            == 201
        )
    result = client.get(
        "/api/v1/audit-events/",
        params={"q": "Recherche cible", "action": "partner.create", "limit": 1},
    )
    assert result.status_code == 200, result.text
    body = result.json()
    assert body["count"] == 2
    assert len(body["data"]) == 1
    assert body["data"][0]["subject"].startswith("Recherche cible")
    following = client.get(body["next"])
    assert following.status_code == 200
    assert following.json()["data"][0]["id"] != body["data"][0]["id"]
    query = parse_qs(urlsplit(body["next"]).query)
    query["q"] = ["Sans rapport"]
    assert (
        client.get(
            "/api/v1/audit-events/",
            params={key: value[0] for key, value in query.items()},
        ).status_code
        == 422
    )
    assert (
        client.get(
            "/api/v1/audit-events/?date_from=2027-02-01&date_to=2027-01-01"
        ).status_code
        == 422
    )
    assert client.get("/api/v1/audit-events/?action=login").status_code == 422
