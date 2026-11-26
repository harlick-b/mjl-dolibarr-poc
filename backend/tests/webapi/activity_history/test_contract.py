from AppMain.asgi import create_app


def test_activity_history_openapi_uses_the_canonical_list_resource() -> None:
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]

    path = "/api/v1/activities/{identifier}/history/"
    assert set(paths[path]) == {"get"}
    assert path.removesuffix("/") not in paths
