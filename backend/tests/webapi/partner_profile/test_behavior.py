from contextlib import ExitStack

from tests.partner_portal.test_partner_portal import invite_partner
from tests.planning.test_planning import admin as admin_fixture
from tests.planning.test_planning import planning as planning_fixture
from tests.planning.test_planning import references

admin = admin_fixture
planning = planning_fixture


def test_partner_profile_is_bound_to_the_verified_partner(planning, auth_env):
    partner_row, _operation_type, _project = references(planning)

    with ExitStack() as stack:
        partner, _identity, _invitation = invite_partner(
            planning,
            auth_env,
            stack,
            partner_row["id"],
            "profile-partner@example.test",
        )
        response = partner.get("/api/v1/partner-portal/profile/")

        assert response.status_code == 200, response.text
        assert response.json() == {
            "id": partner_row["id"],
            "name": partner_row["name"],
        }
        assert (
            planning["agent"].get("/api/v1/partner-portal/profile/").status_code == 403
        )
        assert (
            planning["admin"].get("/api/v1/partner-portal/profile/").status_code == 403
        )
