from app.serializers.activity_funding import (
    FundingCancellationRead,
    FundingDecisionRead,
    FundingRequestRead,
)
from AppMain.asgi import create_app


def test_activity_funding_uses_canonical_resource_contract() -> None:
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]
    collection = "/api/v1/activities/{identifier}/funding-requests/"
    detail = f"{collection}{{request_id}}/"

    assert set(paths[collection]) >= {"get", "post"}
    assert set(paths[detail]) >= {"get"}
    assert set(paths[f"{detail}decisions/"]) >= {"post"}
    assert set(paths[f"{detail}cancellation/"]) >= {"post"}
    assert not any(
        path.rstrip("/") == collection.rstrip("/") and path != collection
        for path in paths
    )

    for path in (collection, f"{detail}decisions/", f"{detail}cancellation/"):
        operation = paths[path]["post"]
        assert operation["security"]
        assert "201" in operation["responses"]
        assert "Location" in operation["responses"]["201"]["headers"]

    request = FundingRequestRead.model_construct(submitter_id="user-1")
    assert "submitter_id" not in request.model_dump()

    decision = FundingDecisionRead.model_construct(actor_id="user-1")
    cancellation = FundingCancellationRead.model_construct(actor_id="user-1")
    assert "actor_id" not in decision.model_dump()
    assert "actor_id" not in cancellation.model_dump()
