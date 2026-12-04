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
            "planned_end": "2028-02-28",
            "created_at": "2028-01-01T00:00:00",
            "read_at": None,
            "version": 1,
        }
    )
    serialized = item.model_dump()
    assert set(serialized) == {
        "kind",
        "id",
        "activity_id",
        "activity_reference",
        "activity_name",
        "approved_revision_id",
        "planned_end",
        "pta_name",
        "project_name",
        "assigned_by",
        "stage",
        "reason",
        "handled_at",
        "request_kind",
        "created_at",
        "read_at",
        "version",
    }
