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


def test_partner_activities_use_approved_snapshots_and_partner_scope(
    planning, auth_env
):
    partner_row, operation_type, project = references(planning)
    first = approve_in_project(
        planning, project, operation_type, name="Première activité"
    )
    second = approve_in_project(
        planning, project, operation_type, name="Deuxième activité"
    )
    draft = post(
        planning["agent"],
        f"/api/v1/projects/{project['id']}/ptas/2027/activities/",
        {
            **plan(operation_type, name="Brouillon privé"),
            "request_key": str(uuid4()),
        },
    )
    assert draft.status_code == 201, draft.text
    _other_partner, other_type, other_project = references(planning)
    foreign = approve_in_project(planning, other_project, other_type)

    with ExitStack() as stack:
        partner, _identity, _invitation = invite_partner(
            planning,
            auth_env,
            stack,
            partner_row["id"],
            "activity-resource-partner@example.test",
        )
        collection = f"/api/v1/partner-portal/ptas/{first['pta_id']}/activities/"
        first_page = partner.get(f"{collection}?limit=1")

        assert first_page.status_code == 200, first_page.text
        assert first_page.json()["count"] == 2
        assert first_page.json()["next"]
        assert "/activities/?" in first_page.json()["next"]
        second_page = partner.get(first_page.json()["next"])
        assert second_page.status_code == 200, second_page.text
        assert second_page.json()["previous"]
        assert {
            first_page.json()["data"][0]["id"],
            second_page.json()["data"][0]["id"],
        } == {first["id"], second["id"]}
        assert (
            partner.get(second_page.json()["previous"]).json()["data"]
            == (first_page.json()["data"])
        )
        row = next(
            item
            for item in (first_page.json()["data"] + second_page.json()["data"])
            if item["id"] == first["id"]
        )
        assert row == {
            "id": first["id"],
            "reference": first["reference"],
            "name": "Première activité",
            "planned_start": "2027-11-30",
            "planned_end": "2028-02-29",
            "allocation": "300000",
            "state": "approved",
            "approved_revision": 1,
        }
        assert (
            partner.get(
                f"/api/v1/partner-portal/ptas/{foreign['pta_id']}/activities/"
            ).status_code
            == 404
        )
        assert planning["agent"].get(collection).status_code == 403
        assert partner.get(f"{collection}?limit=101").status_code == 422
        assert partner.get(f"{collection}?cursor=invalid").status_code == 422
