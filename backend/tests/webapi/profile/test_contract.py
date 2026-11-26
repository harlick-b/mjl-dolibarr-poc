from AppMain.asgi import create_app


def test_profile_openapi_uses_the_canonical_resource() -> None:
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]

    assert set(paths["/api/v1/auth/profile/"]) == {"get", "patch"}
    assert "/api/v1/auth/profile" not in paths
