from AppMain.asgi import create_app


def test_partner_activity_detail_openapi_uses_the_canonical_resource() -> None:
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]

    assert set(paths["/api/v1/partner-portal/activities/{activity_id}/"]) == {"get"}
    assert "/api/v1/partner-portal/activities/{activity_id}" not in paths
