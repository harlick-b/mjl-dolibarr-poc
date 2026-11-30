# ruff: noqa: F401, F811
from tests.execution.test_execution import approved_execution_activity
from tests.planning.test_planning import admin, planning


def test_activity_execution_detail_preserves_scoped_read_behavior(planning) -> None:
    activity = approved_execution_activity(planning)
    resource = f"/api/v1/activities/{activity['id']}/execution/"

    assigned = planning["agent"].get(resource)

    assert assigned.status_code == 200, assigned.text
    body = assigned.json()
    assert body["id"] == activity["id"]
    assert body["approved_revision_id"] == activity["approved_revision_id"]
    assert body["tasks"][0]["id"] == activity["tasks"][0]["id"]

    reviewer = planning["supervisor"].get(resource)

    assert reviewer.status_code == 200, reviewer.text
    assert reviewer.json()["tasks"][0]["allowed_actions"] == []
    assert reviewer.json()["mutation_unavailable_reason"] == "reviewer_read_only"

    assert planning["admin"].get(resource).status_code == 403
    missing = planning["agent"].get(
        "/api/v1/activities/00000000-0000-4000-8000-000000000000/execution/"
    )
    assert missing.status_code == 404
