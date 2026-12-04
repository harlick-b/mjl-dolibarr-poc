from AppMain.asgi import create_app


def test_notification_openapi_uses_collection_and_item_resource_contracts() -> None:
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]

    assert set(paths["/api/v1/notifications/"]) == {"get"}
    assert set(paths["/api/v1/notifications/{identifier}/"]) == {"patch"}
    assert "/api/v1/notifications" not in paths
    assert "/api/v1/notifications/{identifier}" not in paths

    notification_schema = app.openapi()["components"]["schemas"]["NotificationRead"]
    assert "email_status" not in notification_schema["properties"]
    assert "due_on" not in notification_schema["properties"]
    assert "request_id" not in notification_schema["properties"]
