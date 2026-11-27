from contextlib import ExitStack

from tests.partner_portal.test_partner_portal import (
    approve_in_project,
    invite_partner,
)
from tests.planning.test_planning import admin as admin_fixture
from tests.planning.test_planning import planning as planning_fixture
from tests.planning.test_planning import references

admin = admin_fixture
planning = planning_fixture


def test_partner_activity_detail_uses_approved_content_and_partner_scope(
    planning, auth_env
):
    partner_row, operation_type, project = references(planning)
    activity = approve_in_project(
        planning, project, operation_type, name="Activité publique"
    )
    _other_partner, other_type, other_project = references(planning)
    foreign = approve_in_project(planning, other_project, other_type)

    with ExitStack() as stack:
        partner, _identity, _invitation = invite_partner(
            planning,
            auth_env,
            stack,
            partner_row["id"],
            "activity-detail-partner@example.test",
        )
        resource = f"/api/v1/partner-portal/activities/{activity['id']}/"
        response = partner.get(resource)

        assert response.status_code == 200, response.text
        body = response.json()
        assert {
            key: body[key]
            for key in (
                "id",
                "reference",
                "name",
                "description",
                "planned_start",
                "planned_end",
                "allocation",
                "state",
                "approved_revision",
                "context",
                "progress",
                "finance",
            )
        } == {
            "id": activity["id"],
            "reference": activity["reference"],
            "name": "Activité publique",
            "description": "Planification complète de test",
            "planned_start": "2027-11-30",
            "planned_end": "2028-02-29",
            "allocation": "300000",
            "state": "approved",
            "approved_revision": 1,
            "context": {
                "partner": partner_row["name"],
                "project_reference": project["reference"],
                "project": project["name"],
                "year": 2027,
            },
            "progress": "0.00",
            "finance": None,
        }
        assert body["tasks"]
        assert body["decisions"][0]["kind"] == "initial"
        assert (
            partner.get(
                f"/api/v1/partner-portal/activities/{foreign['id']}/"
            ).status_code
            == 404
        )
        assert planning["agent"].get(resource).status_code == 403
