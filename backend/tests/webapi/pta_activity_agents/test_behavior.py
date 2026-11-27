from uuid import uuid4

from tests.auth.test_access import headers
from tests.planning.test_planning import (
    admin as admin_fixture,
)
from tests.planning.test_planning import (
    planning as planning_fixture,
)
from tests.planning.test_planning import post, references

admin = admin_fixture
planning = planning_fixture


def test_pta_activity_agents_preserve_visible_assignments_search_and_selection(
    planning,
) -> None:
    _partner, _task_category, project = references(planning)
    agent_id = planning["agent"].get("/api/v1/auth/session").json()["user"]["id"]
    agent2_id = planning["agent2"].get("/api/v1/auth/session").json()["user"]["id"]
    private = post(
        planning["agent"],
        f"/api/v1/projects/{project['id']}/ptas/2027/activities/",
        {
            "request_key": str(uuid4()),
            "name": "Brouillon privé",
            "tasks": [],
        },
    )
    assert private.status_code == 201, private.text
    path = f"/api/v1/ptas/{private.json()['pta_id']}/activity-agents/"
    concealed = planning["agent2"].get(path)
    assert concealed.status_code == 200, concealed.text
    assert concealed.json()["count"] == 0
    assert concealed.json()["data"] == []

    created = post(
        planning["supervisor"],
        f"/api/v1/projects/{project['id']}/ptas/2027/activities/",
        {
            "request_key": str(uuid4()),
            "name": "Activité partagée",
            "agent_ids": [agent_id, agent2_id],
        },
    )
    assert created.status_code == 201, created.text

    first = planning["agent"].get(path, params={"limit": 1})
    assert first.status_code == 200, first.text
    assert first.json()["count"] == 2
    assert len(first.json()["data"]) == 1
    assert first.json()["next"]
    second = planning["agent"].get(first.json()["next"])
    assert second.status_code == 200, second.text
    assert {first.json()["data"][0]["id"], second.json()["data"][0]["id"]} == {
        agent_id,
        agent2_id,
    }
    assert (
        planning["agent"].get(second.json()["previous"]).json()["data"]
        == (first.json()["data"])
    )

    selected = planning["agent"].get(path, params={"selected": agent2_id})
    assert [row["id"] for row in selected.json()["data"]] == [agent2_id]
    searched = planning["agent"].get(path, params={"q": "agent2"})
    assert [row["id"] for row in searched.json()["data"]] == [agent2_id]
    assert planning["agent"].get(path, params={"q": "missing"}).json()["count"] == 0

    tampered = first.json()["next"].replace("limit=1", "limit=2")
    assert planning["agent"].get(tampered).status_code == 422
    assert (
        planning["admin"].get(path, headers=headers(planning["admin"])).status_code
        == 403
    )
    assert (
        planning["agent"].get("/api/v1/ptas/missing/activity-agents/").status_code
        == 404
    )
