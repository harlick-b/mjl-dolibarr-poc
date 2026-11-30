from AppMain.asgi import create_app


def test_activity_execution_detail_openapi_uses_the_canonical_resource() -> None:
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]
    resource = "/api/v1/activities/{identifier}/execution/"

    assert set(paths[resource]) == {"get"}
    operation = paths[resource]["get"]
    assert operation.get("security")
    assert {"401", "403", "404", "409", "422", "429", "503"} <= set(
        operation["responses"]
    )
    assert resource.removesuffix("/") not in paths
