from app.serializers.activity_settlements import (
    ReversementRead,
    VirementConfirmationRead,
)
from AppMain.asgi import create_app


def test_activity_settlement_routes_use_canonical_resources_and_location_headers():
    app = create_app("postgresql+psycopg://test:test@localhost/mjl_test_contract")
    paths = app.openapi()["paths"]
    base = "/api/v1/activities/{identifier}/virement-requests/{request_id}/"
    confirmation = f"{base}confirmation/"
    reversement = f"{base}reversement/"

    assert "post" in paths[confirmation]
    assert "post" in paths[f"{confirmation}corrections/"]
    assert "get" in paths[f"{confirmation}history/"]
    assert "post" in paths[reversement]
    assert "post" in paths[f"{reversement}corrections/"]
    assert "get" in paths[f"{reversement}history/"]

    for resource in (
        confirmation,
        f"{confirmation}corrections/",
        reversement,
        f"{reversement}corrections/",
    ):
        response = paths[resource]["post"]["responses"]["201"]
        assert "Location" in response["headers"]

    retired = (
        confirmation.removesuffix("/"),
        f"{confirmation}corrections".replace("//", "/"),
        f"{confirmation}history".replace("//", "/"),
        reversement.removesuffix("/"),
        f"{reversement}corrections".replace("//", "/"),
        f"{reversement}history".replace("//", "/"),
    )
    assert all(resource not in paths for resource in retired)

    confirmation = VirementConfirmationRead.model_construct(actor_id="user-1")
    reversement = ReversementRead.model_construct(actor_id="user-1")
    assert "actor_id" not in confirmation.model_dump()
    assert "actor_id" not in reversement.model_dump()
