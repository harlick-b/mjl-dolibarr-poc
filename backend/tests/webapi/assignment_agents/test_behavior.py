from tests.planning.test_planning import admin as admin_fixture
from tests.planning.test_planning import planning as planning_fixture

admin = admin_fixture
planning = planning_fixture


def test_assignment_agents_preserve_search_cursor_scope_and_roles(planning) -> None:
    path = "/api/v1/assignment-agents/"
    first = planning["supervisor"].get(path + "?limit=1&q=agent").json()
    assert first["count"] == 2 and len(first["data"]) == 1 and first["next"]
    second = planning["supervisor"].get(first["next"]).json()
    assert second["count"] == 2 and second["data"][0]["id"] != first["data"][0]["id"]
    assert (
        planning["supervisor"].get(second["previous"]).json()["data"] == first["data"]
    )
    assert (
        planning["supervisor"]
        .get(first["next"].replace("q=agent", "q=unknown"))
        .status_code
        == 422
    )
    assert planning["supervisor"].get(path + "?q=agent2").json()["count"] == 1
    assert planning["agent"].get(path).status_code == 403
    assert planning["admin"].get(path).status_code == 403
    assert planning["validator"].get(path).status_code == 200
