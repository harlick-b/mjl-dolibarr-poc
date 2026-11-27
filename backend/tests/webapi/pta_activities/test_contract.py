from AppMain.asgi import create_app


def test_pta_activities_openapi_uses_the_canonical_resource() -> None:
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]
    resource = "/api/v1/ptas/{identifier}/activities/"

    assert set(paths[resource]) == {"get"}
    assert resource.removesuffix("/") not in paths
    operation = paths[resource]["get"]
    assert {item["name"] for item in operation["parameters"]} >= {
        "agent",
        "cursor",
        "from",
        "limit",
        "q",
        "review",
        "state",
        "to",
    }
    assert operation.get("security")
    assert {"401", "403", "404", "409", "422", "429", "503"} <= set(
        operation["responses"]
    )
