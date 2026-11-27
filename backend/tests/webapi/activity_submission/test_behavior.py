from uuid import uuid4

from tests.planning.test_planning import admin as admin_fixture
from tests.planning.test_planning import (
    headers,
    plan,
    post,
    references,
)
from tests.planning.test_planning import (
    planning as planning_fixture,
)

admin = admin_fixture
planning = planning_fixture


def test_assigned_agent_submits_an_immutable_revision(planning) -> None:
    _partner, task_category, project = references(planning)
    created = post(
        planning["agent"],
        f"/api/v1/projects/{project['id']}/ptas/2027/activities/",
        {**plan(task_category), "request_key": str(uuid4())},
    ).json()
    collection = f"/api/v1/activities/{created['id']}/submissions/"
    command = {"expected_version": created["version"]}

    denied = planning["agent2"].post(
        collection, headers=headers(planning["agent2"]), json=command
    )
    assert denied.status_code == 404, denied.text

    submitted = planning["agent"].post(
        collection, headers=headers(planning["agent"]), json=command
    )
    assert submitted.status_code == 201, submitted.text
    revision = submitted.json()
    assert revision["revision_number"] == 1
    assert revision["snapshot"]["submitter"]["email"] == "agent@example.test"
    assert revision["activity_version"] == created["version"] + 1
