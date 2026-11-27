from uuid import uuid4

from tests.planning.test_planning import admin as admin_fixture
from tests.planning.test_planning import headers, post, references
from tests.planning.test_planning import planning as planning_fixture

admin = admin_fixture
planning = planning_fixture


def test_assigned_agent_edits_draft_with_version_and_scope_checks(planning) -> None:
    _partner, _category, project = references(planning)
    created = post(
        planning["agent"],
        f"/api/v1/projects/{project['id']}/ptas/2027/activities/",
        {"request_key": str(uuid4()), "name": "Brouillon initial"},
    ).json()
    resource = f"/api/v1/activities/{created['id']}/"
    command = {
        "expected_version": created["version"],
        "name": "Brouillon corrigé",
    }

    denied = planning["agent2"].patch(
        resource, headers=headers(planning["agent2"]), json=command
    )
    assert denied.status_code == 404, denied.text
    updated = planning["agent"].patch(
        resource, headers=headers(planning["agent"]), json=command
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["name"] == "Brouillon corrigé"
    assert updated.json()["version"] == created["version"] + 1

    stale = planning["agent"].patch(
        resource, headers=headers(planning["agent"]), json=command
    )
    assert stale.status_code == 409, stale.text
    assert stale.json()["code"] == "activity_stale"
