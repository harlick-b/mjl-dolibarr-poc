from app.serializers.activity_detail import CorrectionOutput
from app.serializers.activity_revision import RevisionDecisionOutput
from AppMain.asgi import create_app


def test_activity_detail_openapi_uses_the_canonical_resource() -> None:
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]
    resource = "/api/v1/activities/{identifier}/"

    # Activity editing deliberately shares this item resource; this contract
    # owns the read operation while the edit contract owns PATCH.
    assert "get" in paths[resource]
    operation = paths[resource]["get"]
    assert operation.get("security")
    assert {"401", "403", "404", "409", "422", "429", "503"} <= set(
        operation["responses"]
    )
    assert "get" not in paths.get(resource.removesuffix("/"), {})

    correction = CorrectionOutput.model_construct(actor_id="user-1")
    assert "actor_id" not in correction.model_dump()

    decision = RevisionDecisionOutput.model_construct(actor_id="user-1")
    assert "actor_id" not in decision.model_dump()
