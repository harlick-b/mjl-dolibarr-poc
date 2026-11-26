from AppMain.asgi import create_app


def test_partner_openapi_uses_resource_slashes_and_put_updates() -> None:
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]

    assert set(paths["/api/v1/partners/"]) == {"get", "post"}
    assert set(paths["/api/v1/partners/{identifier}/"]) == {"put"}
    assert "/api/v1/partners" not in paths
    assert "/api/v1/partners/{identifier}" not in paths
