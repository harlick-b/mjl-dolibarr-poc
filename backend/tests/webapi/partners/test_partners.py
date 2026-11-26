# ruff: noqa: F811
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.models import Audit
from tests.planning.test_planning import admin, planning, post, put  # noqa: F401


def test_partner_resource_preserves_permissions_stale_guard_and_atomic_audit(
    planning,
) -> None:
    validator = planning["validator"]
    created = post(
        validator,
        "/api/v1/partners/",
        {"name": "  Partenaire pilote  ", "description": "  Avant  "},
    )
    assert created.status_code == 201, created.text
    partner = created.json()
    assert partner["name"] == "Partenaire pilote"
    assert partner["description"] == "Avant"
    assert created.headers["location"].endswith(f"/api/v1/partners/{partner['id']}/")

    page = validator.get("/api/v1/partners/", params={"limit": 60})
    assert page.status_code == 200, page.text
    assert page.json()["object"] == "list"
    assert page.json()["count"] == 1
    assert page.json()["data"][0]["project_count"] == 0

    command = {
        "name": "Partenaire corrigé",
        "description": "Après",
        "expected": {"name": "Partenaire pilote", "description": "Avant"},
    }
    path = f"/api/v1/partners/{partner['id']}/"
    for role in ("agent", "supervisor", "admin"):
        assert put(planning[role], path, command).status_code == 403
    updated = put(validator, path, command)
    assert updated.status_code == 200, updated.text
    assert updated.json()["name"] == "Partenaire corrigé"
    assert put(validator, path, command).status_code == 409

    with Session(planning["auth"].engine) as db:
        events = list(
            db.scalars(
                select(Audit)
                .where(Audit.target == partner["id"])
                .order_by(Audit.occurred_at)
            )
        )
    assert [event.action for event in events] == ["partner.create", "partner.update"]
    assert events[-1].business["before"]["name"] == "Partenaire pilote"
    assert events[-1].business["after"]["name"] == "Partenaire corrigé"


def test_partner_list_rejects_invalid_limits_and_cursors(planning) -> None:
    client = planning["agent"]

    assert client.get("/api/v1/partners/", params={"limit": 101}).status_code == 422
    assert (
        client.get("/api/v1/partners/", params={"cursor": "invalid"}).status_code == 422
    )
