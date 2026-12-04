from app.serializers.activity_documents import (
    ActivityDocumentRead,
    ActivityDocumentWithdrawalRead,
)
from AppMain.asgi import create_app


def test_activity_document_response_hides_internal_context() -> None:
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]
    resource = "/api/v1/activities/{activity_id}/documents/"
    assert {"get", "post"} <= paths[resource].keys()

    document = ActivityDocumentRead.model_construct(activity_id="activity-1")
    withdrawal = ActivityDocumentWithdrawalRead.model_construct(
        withdrawn_by_id="user-1", replacement_document_id="document-2"
    )
    assert "activity_id" not in document.model_dump()
    assert "withdrawn_by_id" not in withdrawal.model_dump()
    assert "replacement_document_id" not in withdrawal.model_dump()
