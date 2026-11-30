from AppMain.asgi import create_app


def test_remaining_activity_planning_resources_use_canonical_collections() -> None:
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]
    expected = {
        "/api/v1/activities/{identifier}/revisions/": {"get"},
        "/api/v1/activities/{identifier}/revisions/{revision_id}/": {"get"},
        "/api/v1/activities/{identifier}/assignments/": {"put"},
        "/api/v1/activities/{identifier}/amendments/": {"post"},
        "/api/v1/activities/{identifier}/amendments/{amendment_id}/": {"get"},
        "/api/v1/activities/{identifier}/amendments/{amendment_id}/cancellation/": {
            "post"
        },
        "/api/v1/activities/{identifier}/withdrawals/": {"post"},
        "/api/v1/activities/{identifier}/withdrawals/{withdrawal_id}/cancellation/": {
            "post"
        },
        "/api/v1/activities/{identifier}/transfers/": {"post"},
        "/api/v1/activities/{identifier}/transfers/{transfer_id}/cancellation/": {
            "post"
        },
    }

    for path, methods in expected.items():
        assert methods <= set(paths[path])
        assert methods.isdisjoint(paths.get(path.removesuffix("/"), {}))
