# ruff: noqa: F401, F811
from sqlalchemy import text

from tests.planning.test_planning import admin, planning, post, references


def test_pta_permission_changes_apply_to_existing_session_and_each_page(planning):
    _, _, project = references(planning)
    client = planning["agent"]
    user_id = client.get("/api/v1/auth/session").json()["user"]["id"]
    paths = [
        "/api/v1/ptas/",
        f"/api/v1/projects/{project['id']}/ptas/",
        f"/api/v1/projects/{project['id']}/ptas/2027/",
    ]
    for path in paths:
        assert client.get(path).status_code == 200
    # A previously issued cursor must reauthorize too.
    assert (
        post(
            planning["supervisor"],
            paths[1],
            {
                "name": "PTA suivant",
                "year": 2028,
            },
        ).status_code
        == 201
    )
    next_page = client.get(paths[1] + "?limit=1").json()["next"]
    assert next_page
    paths.append(next_page)
    with planning["auth"].engine.begin() as db:
        db.execute(
            text(
                "INSERT INTO auth_permission_exception (user_id, permission, "
                "effect) VALUES (:user, 'business.read', 'deny')"
            ),
            {"user": user_id},
        )
    for path in paths:
        response = client.get(path)
        assert response.status_code == 403, response.text
        assert response.json()["code"] == "permission_denied"
        assert "data" not in response.json()
    assert client.get("/api/v1/auth/session").status_code == 200
    with planning["auth"].engine.begin() as db:
        db.execute(
            text("DELETE FROM auth_permission_exception WHERE user_id=:user"),
            {"user": user_id},
        )
    for path in paths:
        assert client.get(path).status_code == 200

    with planning["auth"].engine.begin() as db:
        db.execute(
            text(
                "DELETE FROM auth_role_permission "
                "WHERE role_id='AGENT_SAISIE' AND permission='business.read'"
            )
        )
    assert client.get(paths[0]).status_code == 403
    with planning["auth"].engine.begin() as db:
        db.execute(
            text(
                "INSERT INTO auth_permission_exception VALUES "
                "(:user, 'business.read', 'allow')"
            ),
            {"user": user_id},
        )
    assert client.get(paths[0]).status_code == 200
    with planning["auth"].engine.begin() as db:
        db.execute(text("UPDATE auth_role SET active=false WHERE id='AGENT_SAISIE'"))
    assert client.get(paths[0]).status_code == 403
    assert client.get("/api/v1/auth/session").status_code == 200


def test_public_invitation_contract_still_rejects_new_profiles(planning):
    for role in ["GARDE_DES_SCEAUX", "OBSERVATEUR", "PARTENAIRE", "sigre_custom"]:
        response = post(
            planning["admin"],
            "/api/v1/access/invitations",
            {
                "email": "unavailable-role@example.test",
                "full_name": "Future Reader",
                "role": role,
            },
        )
        assert response.status_code in {403, 422}, response.text
