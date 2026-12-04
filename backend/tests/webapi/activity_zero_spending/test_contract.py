from app.serializers.activity_zero_spending import (
    ZeroSpendingCancellationRead,
    ZeroSpendingDecisionRead,
    ZeroSpendingDeclarationRead,
)
from AppMain.asgi import create_app


def test_zero_spending_routes_use_canonical_resources_and_location_headers():
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]
    collection = "/api/v1/activities/{identifier}/zero-spending-declarations/"
    detail = f"{collection}{{declaration_id}}/"
    decisions = f"{collection}{{declaration_id}}/decisions/"
    cancellation = f"{collection}{{declaration_id}}/cancellation/"

    assert {"get", "post"} <= paths[collection].keys()
    assert set(paths[detail]) == {"get"}
    assert "post" in paths[decisions]
    assert "post" in paths[cancellation]

    for resource in (collection, decisions, cancellation):
        response = paths[resource]["post"]["responses"]["201"]
        assert "Location" in response["headers"]

    retired = (
        "/api/v1/activities/{identifier}/zero-spending-declarations",
        "/api/v1/activities/{identifier}/zero-spending-declarations/{declaration_id}/decisions",
        "/api/v1/activities/{identifier}/zero-spending-declarations/{declaration_id}/cancellation",
    )
    assert all(resource not in paths for resource in retired)

    declaration = ZeroSpendingDeclarationRead.model_construct(
        activity_id="activity-1",
        approved_revision_id="revision-1",
        submitter_id="user-1",
    )
    decision = ZeroSpendingDecisionRead.model_construct(actor_id="user-1")
    cancellation = ZeroSpendingCancellationRead.model_construct(actor_id="user-1")
    assert all(
        field not in declaration.model_dump()
        for field in ("activity_id", "approved_revision_id", "submitter_id")
    )
    assert "actor_id" not in decision.model_dump()
    assert "actor_id" not in cancellation.model_dump()
