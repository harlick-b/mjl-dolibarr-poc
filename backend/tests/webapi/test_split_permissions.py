# ruff: noqa: F401, F811
from tests.planning.test_planning import admin, planning, post, put
from tests.webapi.test_programming_permissions import grant


def test_partner_create_grant_does_not_authorize_edit(planning):
    grant(planning, "agent", "partner.create")
    created = post(
        planning["agent"],
        "/api/v1/partners/",
        {"name": "Création isolée", "description": ""},
    )
    assert created.status_code == 201, created.text
    row = created.json()
    assert "edit" not in row["allowed_actions"]
    response = put(
        planning["agent"],
        f"/api/v1/partners/{row['id']}/",
        {
            "name": "Modification interdite",
            "description": "",
            "expected": {"name": row["name"], "description": row["description"]},
        },
    )
    assert response.status_code == 403, response.text
    grant(planning, "agent", "partner.edit")
    response = put(
        planning["agent"],
        f"/api/v1/partners/{row['id']}/",
        {
            "name": "Modification autorisée",
            "description": "",
            "expected": {"name": row["name"], "description": row["description"]},
        },
    )
    assert response.status_code == 200, response.text


def test_read_sections_and_document_bytes_are_independent(planning):
    from tests.execution.test_documents import upload
    from tests.execution.test_execution import (
        approved_execution_activity,
        execution_path,
    )
    from tests.planning.test_planning import patch

    item = approved_execution_activity(planning)
    recorded = patch(
        planning["agent"],
        execution_path(item, item["tasks"][0]),
        {
            "action": "record",
            "expected_version": item["version"],
            "expected_approved_revision_id": item["approved_revision_id"],
            "progress": "100",
            "actual_spent": "100000",
            "execution_completed": True,
            "execution_observation": "Terminé.",
        },
    )
    assert recorded.status_code == 200, recorded.text
    document = upload(planning["agent"], item["id"])
    assert document.status_code == 201, document.text
    client = planning["agent"]
    grant(planning, "agent", "finance.read", "deny")
    grant(planning, "agent", "expense.read", "deny")
    grant(planning, "agent", "document.download", "deny")
    detail = client.get(f"/api/v1/activities/{item['id']}/execution/")
    assert detail.status_code == 200, detail.text
    data = detail.json()
    assert data["tasks"][0]["progress"] == "100.00"
    assert data["tasks"][0]["actual_spent"] is None
    assert data["spending_total"] is None
    assert data["virement_context"] is None
    assert data["realization_status"] is None
    assert data["readable_sections"] == ["execution"]
    assert client.get(f"/api/v1/activities/{item['id']}/").status_code == 200
    history = client.get(f"/api/v1/activities/{item['id']}/execution/history/")
    assert history.status_code == 200, history.text
    assert history.json()["data"][0]["after"]["actual_spent"] is None
    dashboard = client.get(f"/api/v1/ptas/{item['pta_id']}/dashboard/")
    assert dashboard.status_code == 200, dashboard.text
    assert dashboard.json()["physical"] is not None
    assert dashboard.json()["financial"] is None
    assert dashboard.json()["finance"] is None
    filtered = client.get(f"/api/v1/ptas/{item['pta_id']}/execution/?state=review")
    assert filtered.status_code == 403, filtered.text
    metadata = client.get(f"/api/v1/activities/{item['id']}/documents/")
    assert metadata.status_code == 200, metadata.text
    assert "download" not in metadata.json()["data"][0]["allowed_actions"]
    binary = client.get(
        f"/api/v1/activities/{item['id']}/documents/{document.json()['id']}/download/"
    )
    assert binary.status_code == 403, binary.text


def test_finance_reader_does_not_require_physical_or_document_reading(planning):
    from tests.execution.test_virement import approved_disbursement

    item, request = approved_disbursement(planning)
    grant(planning, "agent", "execution.read", "deny")
    grant(planning, "agent", "document.read", "deny")
    client = planning["agent"]
    path = f"/api/v1/activities/{item['id']}"
    response = client.get(path + "/execution/")
    assert response.status_code == 200, response.text
    assert response.json()["readable_sections"] == ["finance"]
    assert response.json()["progress"] is None
    assert response.json()["tasks"][0]["execution_completed"] is None
    assert response.json()["virement_context"] is not None
    response = client.get(path + f"/disbursement-requests/{request['id']}/")
    assert response.status_code == 200, response.text
    assert response.json()["attachment"] is None
    assert response.json()["amount"] == request["amount"]
    choices = client.get(f"/api/v1/ptas/{item['pta_id']}/execution/agents/")
    assert choices.status_code == 200, choices.text
    assert choices.json()["count"] > 0


def test_pta_metadata_remains_available_without_activity_read(planning):
    from tests.planning.test_amendments import approved_activity

    item, _ = approved_activity(planning)
    grant(planning, "agent", "activity.read", "deny")
    client = planning["agent"]
    collection = client.get(f"/api/v1/projects/{item['project_id']}/ptas/")
    assert collection.status_code == 200, collection.text
    row = next(row for row in collection.json()["data"] if row["id"] == item["pta_id"])
    assert row["summary"] is None
    context = client.get(
        f"/api/v1/projects/{item['project_id']}/ptas/{item['placement_year']}/"
    )
    assert context.status_code == 200, context.text
    assert context.json()["pta"]["id"] == item["pta_id"]
    assert context.json()["summary"] is None
    assert context.json()["approved_plan"] is None
    assert (
        client.get(f"/api/v1/ptas/{item['pta_id']}/activity-agents/").status_code == 403
    )
