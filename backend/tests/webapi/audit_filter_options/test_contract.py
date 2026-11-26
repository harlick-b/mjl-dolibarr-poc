from AppMain.asgi import create_app


def test_audit_filter_options_openapi_uses_the_canonical_list_resource() -> None:
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]

    assert set(paths["/api/v1/audit-events/filter-options/"]) == {"get"}
    assert "/api/v1/audit-events/filter-options" not in paths
