from AppMain.asgi import create_app


def test_partner_pta_export_openapi_uses_the_canonical_resource() -> None:
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]
    resource = "/api/v1/partner-portal/ptas/{pta_id}/exports/"

    assert set(paths[resource]) == {"post"}
    assert resource.removesuffix("/") not in paths
    operation = paths[resource]["post"]
    assert "text/csv" in operation["responses"]["200"]["content"]
    assert {item["name"] for item in operation["parameters"]} >= {
        "Origin",
        "X-CSRF-Token",
    }
