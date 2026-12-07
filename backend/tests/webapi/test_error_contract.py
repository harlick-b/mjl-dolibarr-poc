import secrets

from fastapi import Request
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

from AppMain.asgi import create_app, public_form_fields, validation_fields


def test_http_validation_responses_keep_safe_limits_and_auth_privacy(monkeypatch):
    monkeypatch.setenv("MJL_AUTH_MODE", "off")
    app = create_app(
        f"postgresql+psycopg://test:{secrets.token_hex(16)}@localhost/mjl_test_unused"
    )
    app.state.auth = None

    class Input(BaseModel):
        name: str = Field(max_length=4)
        year: int = Field(ge=2020)

    def endpoint(body: Input):
        return {"ok": True}

    app.post("/contract-test")(endpoint)
    app.post("/api/v1/auth/contract-test")(endpoint)
    client = TestClient(app)
    invalid = {"name": "private value", "year": 2000}
    response = client.post("/contract-test", json=invalid)
    assert response.status_code == 422
    assert response.json()["fields"] == [
        {
            "path": ["name"],
            "code": "string_too_long",
            "message": "Saisissez au maximum 4 caractères.",
        },
        {
            "path": ["year"],
            "code": "greater_than_equal",
            "message": "Saisissez un nombre supérieur ou égal à 2020.",
        },
    ]
    assert "private value" not in response.text
    auth_response = client.post("/api/v1/auth/contract-test", json=invalid)
    assert auth_response.status_code == 422
    assert "fields" not in auth_response.json()


def test_validation_fields_exposes_safe_public_paths_and_messages() -> None:
    assert validation_fields(
        [
            {"loc": ("body", "name"), "type": "missing"},
            {"loc": ("body", "tasks", 0, "planned_end"), "type": "date_parsing"},
            {"loc": ("query", "limit"), "type": "greater_than_equal"},
        ]
    ) == [
        {
            "path": ["name"],
            "code": "missing",
            "message": "Ce champ est obligatoire.",
        },
        {
            "path": ["tasks", 0, "planned_end"],
            "code": "date_parsing",
            "message": "Saisissez une date valide.",
        },
        {
            "path": ["query", "limit"],
            "code": "greater_than_equal",
            "message": "La valeur est trop petite.",
        },
    ]


def test_validation_fields_omits_locationless_errors() -> None:
    assert validation_fields([{"loc": (), "type": "value_error"}]) is None


def test_authentication_fields_remain_generic_but_profile_fields_are_public() -> None:
    def request(path: str) -> Request:
        return Request({"type": "http", "path": path, "headers": []})

    fields = [{"path": ["email"], "code": "missing", "message": "privé"}]
    assert public_form_fields(request("/api/v1/auth/login/"), fields) is None
    assert public_form_fields(request("/api/v1/auth/profile/"), fields) == fields
