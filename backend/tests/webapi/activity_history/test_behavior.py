from uuid import uuid4

from tests.auth.test_access import admin as admin_fixture
from tests.planning.test_planning import patch, plan, post, references, replace_body
from tests.planning.test_planning import planning as planning_fixture

planning = planning_fixture
admin = admin_fixture


def test_activity_business_history_uses_global_events_and_resource_guards(planning):
    _, category, project = references(planning)
    created = post(
        planning["agent"],
        f"/api/v1/projects/{project['id']}/ptas/2027/activities/",
        {**plan(category), "request_key": str(uuid4())},
    )
    assert created.status_code == 201
    identifier = created.json()["id"]
    path = f"/api/v1/activities/{identifier}/history/"
    history = planning["agent"].get(path)
    assert history.status_code == 200, history.text
    global_rows = (
        planning["admin"]
        .get("/api/v1/audit-events/", params={"activity": identifier})
        .json()["data"]
    )
    assert [row["action"] for row in history.json()["data"]] == [
        row["action"] for row in global_rows
    ]
    assert history.json()["count"] == 1
    actor = history.json()["data"][0]["actor"]
    assert actor == {
        "full_name": planning["agent"]
        .get("/api/v1/auth/session")
        .json()["user"]["full_name"],
        "role": None,
    }
    assert "email" not in str(history.json()["data"])
    updated = patch(
        planning["agent"],
        f"/api/v1/activities/{identifier}",
        replace_body(
            created.json(),
            description="Description corrigée pour la pagination.",
        ),
    )
    assert updated.status_code == 200, updated.text
    first = planning["agent"].get(path + "?limit=1").json()
    assert first["next"].startswith(f"{planning['auth'].policy.origin}{path}")
    second = planning["agent"].get(first["next"]).json()
    assert first["data"][0]["id"] != second["data"][0]["id"]
    assert planning["agent"].get(second["previous"]).json()["data"] == first["data"]
    for role in ("agent2", "supervisor", "validator"):
        assert planning[role].get(path).status_code == 404
    assert planning["admin"].get(path).status_code == 403
    assert (
        planning["agent"].get(f"/api/v1/activities/{uuid4()}/history/").status_code
        == 404
    )
    assert planning["agent"].get(path + "?limit=101").status_code == 422


def test_activity_history_omits_submission_and_creation_snapshot_noise(planning):
    _partner, category, project = references(planning)
    created = post(
        planning["agent"],
        f"/api/v1/projects/{project['id']}/ptas/2027/activities/",
        {**plan(category), "request_key": str(uuid4())},
    ).json()
    submitted = post(
        planning["agent"],
        f"/api/v1/activities/{created['id']}/submissions/",
        {"expected_version": created["version"]},
    )
    assert submitted.status_code == 201, submitted.text
    prevalidated = post(
        planning["supervisor"],
        f"/api/v1/activities/{created['id']}/revisions/{submitted.json()['id']}/decisions/",
        {
            "expected_version": submitted.json()["activity_version"],
            "decision": "prevalidate",
            "reason": "Informations vérifiées.",
        },
    )
    assert prevalidated.status_code == 201, prevalidated.text
    returned = post(
        planning["validator"],
        f"/api/v1/activities/{created['id']}/revisions/{submitted.json()['id']}/decisions/",
        {
            "expected_version": prevalidated.json()["activity_version"],
            "decision": "return",
            "reason": "Préciser la description.",
        },
    )
    assert returned.status_code == 201, returned.text
    current = planning["agent"].get(f"/api/v1/activities/{created['id']}/").json()
    corrected = patch(
        planning["agent"],
        f"/api/v1/activities/{created['id']}",
        replace_body(
            current,
            description="Description corrigée.",
            expected_version=returned.json()["activity_version"],
        ),
    )
    assert corrected.status_code == 200, corrected.text
    resubmitted = post(
        planning["agent"],
        f"/api/v1/activities/{created['id']}/submissions/",
        {"expected_version": corrected.json()["version"]},
    )
    assert resubmitted.status_code == 201, resubmitted.text
    history = planning["agent"].get(f"/api/v1/activities/{created['id']}/history/")
    assert history.status_code == 200, history.text
    data = history.json()["data"]
    submission_events = [row for row in data if row["action"] == "activity.submit"]
    assert len(submission_events) == 1
    assert next(
        change
        for change in submission_events[0]["changes"]
        if change["field"] == "État"
    ) == {
        "field": "État",
        "before": "Retourné par le validateur",
        "after": "Soumis",
    }
    created_event = next(row for row in data if row["action"] == "activity.create")
    assert created_event["changes"] == []
    decision = next(row for row in data if row["action"] == "activity.prevalidate")
    assert decision["actor"]["role"] == "Superviseur"
    assert decision["reason"] == "Informations vérifiées."
