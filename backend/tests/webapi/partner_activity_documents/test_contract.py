from AppMain.asgi import create_app


def test_partner_activity_documents_openapi_uses_the_canonical_resources() -> None:
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]
    collection = "/api/v1/partner-portal/activities/{activity_id}/documents/"
    item = "/api/v1/partner-portal/activities/{activity_id}/documents/{document_id}"

    assert set(paths[collection]) == {"get"}
    assert collection.removesuffix("/") not in paths
    assert set(paths[f"{item}/preview/"]) == {"get"}
    assert set(paths[f"{item}/download/"]) == {"get"}
    assert f"{item}/preview" not in paths
    assert f"{item}/download" not in paths
    assert (
        "application/json"
        not in paths[f"{item}/preview/"]["get"]["responses"]["200"]["content"]
    )
    assert (
        "application/json"
        not in paths[f"{item}/download/"]["get"]["responses"]["200"]["content"]
    )
