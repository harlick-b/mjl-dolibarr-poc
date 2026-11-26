from AppMain.asgi import create_app


def test_task_category_openapi_uses_collection_slash_without_item_mutations() -> None:
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]

    assert set(paths["/api/v1/task-categories/"]) == {"get", "post"}
    assert "/api/v1/task-categories" not in paths
    assert not any(path.startswith("/api/v1/task-categories/{") for path in paths)
