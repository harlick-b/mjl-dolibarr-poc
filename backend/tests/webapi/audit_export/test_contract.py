from AppMain.asgi import create_app


def test_audit_export_openapi_uses_the_canonical_resource() -> None:
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]

    assert set(paths["/api/v1/reports/audit/exports/"]) == {"post"}
    assert "/api/v1/reports/audit/exports" not in paths
