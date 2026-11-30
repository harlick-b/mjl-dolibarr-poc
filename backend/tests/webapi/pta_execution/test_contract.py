from AppMain.asgi import create_app


def test_pta_execution_openapi_uses_the_canonical_resources() -> None:
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]
    collection = "/api/v1/ptas/{identifier}/execution/"
    agents = "/api/v1/ptas/{identifier}/execution/agents/"

    assert set(paths[collection]) == {"get"}
    assert set(paths[agents]) == {"get"}
    assert collection.removesuffix("/") not in paths
    assert agents.removesuffix("/") not in paths
    assert {item["name"] for item in paths[collection]["get"]["parameters"]} >= {
        "agent",
        "cursor",
        "from",
        "limit",
        "q",
        "state",
        "to",
    }
    assert {item["name"] for item in paths[agents]["get"]["parameters"]} >= {
        "cursor",
        "limit",
        "q",
        "selected",
    }
    for resource in (collection, agents):
        operation = paths[resource]["get"]
        assert operation.get("security")
        assert {"401", "403", "404", "409", "422", "429", "503"} <= set(
            operation["responses"]
        )
