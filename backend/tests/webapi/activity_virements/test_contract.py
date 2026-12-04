from app.serializers.activity_virements import (
    CancellationRead,
    ConfirmationRead,
    DecisionRead,
    ReversementDeclarationRead,
    VirementRead,
)
from AppMain.asgi import create_app


def test_activity_virement_routes_use_canonical_resources_and_location_headers():
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]
    collection = "/api/v1/activities/{identifier}/virement-requests/"
    detail = f"{collection}{{request_id}}/"

    assert {"get", "post"} <= paths[collection].keys()
    assert "post" in paths[f"{collection}with-attachment/"]
    assert "get" in paths[detail]
    assert "get" in paths[f"{detail}attachment/"]
    assert "post" in paths[f"{detail}decisions/"]
    assert "post" in paths[f"{detail}cancellation/"]

    for resource in (
        collection,
        f"{collection}with-attachment/",
        f"{detail}decisions/",
        f"{detail}cancellation/",
    ):
        response = paths[resource]["post"]["responses"]["201"]
        assert "Location" in response["headers"]

    retired = (
        "/api/v1/activities/{identifier}/virement-requests",
        "/api/v1/activities/{identifier}/virement-requests/with-attachment",
        "/api/v1/activities/{identifier}/virement-requests/{request_id}",
        "/api/v1/activities/{identifier}/virement-requests/{request_id}/attachment",
        "/api/v1/activities/{identifier}/virement-requests/{request_id}/decisions",
        "/api/v1/activities/{identifier}/virement-requests/{request_id}/cancellation",
    )
    assert all(resource not in paths for resource in retired)

    request = VirementRead.model_construct(
        approved_revision_id="revision-1", submitter_id="user-1"
    )
    assert "approved_revision_id" not in request.model_dump()
    assert "submitter_id" not in request.model_dump()

    for serializer in (
        DecisionRead,
        CancellationRead,
        ConfirmationRead,
        ReversementDeclarationRead,
    ):
        response = serializer.model_construct(actor_id="user-1")
        assert "actor_id" not in response.model_dump()
