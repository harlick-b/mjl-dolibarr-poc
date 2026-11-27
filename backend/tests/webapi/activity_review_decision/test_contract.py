from AppMain.asgi import create_app


def test_activity_review_decision_openapi_uses_the_canonical_collection() -> None:
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]
    collection = "/api/v1/activities/{identifier}/revisions/{revision_id}/decisions/"

    assert "post" in paths[collection]
    operation = paths[collection]["post"]
    assert operation.get("security")
    assert {"201", "401", "403", "404", "409", "422", "429", "503"} <= set(
        operation["responses"]
    )
    assert "post" not in paths.get(collection.removesuffix("/"), {})
