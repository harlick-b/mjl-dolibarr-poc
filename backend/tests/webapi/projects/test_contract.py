from AppMain.asgi import create_app


def test_project_openapi_uses_standard_collection_and_item_contracts() -> None:
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]

    assert set(paths["/api/v1/projects/"]) == {"get", "post"}
    assert set(paths["/api/v1/projects/{identifier}/"]) == {"get", "put"}
    assert "/api/v1/projects" not in paths
    assert "/api/v1/projects/{identifier}" not in paths
    assert "/api/v1/projects/{identifier}/ptas/" in paths
