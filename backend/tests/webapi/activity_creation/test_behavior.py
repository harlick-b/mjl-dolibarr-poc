from uuid import uuid4

from tests.planning.test_planning import admin as admin_fixture
from tests.planning.test_planning import plan, post, references
from tests.planning.test_planning import planning as planning_fixture

admin = admin_fixture
planning = planning_fixture


def test_full_draft_and_reviewer_brief_keep_creation_rules(planning) -> None:
    _partner, operation_type, project = references(planning)
    resource = f"/api/v1/projects/{project['id']}/ptas/2027/activities/"
    command = {**plan(operation_type), "request_key": str(uuid4())}

    created = post(planning["agent"], resource, command)
    assert created.status_code == 201, created.text
    draft = created.json()
    assert created.headers["location"] == (
        f"http://localhost/api/v1/activities/{draft['id']}/"
    )
    agent_id = planning["agent"].get("/api/v1/auth/session").json()["user"]["id"]
    assert draft["agent_ids"] == [agent_id]
    assert draft["state"] == "draft"
    assert draft["allocation"] == command["allocation"]
    replay = post(planning["agent"], resource, command)
    assert replay.status_code == 200, replay.text
    assert replay.json()["id"] == draft["id"]
    assert "location" not in replay.headers

    brief_command = {
        "request_key": str(uuid4()),
        "name": "Brief assigné",
        "description": "",
        "planned_start": "2027-02-01",
        "planned_end": None,
        "agent_ids": [agent_id],
    }
    brief = post(planning["supervisor"], resource, brief_command)
    assert brief.status_code == 201, brief.text
    assert brief.json()["agent_ids"] == [agent_id]
    assert brief.json()["allocation"] is None
    assert brief.json()["tasks"] == []
    assert planning["agent"].get(brief.headers["location"]).status_code == 200
