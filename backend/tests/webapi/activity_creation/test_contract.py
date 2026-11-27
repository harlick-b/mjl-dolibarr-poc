from AppMain.asgi import create_app


def test_activity_creation_openapi_uses_the_canonical_resource() -> None:
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]
    resource = "/api/v1/projects/{identifier}/ptas/{year}/activities/"

    assert "post" in paths[resource]
    operation = paths[resource]["post"]
    assert operation.get("security")
    assert {"200", "201", "401", "403", "404", "409", "422", "429", "503"} <= set(
        operation["responses"]
    )
    assert "post" not in paths.get(resource.removesuffix("/"), {})
