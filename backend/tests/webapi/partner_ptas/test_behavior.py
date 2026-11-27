from contextlib import ExitStack
from uuid import uuid4

from tests.partner_portal.test_partner_portal import (
    approve_in_project,
    invite_partner,
)
from tests.planning.test_planning import admin as admin_fixture
from tests.planning.test_planning import plan, post, references
from tests.planning.test_planning import planning as planning_fixture

admin = admin_fixture
planning = planning_fixture


def test_partner_ptas_expose_only_visible_years_for_the_bound_project(
    planning, auth_env
):
    partner_row, operation_type, project = references(planning)
    approved = approve_in_project(planning, project, operation_type)
    draft_pta = post(
        planning["validator"],
        f"/api/v1/projects/{project['id']}/ptas/",
        {"year": 2029, "name": "PTA privée"},
    )
    assert draft_pta.status_code == 201, draft_pta.text
    draft = post(
        planning["agent"],
        f"/api/v1/projects/{project['id']}/ptas/2029/activities/",
        {
            **plan(
                operation_type,
                name="Brouillon privé",
                planned_start="2029-01-10",
                planned_end="2029-02-10",
            ),
            "request_key": str(uuid4()),
        },
    )
    assert draft.status_code == 201, draft.text
    _other_partner, _other_type, other_project = references(planning)

    with ExitStack() as stack:
        partner, _identity, _invitation = invite_partner(
            planning,
            auth_env,
            stack,
            partner_row["id"],
            "pta-resource-partner@example.test",
        )
        response = partner.get(f"/api/v1/partner-portal/projects/{project['id']}/ptas/")

        assert response.status_code == 200, response.text
        assert response.json()["count"] == 1
        assert [row["year"] for row in response.json()["data"]] == [2027]
        row = response.json()["data"][0]
        assert row["id"] == approved["pta_id"]
        assert row["metrics"]["pta_id"] == approved["pta_id"]
        assert row["metrics"]["physical"] == {
            "closed_activities": 0,
            "approved_activities": 1,
        }
        assert row["metrics"]["financial"]["approved_allocation"] == "300000"
        assert (
            partner.get(
                f"/api/v1/partner-portal/projects/{other_project['id']}/ptas/"
            ).status_code
            == 404
        )
        assert (
            planning["agent"]
            .get(f"/api/v1/partner-portal/projects/{project['id']}/ptas/")
            .status_code
            == 403
        )
        assert (
            partner.get(
                f"/api/v1/partner-portal/projects/{project['id']}/ptas/?limit=101"
            ).status_code
            == 422
        )
        assert (
            partner.get(
                f"/api/v1/partner-portal/projects/{project['id']}/ptas/?cursor=invalid"
            ).status_code
            == 422
        )
