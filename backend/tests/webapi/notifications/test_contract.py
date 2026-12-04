from app.serializers.notifications import NotificationRead
from AppMain.asgi import create_app


def test_notification_openapi_uses_collection_and_item_resource_contracts() -> None:
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]

    assert set(paths["/api/v1/notifications/"]) == {"get"}
    assert set(paths["/api/v1/notifications/{identifier}/"]) == {"patch"}
    assert "/api/v1/notifications" not in paths
    assert "/api/v1/notifications/{identifier}" not in paths

    item = NotificationRead.model_validate(
        {
            "kind": "deadline",
            "id": "notice",
            "activity_id": "activity",
            "activity_reference": "ACT-001",
            "activity_name": "Activity",
            "approved_revision_id": None,
            "pta_year": 2028,
            "planned_end": "2028-02-28",
            "due_on": "2028-02-08",
            "request_id": None,
            "created_at": "2028-01-01T00:00:00",
            "read_at": None,
            "email_status": "failed",
            "version": 1,
        }
    )
    serialized = item.model_dump()
    assert all(
        field not in serialized
        for field in ("email_status", "due_on", "request_id", "pta_year")
    )
