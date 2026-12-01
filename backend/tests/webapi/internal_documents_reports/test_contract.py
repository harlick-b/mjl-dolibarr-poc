from AppMain.asgi import create_app


def test_internal_documents_and_reports_use_canonical_resources():
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]

    documents = "/api/v1/activities/{activity_id}/documents/"
    document = f"{documents}{{document_id}}/"
    assert {"get", "post"} <= paths[documents].keys()
    assert set(paths[document]) == {"get"}
    assert set(paths[f"{document}withdrawal/"]) == {"post"}
    assert set(paths[f"{document}download/"]) == {"get"}
    assert set(paths[f"{document}preview/"]) == {"get"}
    assert set(paths[f"{document}sharing/"]) == {"patch"}

    fiche = "/api/v1/activities/{identifier}/fiche.pdf"
    exports = "/api/v1/ptas/{identifier}/exports/"
    assert set(paths[fiche]) == {"get"}
    assert set(paths[exports]) == {"post"}

    retired = (
        "/api/v1/activities/{activity_id}/documents",
        "/api/v1/activities/{activity_id}/documents/{document_id}/withdrawal",
        "/api/v1/activities/{activity_id}/documents/{document_id}/download",
        "/api/v1/activities/{activity_id}/documents/{document_id}/preview",
        "/api/v1/activities/{activity_id}/documents/{document_id}/sharing",
        "/api/v1/ptas/{identifier}/exports",
    )
    assert all(resource not in paths for resource in retired)
