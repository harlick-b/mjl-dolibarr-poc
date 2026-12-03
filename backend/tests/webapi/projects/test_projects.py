# ruff: noqa: F401, F811
from tests.planning.test_planning import admin as admin
from tests.planning.test_planning import planning, post, put


def test_project_resource_preserves_authorization_versioning_and_relationships(
    planning,
):
    validator = planning["validator"]
    partner = post(validator, "/api/v1/partners/", {"name": "Partenaire Projet"}).json()

    created = post(
        validator,
        "/api/v1/projects/",
        {"partner_id": partner["id"], "name": "Projet initial"},
    )
    assert created.status_code == 201, created.text
    project = created.json()
    assert created.headers["location"].endswith(f"/api/v1/projects/{project['id']}/")

    listed = planning["agent"].get("/api/v1/projects/")
    assert listed.status_code == 200, listed.text
    [listed_project] = listed.json()["data"]
    assert listed_project == {
        key: value
        for key, value in {
            **project,
            "allowed_actions": ["read"],
            "partner_name": "Partenaire Projet",
        }.items()
        if key != "partner_id"
    }
    assert planning["agent"].get(f"/api/v1/projects/{project['id']}/").json() == {
        **project,
        "allowed_actions": ["read"],
        "partner_name": None,
    }
    assert planning["admin"].get("/api/v1/projects/").status_code == 403

    edit = {
        "action": "edit",
        "name": "Projet révisé",
        "expected_version": project["version"],
    }
    for role in ("agent", "supervisor", "admin"):
        assert (
            put(planning[role], f"/api/v1/projects/{project['id']}/", edit).status_code
            == 403
        )
    assert (
        put(
            validator,
            f"/api/v1/projects/{project['id']}/",
            {**edit, "partner_id": partner["id"]},
        ).status_code
        == 422
    )
    revised = put(validator, f"/api/v1/projects/{project['id']}/", edit)
    assert revised.status_code == 200, revised.text
    assert revised.json()["name"] == "Projet révisé"
    assert revised.json()["partner_id"] == partner["id"]
    assert put(validator, f"/api/v1/projects/{project['id']}/", edit).status_code == 409

    closed = put(
        validator,
        f"/api/v1/projects/{project['id']}/",
        {"action": "close", "expected_version": revised.json()["version"]},
    )
    assert closed.status_code == 200, closed.text
    assert closed.json()["state"] == "closed"
