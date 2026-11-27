from AppMain.asgi import create_app


def test_pta_dashboard_openapi_uses_the_canonical_resource() -> None:
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]
    resource = "/api/v1/ptas/{identifier}/dashboard/"

    assert set(paths[resource]) == {"get"}
    assert resource.removesuffix("/") not in paths
