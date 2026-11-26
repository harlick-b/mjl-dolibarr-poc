from AppMain.asgi import create_app


def test_pta_openapi_uses_nested_collection_context_and_put_update_contracts() -> None:
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]

    assert set(paths["/api/v1/ptas/"]) == {"get"}
    assert set(paths["/api/v1/ptas/{identifier}/"]) == {"put"}
    assert set(paths["/api/v1/projects/{identifier}/ptas/"]) == {"get", "post"}
    assert set(paths["/api/v1/projects/{identifier}/ptas/{year}/"]) == {"get"}
    assert "/api/v1/ptas" not in paths
    assert "/api/v1/ptas/{identifier}" not in paths
    assert "/api/v1/projects/{identifier}/ptas" not in paths
    assert "/api/v1/projects/{identifier}/ptas/{year}" not in paths
