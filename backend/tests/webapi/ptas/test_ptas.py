# ruff: noqa: F401, F811
from tests.planning.test_planning import admin as admin
from tests.planning.test_planning import planning, post, put, references


def test_pta_resource_preserves_nested_identity_authorization_and_versioning(
    planning,
):
    _, _, project = references(planning)
    collection = f"/api/v1/projects/{project['id']}/ptas/"
    body = {
        "year": 2030,
        "name": "  Planification 2030  ",
        "description": " Objectifs annuels ",
    }

    assert post(planning["agent"], collection, body).status_code == 403
    created = post(planning["supervisor"], collection, body)
    assert created.status_code == 201, created.text
    pta = created.json()
    assert pta["name"] == "Planification 2030"
    assert pta["description"] == "Objectifs annuels"
    assert created.headers["location"].endswith(f"{collection}2030/")
    assert post(planning["validator"], collection, body).status_code == 409

    listed = planning["agent"].get(collection)
    assert listed.status_code == 200, listed.text
    [row] = [item for item in listed.json()["data"] if item["id"] == pta["id"]]
    assert row["project_id"] == project["id"]
    assert row["allowed_actions"] == ["read"]
    assert "version" not in row
    context = planning["agent"].get(f"{collection}2030/")
    assert context.status_code == 200, context.text
    assert context.json()["project"] == {
        "id": project["id"],
        "name": project["name"],
        "partner_name": "Partenaire Projet",
    }
    assert context.json()["pta"] == {
        **pta,
        "allowed_actions": ["read"],
        "project_name": None,
        "partner_name": None,
        "project_state": None,
        "summary": None,
    }
    assert planning["admin"].get("/api/v1/ptas/").status_code == 403

    update = {
        "name": "Planification révisée",
        "description": None,
        "expected_version": pta["version"],
    }
    item_path = f"/api/v1/ptas/{pta['id']}/"
    assert put(planning["agent"], item_path, update).status_code == 403
    assert put(planning["admin"], item_path, update).status_code == 403
    assert (
        put(planning["validator"], item_path, {**update, "year": 2031}).status_code
        == 422
    )
    revised = put(planning["validator"], item_path, update)
    assert revised.status_code == 200, revised.text
    assert revised.json()["name"] == "Planification révisée"
    assert revised.json()["project_id"] == project["id"]
    assert revised.json()["year"] == 2030
    assert put(planning["validator"], item_path, update).status_code == 409
