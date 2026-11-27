from uuid import uuid4

from tests.planning.test_planning import admin as admin_fixture
from tests.planning.test_planning import plan, post, references
from tests.planning.test_planning import planning as planning_fixture

admin = admin_fixture
planning = planning_fixture


def test_activity_detail_preserves_projection_visibility_and_review_actions(
    planning,
) -> None:
    _partner, operation_type, project = references(planning)
    creation = post(
        planning["agent"],
        f"/api/v1/projects/{project['id']}/ptas/2027/activities/",
        {**plan(operation_type), "request_key": str(uuid4())},
    )
    assert creation.status_code == 201, creation.text
    created = creation.json()
    resource = f"/api/v1/activities/{created['id']}/"
    assert creation.headers["location"] == f"http://localhost{resource}"

    response = planning["agent"].get(creation.headers["location"])
    assert response.status_code == 200, response.text
    detail = response.json()
    assert {
        key: detail[key]
        for key in (
            "id",
            "pta_id",
            "project_id",
            "reference",
            "name",
            "description",
            "planned_start",
            "planned_end",
            "allocation",
            "state",
            "version",
            "tasks",
            "agent_ids",
            "allowed_actions",
        )
    } == {
        key: created[key]
        for key in (
            "id",
            "pta_id",
            "project_id",
            "reference",
            "name",
            "description",
            "planned_start",
            "planned_end",
            "allocation",
            "state",
            "version",
            "tasks",
            "agent_ids",
            "allowed_actions",
        )
    }
    assert detail["creator"]["id"] == detail["agent_ids"][0]
    assert [agent["id"] for agent in detail["agents"]] == detail["agent_ids"]
    assert detail["project_name"]
    assert detail["partner_name"]
    assert detail["pta_name"]
    assert planning["agent2"].get(resource).status_code == 404

    submitted = post(
        planning["agent"],
        f"/api/v1/activities/{created['id']}/submissions/",
        {"expected_version": created["version"]},
    )
    assert submitted.status_code == 201, submitted.text
    review = planning["supervisor"].get(resource)
    assert review.status_code == 200, review.text
    assert review.json()["allowed_actions"] == [
        "read",
        "assign_agents",
        "prevalidate",
        "return",
    ]
