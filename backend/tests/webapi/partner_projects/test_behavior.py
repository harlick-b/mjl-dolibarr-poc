from contextlib import ExitStack

from tests.partner_portal.test_partner_portal import invite_partner
from tests.planning.test_planning import admin as admin_fixture
from tests.planning.test_planning import planning as planning_fixture
from tests.planning.test_planning import post, put, references

admin = admin_fixture
planning = planning_fixture


def test_partner_projects_are_scoped_to_the_bound_partner(planning, auth_env):
    partner_row, _operation_type, project = references(planning)
    _other_partner, _other_type, other_project = references(planning)
    closed = put(
        planning["validator"],
        f"/api/v1/projects/{project['id']}/",
        {"action": "close", "expected_version": project["version"]},
    )
    assert closed.status_code == 200, closed.text
    current = post(
        planning["validator"],
        "/api/v1/projects/",
        {"partner_id": partner_row["id"], "name": "Projet actuel"},
    )
    assert current.status_code == 201, current.text
    current = current.json()

    with ExitStack() as stack:
        partner, _identity, _invitation = invite_partner(
            planning,
            auth_env,
            stack,
            partner_row["id"],
            "projects-partner@example.test",
        )
        response = partner.get("/api/v1/partner-portal/projects/")

        assert response.status_code == 200, response.text
        assert response.json() == {
            "object": "list",
            "count": 2,
            "data": [
                {
                    "id": current["id"],
                    "reference": current["reference"],
                    "name": current["name"],
                    "state": "active",
                },
                {
                    "id": project["id"],
                    "reference": project["reference"],
                    "name": project["name"],
                    "state": "closed",
                },
            ],
            "next": None,
            "previous": None,
        }
        assert other_project["id"] not in response.text
        first_page = partner.get("/api/v1/partner-portal/projects/?limit=1").json()
        assert first_page["count"] == 2
        assert [row["id"] for row in first_page["data"]] == [current["id"]]
        assert "/api/v1/partner-portal/projects/?" in first_page["next"]
        second_page = partner.get(first_page["next"]).json()
        assert [row["id"] for row in second_page["data"]] == [project["id"]]
        assert partner.get(second_page["previous"]).json()["data"] == first_page["data"]
        assert (
            planning["agent"].get("/api/v1/partner-portal/projects/").status_code == 403
        )
        assert (
            planning["admin"].get("/api/v1/partner-portal/projects/").status_code == 403
        )
        assert (
            partner.get("/api/v1/partner-portal/projects/?limit=101").status_code == 422
        )
        assert (
            partner.get("/api/v1/partner-portal/projects/?cursor=invalid").status_code
            == 422
        )
