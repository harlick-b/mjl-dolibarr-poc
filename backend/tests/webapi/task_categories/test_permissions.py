# ruff: noqa: F401, F811
from sqlalchemy import text

from tests.planning.test_planning import admin, planning, post


def test_category_permission_overrides_role_without_relogin(planning):
    client = planning["supervisor"]
    user_id = client.get("/api/v1/auth/session").json()["user"]["id"]
    path = "/api/v1/task-categories/"
    assert post(client, path, {"label": "Refus initial"}).status_code == 403
    with planning["auth"].engine.begin() as db:
        db.execute(
            text(
                "INSERT INTO auth_permission_exception "
                "VALUES (:id, 'category.create', 'allow')"
            ),
            {"id": user_id},
        )
    response = post(client, path, {"label": "Catégorie autorisée"})
    assert response.status_code == 201, response.text
    assert "create" in response.json()["allowed_actions"]
    with planning["auth"].engine.begin() as db:
        db.execute(
            text(
                "UPDATE auth_permission_exception SET effect='deny' WHERE user_id=:id"
            ),
            {"id": user_id},
        )
    assert post(client, path, {"label": "Refus après retrait"}).status_code == 403
    page = client.get(path).json()
    assert page["count"] == 1
    assert "create" not in page["data"][0]["allowed_actions"]
