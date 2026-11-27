from AppMain.asgi import create_app


def test_partner_profile_openapi_uses_the_canonical_resource() -> None:
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]

    assert set(paths["/api/v1/partner-portal/profile/"]) == {"get"}
    assert "/api/v1/partner-portal/profile" not in paths
