from AppMain.asgi import create_app


def test_partner_ptas_openapi_uses_the_canonical_collection() -> None:
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]

    assert set(paths["/api/v1/partner-portal/projects/{project_id}/ptas/"]) == {"get"}
    assert "/api/v1/partner-portal/projects/{project_id}/ptas" not in paths
