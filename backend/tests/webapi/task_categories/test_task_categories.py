# ruff: noqa: F811
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.auth.models import Audit
from tests.planning.test_planning import admin, planning, post  # noqa: F401


def test_task_category_resource_preserves_scope_permissions_and_audit(planning) -> None:
    created = []
    for role in ("agent", "validator"):
        response = post(
            planning[role],
            "/api/v1/task-categories/",
            {
                "label": f"  Catégorie {role}  ",
                "description": "  Interventions auprès des communautés  ",
            },
        )
        assert response.status_code == 201, response.text
        item = response.json()
        created.append(item)
        assert item["label"] == f"Catégorie {role}"
        assert item["description"] == "Interventions auprès des communautés"
        assert "create" in item["allowed_actions"]
        assert response.headers["location"].endswith(
            f"/api/v1/task-categories/{item['id']}/"
        )

    page = planning["agent"].get("/api/v1/task-categories/", params={"limit": 60})
    assert page.status_code == 200, page.text
    assert page.json()["object"] == "list"
    assert page.json()["count"] == 2
    assert [row["id"] for row in page.json()["data"]] == [
        created[1]["id"],
        created[0]["id"],
    ]

    for role in ("supervisor", "admin"):
        assert (
            post(
                planning[role], "/api/v1/task-categories/", {"label": "Interdit"}
            ).status_code
            == 403
        )
    assert planning["admin"].get("/api/v1/task-categories/").status_code == 403
    assert (
        planning["agent"]
        .post("/api/v1/task-categories/", json={"label": "Sans CSRF"})
        .status_code
        == 403
    )
    assert (
        post(planning["agent"], "/api/v1/task-categories/", {"label": " "}).status_code
        == 422
    )

    with Session(planning["auth"].engine) as db:
        audits = list(
            db.scalars(
                select(Audit)
                .where(Audit.action == "operation_type.create")
                .order_by(Audit.occurred_at)
            )
        )
    assert [audit.target for audit in audits] == [item["id"] for item in created]


def test_task_category_list_rejects_invalid_limits_and_cursors(planning) -> None:
    client = planning["agent"]

    assert (
        client.get("/api/v1/task-categories/", params={"limit": 101}).status_code == 422
    )
    assert (
        client.get("/api/v1/task-categories/", params={"cursor": "invalid"}).status_code
        == 422
    )


def test_task_category_create_rolls_back_when_audit_fails(
    planning, monkeypatch
) -> None:
    client = planning["agent"]

    def fail(*_args, **_kwargs):
        raise SQLAlchemyError("synthetic audit failure")

    monkeypatch.setattr(planning["auth"], "business_audit", fail)
    response = post(client, "/api/v1/task-categories/", {"label": "Rollback"})

    assert response.status_code == 503
    assert client.get("/api/v1/task-categories/").json()["count"] == 0
