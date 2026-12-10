from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy.orm import Session

from app.auth.models import Audit
from tests.auth.test_access import admin as admin_fixture
from tests.auth.test_access import headers
from tests.execution.test_weighted_tasks import _editable_task
from tests.planning.test_amendments import open_amendment
from tests.planning.test_planning import patch, plan, post, references, replace_body
from tests.planning.test_planning import planning as planning_fixture

admin = admin_fixture
planning = planning_fixture


def test_execution_history_keeps_recorded_subtask_names_after_rename(planning):
    _, category, project = references(planning)
    today = datetime.now(UTC).date()
    if today.year != 2027:
        response = post(
            planning["supervisor"],
            f"/api/v1/projects/{project['id']}/ptas/",
            {"year": today.year, "name": f"PTA {today.year}"},
        )
        assert response.status_code == 201, response.text
    dates = {"planned_start": today.isoformat(), "planned_end": today.isoformat()}
    body = plan(
        category,
        **dates,
        allocation="100",
        tasks=[
            {
                "name": "Organisation",
                "type_id": category["id"],
                "allocation": "100",
                "weight": "100",
                **dates,
                "subtasks": [
                    {"name": name, "allocation": "50", "weight": "50", **dates}
                    for name in ("Salle", "Repas")
                ],
            }
        ],
    )
    created = post(
        planning["agent"],
        f"/api/v1/projects/{project['id']}/ptas/{today.year}/activities/",
        {**body, "request_key": str(uuid4())},
    )
    assert created.status_code == 201, created.text
    activity = created.json()
    path = f"/api/v1/activities/{activity['id']}/"
    submitted = post(
        planning["agent"],
        path + "submissions/",
        {"expected_version": activity["version"]},
    )
    assert submitted.status_code == 201, submitted.text
    revision = submitted.json()
    version = revision["activity_version"]
    for role, decision in (("supervisor", "prevalidate"), ("validator", "approve")):
        reviewed = post(
            planning[role],
            path + f"revisions/{revision['id']}/decisions/",
            {"expected_version": version, "decision": decision},
        )
        assert reviewed.status_code == 201, reviewed.text
        version = reviewed.json()["activity_version"]
    task = activity["tasks"][0]
    for child in task["subtasks"]:
        recorded = patch(
            planning["agent"],
            path + f"tasks/{task['id']}/subtasks/{child['id']}/execution/",
            {
                "action": "record",
                "expected_version": version,
                "expected_approved_revision_id": revision["id"],
                "actual_spent": None,
                "progress": "25",
                "execution_completed": False,
                "execution_observation": "",
            },
        )
        assert recorded.status_code == 200, recorded.text
        version = recorded.json()["version"]
    current = planning["agent"].get(path).json()
    draft = open_amendment(planning, current)
    renamed = replace_body(draft)
    renamed["tasks"] = [_editable_task(row) for row in draft["tasks"]]
    renamed["tasks"][0]["name"] = "Organisation nouvelle"
    renamed["tasks"][0]["subtasks"][0]["name"] = "Salle nouvelle"
    edited = patch(planning["agent"], path, renamed)
    assert edited.status_code == 200, edited.text
    group_path = f"/api/v1/audit-groups/activity/{activity['id']}/events/"
    for viewer, url in (("validator", group_path), ("admin", "/api/v1/audit-events/")):
        response = planning[viewer].get(url)
        assert response.status_code == 200, response.text
        events = [
            row
            for row in response.json()["data"]
            if row["action"] == "subtask.execution_recorded"
        ]
        assert {row["subject"] for row in events} == {
            "Tâche Organisation · Sous-tâche Salle",
            "Tâche Organisation · Sous-tâche Repas",
        }
        assert {row["revision_id"] for row in events} == {revision["id"]}
    exported = planning["admin"].post(
        "/api/v1/reports/audit/exports/",
        headers=headers(planning["admin"]),
        json={"format": "csv"},
    )
    assert exported.status_code == 200, exported.text
    assert "Tâche Organisation · Sous-tâche Salle" in exported.text
    # A legacy event without a recorded revision must not borrow current names.
    with Session(planning["auth"].engine) as db, db.begin():
        db.add(
            Audit(
                action="subtask.execution_recorded",
                actor="legacy",
                target=task["subtasks"][0]["id"],
                request_id=str(uuid4()),
                occurred_at=datetime.now(UTC),
                outcome="ok",
                business={
                    "activity_id": activity["id"],
                    "task_id": task["id"],
                    "subtask_id": task["subtasks"][0]["id"],
                },
            )
        )
    legacy = planning["validator"].get(group_path).json()["data"][0]
    assert legacy["subject"] == "Tâche indisponible · Sous-tâche indisponible"
