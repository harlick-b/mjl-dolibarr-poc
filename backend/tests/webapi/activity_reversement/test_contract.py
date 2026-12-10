from app.serializers.activity_reversement import RequestRead
from AppMain.asgi import create_app


def test_reversement_request_response_hides_internal_context() -> None:
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]
    resource = "/api/v1/activities/{identifier}/reversement-requests/"
    assert {"get", "post"} <= paths[resource].keys()

    request = RequestRead.model_construct(
        activity_id="activity-1",
        approved_revision_id="revision-1",
        submitter_id="user-1",
        snapshot={"excluded_reviewer_ids": ["user-2"]},
    )
    body = request.model_dump()
    assert all(
        field not in body
        for field in (
            "activity_id",
            "approved_revision_id",
            "submitter_id",
            "snapshot",
        )
    )
