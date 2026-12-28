# ruff: noqa: F401, F811
from datetime import datetime
from zoneinfo import ZoneInfo

from tests.execution.test_execution import approved_execution_activity, execution_path
from tests.planning.test_planning import admin, patch, planning


def test_consolidated_dashboard_reports_known_spending_without_waiting_for_payment(
    planning,
):
    activity = approved_execution_activity(
        planning, allocations=(100000, 200000), weights=("40", "60")
    )
    task = activity["tasks"][0]
    saved = patch(
        planning["agent"],
        execution_path(activity, task),
        {
            "action": "record",
            "expected_version": activity["version"],
            "actual_spent": "50000",
            "progress": "25",
            "execution_observation": "Avancement partiel",
            "execution_completed": False,
            "expected_approved_revision_id": activity["approved_revision_id"],
        },
    )
    assert saved.status_code == 200, saved.text
    response = planning["agent"].get(
        "/api/v1/dashboard/",
        params={
            "view": "pta",
            "year": datetime.now(ZoneInfo("Africa/Porto-Novo")).year,
        },
    )
    assert response.status_code == 200, response.text
    report = response.json()
    assert report["metrics"]["approved_budget"]["value"] == "300000"
    assert report["metrics"]["recorded_spending"]["value"] == "50000"
    assert report["metrics"]["recorded_spending"]["availability"] == "partial"
    assert report["metrics"]["financial_rate"]["value"] is None
    assert report["total"]["authorized_disbursements"]["value"] == "0"
    assert report["physical"]["in_progress"] == 1
    assert report["physical"]["closed"] == 0
    assert report["metrics"]["mean_physical_progress"]["sum_basis_points"] == "1000"
    assert planning["admin"].get("/api/v1/dashboard/").status_code == 403


def test_period_uses_external_date_and_preserves_unavailable_spending(planning):
    from tests.execution.test_reversement import confirmed_virement

    activity, _, _, confirmation, confirmation_path = confirmed_virement(planning)
    response = planning["agent"].get(
        "/api/v1/dashboard/",
        params={
            "view": "period",
            "from": "2026-10-01",
            "to": "2026-10-31",
        },
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["metrics"]["confirmed_transfers"]["value"] == "200000"
    assert data["metrics"]["recorded_spending"]["value"] is None
    assert (
        data["metrics"]["recorded_spending"]["reason"] == "historical_data_unavailable"
    )
    assert data["metrics"]["accepted_spending"]["value"] is None
    assert "physical" not in data
    assert "approved_budget" not in data["total"]
    assert "pending_returns" not in data["total"]
    outside = (
        planning["agent"]
        .get(
            "/api/v1/dashboard/",
            params={
                "view": "period",
                "from": "2026-11-01",
                "to": "2026-11-30",
            },
        )
        .json()
    )
    assert outside["metrics"]["confirmed_transfers"]["value"] == "0"
    assert outside["metrics"]["confirmed_transfers"]["availability"] == "complete"
    from tests.planning.test_planning import post

    corrected = post(
        planning["agent"],
        confirmation_path + "corrections/",
        {
            "expected_version": confirmation["activity_version"],
            "transfer_date": "2026-11-02",
            "note": "Date externe corrigée",
            "reason": "Date du justificatif vérifiée",
        },
    )
    assert corrected.status_code == 201, corrected.text
    for month, expected in (("10", "0"), ("11", "200000")):
        changed = planning["agent"].get(
            "/api/v1/dashboard/",
            params={
                "view": "period",
                "from": f"2026-{month}-01",
                "to": f"2026-{month}-30",
            },
        )
        assert changed.status_code == 200, changed.text
        assert changed.json()["total"]["confirmed_transfers"]["value"] == expected


def test_options_and_attention_are_authorized_and_independent_of_report_filters(
    planning,
):
    from uuid import uuid4

    from tests.planning.test_planning import plan, post, references

    partner, category, project = references(planning)
    created = post(
        planning["agent"],
        f"/api/v1/projects/{project['id']}/ptas/2027/activities/",
        {
            **plan(category),
            "request_key": str(uuid4()),
        },
    )
    assert created.status_code == 201, created.text
    options = planning["agent"].get(
        "/api/v1/dashboard/options/",
        params={
            "kind": "project",
            "partner": partner["id"],
        },
    )
    assert options.status_code == 200, options.text
    assert options.json()["count"] == 1
    assert options.json()["data"][0]["id"] == project["id"]
    attention = planning["agent"].get(
        "/api/v1/dashboard/attention/", params={"limit": 3}
    )
    assert attention.status_code == 200, attention.text
    assert attention.json()["count"] == 1
    assert attention.json()["data"][0]["activity_id"] == created.json()["id"]
    assert (
        planning["agent"]
        .get("/api/v1/dashboard/attention/", params={"project": project["id"]})
        .status_code
        == 422
    )
    assert planning["admin"].get("/api/v1/dashboard/options/").status_code == 403


def test_portfolio_totals_survive_column_pagination_and_resolve_legacy_pta(planning):
    from urllib.parse import urlsplit

    activities = []
    for budget, spent, progress in ((100000, 50000, "40"), (900000, 90000, "80")):
        activity = approved_execution_activity(
            planning, allocations=(budget,), weights=("100",)
        )
        saved = patch(
            planning["agent"],
            execution_path(activity, activity["tasks"][0]),
            {
                "action": "record",
                "expected_version": activity["version"],
                "expected_approved_revision_id": activity["approved_revision_id"],
                "actual_spent": str(spent),
                "progress": progress,
                "execution_completed": False,
                "execution_observation": "Progression vérifiable",
            },
        )
        assert saved.status_code == 200, saved.text
        activities.append(activity)
    response = planning["agent"].get("/api/v1/dashboard/?limit=1")
    assert response.status_code == 200, response.text
    report = response.json()
    assert report["metrics"]["financial_rate"]["value"] == "14.0"
    assert report["metrics"]["recorded_spending"]["value"] == "140000"
    assert report["metrics"]["recorded_spending"]["coverage"] == {
        "unit": "task",
        "known": 2,
        "expected": 2,
    }
    assert "coverage" not in report["metrics"]["approved_budget"]
    assert report["metrics"]["mean_physical_progress"]["sum_basis_points"] == "12000"
    assert report["metrics"]["mean_physical_progress"]["activity_count"] == 2
    assert report["comparison"]["count"] == 2
    assert len(report["comparison"]["data"]) == 1
    next_url = urlsplit(report["comparison"]["next"])
    second = planning["agent"].get(next_url.path + "?" + next_url.query).json()
    assert second["total"] == report["total"]
    assert (
        second["comparison"]["data"][0]["id"] != report["comparison"]["data"][0]["id"]
    )
    legacy = planning["agent"].get(
        "/api/v1/dashboard/", params={"pta": activities[0]["pta_id"]}
    )
    assert legacy.status_code == 200, legacy.text
    assert legacy.json()["metrics"]["approved_budget"]["value"] == "100000"
    assert legacy.json()["scope"]["project"] == activities[0]["project_id"]
    denied = planning["agent"].get(
        "/api/v1/dashboard/", params={"pta": activities[0]["pta_id"], "year": 2000}
    )
    assert denied.status_code == 422
    for path in (
        "",
        "options/",
        "attention/",
        "contributions/?metric=recorded_spending",
    ):
        assert planning["admin"].get("/api/v1/dashboard/" + path).status_code == 403
    assert planning["agent"].get("/api/v1/dashboard/?limit=101").status_code == 422
    assert planning["agent"].get("/api/v1/dashboard/?cursor=invalid").status_code == 422


def test_attention_cursor_survives_boundary_action_being_handled(planning):
    from urllib.parse import urlsplit
    from uuid import uuid4

    from tests.planning.test_planning import plan, post, references

    _, category, project = references(planning)
    activities = []
    for index in range(4):
        created = post(
            planning["agent"],
            f"/api/v1/projects/{project['id']}/ptas/2027/activities/",
            {
                **plan(category, name=f"Action {index}", planned_end="2027-12-31"),
                "request_key": str(uuid4()),
            },
        )
        assert created.status_code == 201, created.text
        activities.append(created.json())
    page = planning["agent"].get("/api/v1/dashboard/attention/?limit=3").json()
    assert page["count"] == 4
    boundary = next(a for a in activities if a["id"] == page["data"][-1]["activity_id"])
    submitted = post(
        planning["agent"],
        f"/api/v1/activities/{boundary['id']}/submissions/",
        {"expected_version": boundary["version"]},
    )
    assert submitted.status_code == 201, submitted.text
    url = urlsplit(page["next"])
    response = planning["agent"].get(url.path + "?" + url.query)
    assert response.status_code == 200, response.text
    final = response.json()
    assert final["count"] == 3
    assert len(final["data"]) == 1
    assert final["data"][0]["activity_id"] not in {
        r["activity_id"] for r in page["data"]
    }
    back = urlsplit(final["previous"])
    previous = planning["agent"].get(back.path + "?" + back.query).json()
    assert len(previous["data"]) == 2
    assert boundary["id"] not in {r["activity_id"] for r in previous["data"]}


def test_completed_zero_is_known_and_distinct_from_unavailable_history(planning):
    from tests.execution.test_zero_spending import finish_zero_activity

    finish_zero_activity(planning)
    current = planning["agent"].get("/api/v1/dashboard/").json()
    assert current["metrics"]["recorded_spending"]["value"] == "0"
    assert current["metrics"]["recorded_spending"]["availability"] == "complete"
    assert current["metrics"]["financial_rate"]["value"] == "0.0"
    assert current["physical"]["completed"] == 1
    assert current["physical"]["closed"] == 0
    assert current["physical"]["overdue"] == 0
    assert current["metrics"]["mean_physical_progress"]["sum_basis_points"] == "10000"
    period = planning["agent"].get("/api/v1/dashboard/?view=period").json()
    assert period["metrics"]["recorded_spending"]["value"] is None
    assert period["metrics"]["recorded_spending"]["availability"] == "unavailable"


def test_partner_comparison_uses_partner_creation_order_not_newest_project(planning):
    from tests.planning.test_planning import post, put, references

    older_partner, _, older_project = references(planning)
    newer_partner, _, _ = references(planning)
    closed = put(
        planning["validator"],
        f"/api/v1/projects/{older_project['id']}/",
        {"expected_version": older_project["version"], "action": "close"},
    )
    assert closed.status_code == 200, closed.text
    replacement = post(
        planning["validator"],
        "/api/v1/projects/",
        {"partner_id": older_partner["id"], "name": "Projet de remplacement"},
    )
    assert replacement.status_code == 201, replacement.text
    report = planning["agent"].get("/api/v1/dashboard/?group_by=partner&limit=1")
    assert report.status_code == 200, report.text
    assert report.json()["can_group_by_partner"] is True
    assert report.json()["comparison"]["data"][0]["id"] == newer_partner["id"]


def test_subtask_spending_is_counted_once_and_legacy_progress_stays_unavailable(
    planning,
):
    from copy import deepcopy

    from sqlalchemy import select, text
    from sqlalchemy.orm import Session

    from app.planning.core.models import ActivityRevision, Operation
    from app.planning.core.service import fingerprint

    activity = approved_execution_activity(
        planning, allocations=(100000, 200000), weights=("40", "60"), with_subtasks=True
    )
    task = activity["tasks"][0]
    child = task["subtasks"][0]
    saved = patch(
        planning["agent"],
        f"/api/v1/activities/{activity['id']}/tasks/{task['id']}/subtasks/{child['id']}/execution/",
        {
            "action": "record",
            "expected_version": activity["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "actual_spent": "30000",
            "progress": "25",
            "execution_completed": False,
            "execution_observation": "Sous-tâche en cours",
        },
    )
    assert saved.status_code == 200, saved.text
    report = planning["agent"].get("/api/v1/dashboard/").json()
    assert report["metrics"]["recorded_spending"]["value"] == "30000"
    assert report["metrics"]["recorded_spending"]["coverage"] == {
        "unit": "task",
        "known": 1,
        "expected": 2,
    }
    assert report["metrics"]["mean_physical_progress"]["sum_basis_points"] == "1000"
    # Reproduce retained pre-weighting information in this disposable fixture.
    with Session(planning["auth"].engine) as db, db.begin():
        db.execute(text("ALTER TABLE pta_activity_revision DISABLE TRIGGER USER"))
        revision = db.get(ActivityRevision, activity["approved_revision_id"])
        snapshot = deepcopy(revision.snapshot)
        for fact in snapshot["operations"]:
            fact.pop("weight", None)
        snapshot.pop("content_fingerprint", None)
        snapshot["content_fingerprint"] = fingerprint(snapshot)
        revision.snapshot = snapshot
        revision.fingerprint = snapshot["content_fingerprint"]
        for row in db.scalars(
            select(Operation).where(Operation.activity_id == activity["id"])
        ):
            row.weight_basis_points = None
        db.flush()
        db.execute(text("ALTER TABLE pta_activity_revision ENABLE TRIGGER USER"))
    legacy = planning["agent"].get("/api/v1/dashboard/").json()
    assert legacy["metrics"]["mean_physical_progress"]["availability"] == "unavailable"
    assert legacy["metrics"]["recorded_spending"]["value"] == "30000"
