from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.webapi import account_administration
from app.webapi.authentication import service


@pytest.mark.parametrize(
    "payload",
    [
        {"expected_version": 1, "role": "ADMIN_PLATEFORME"},
        {"expected_version": 1, "role": "AGENT_VERIFICATEUR", "deactivate": True},
    ],
)
def test_invalid_role_change_is_rejected_before_account_mutation(monkeypatch, payload):
    app = FastAPI()
    app.include_router(account_administration.router)
    app.dependency_overrides[service] = lambda: object()
    mutate = Mock()
    monkeypatch.setattr(account_administration, "change_lifecycle", mutate)
    with TestClient(app) as client:
        response = client.patch("/api/v1/access/users/user-id", json=payload)
    assert response.status_code == 422
    mutate.assert_not_called()


def test_deactivation_route_remains_available(monkeypatch):
    app = FastAPI()
    app.include_router(account_administration.router)
    app.dependency_overrides[service] = lambda: SimpleNamespace(
        policy=SimpleNamespace(cookie_name="mjl_local")
    )
    mutate = Mock(
        return_value={
            "id": "user-id",
            "email": "agent@example.test",
            "full_name": "Agent",
            "role": "AGENT_SAISIE",
            "state": "inactive",
            "version": 2,
        }
    )
    monkeypatch.setattr(account_administration, "change_lifecycle", mutate)
    with TestClient(app) as client:
        response = client.patch(
            "/api/v1/access/users/user-id",
            json={"expected_version": 1, "deactivate": True},
        )
    assert response.status_code == 200
    assert response.json()["state"] == "inactive"
    assert mutate.call_args.args[1].deactivate is True
    schema = app.openapi()["paths"]["/api/v1/access/users/{identifier}"]["patch"]
    assert schema["requestBody"]["content"]["application/json"]["schema"] == {
        "anyOf": [
            {"$ref": "#/components/schemas/RoleChange"},
            {"$ref": "#/components/schemas/Deactivation"},
        ],
        "title": "Body",
    }
