from AppMain.asgi import create_app


def test_activity_disbursement_openapi_uses_canonical_resources() -> None:
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]
    base = "/api/v1/activities/{identifier}/disbursement-requests/"
    resources = {
        base: {"get", "post"},
        base + "with-attachment/": {"post"},
        base + "{request_id}/": {"get"},
        base + "{request_id}/attachment/": {"get"},
        base + "{request_id}/decisions/": {"post"},
        base + "{request_id}/cancellation/": {"post"},
    }

    for resource, methods in resources.items():
        assert set(paths[resource]) == methods
        assert resource.removesuffix("/") not in paths
        for method in methods:
            operation = paths[resource][method]
            assert operation.get("security")
            assert {"401", "403", "404", "409", "422", "429", "503"} <= set(
                operation["responses"]
            )

    for resource in (
        base,
        base + "with-attachment/",
        base + "{request_id}/decisions/",
        base + "{request_id}/cancellation/",
    ):
        assert {
            parameter["name"]
            for parameter in paths[resource]["post"]["parameters"]
            if parameter["in"] == "header"
        } >= {"Origin", "X-CSRF-Token"}
