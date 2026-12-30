from tests.auth.test_access import admin as admin


def test_disabled_portal_rejects_internal_accounts(admin):
    response = admin.get("/api/v1/partner-portal/ptas/fixture/activities/")
    assert response.status_code == 403
