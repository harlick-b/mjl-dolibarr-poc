# ruff: noqa: F401, F811
import json
import os
from datetime import date
from pathlib import Path

import pytest

from tests.execution.test_execution import approved_execution_activity, execution_path
from tests.planning.test_planning import admin, patch, planning
from tests.webapi.test_programming_permissions import grant


@pytest.fixture(autouse=True)
def permission_workflow_budget(auth_env):
    # These API journeys run five actors behind one synthetic IP. Configure
    # their budget before app construction; auth tests keep the normal limits.
    path = Path(os.environ["MJL_AUTH_POLICY_FILE"])
    policy = json.loads(path.read_text())
    policy["ip_limit"] = 1000
    path.write_text(json.dumps(policy))


def test_progress_and_expense_have_independent_current_permissions(planning):
    activity = approved_execution_activity(
        planning, planned_end=f"{date.today().year}-12-31"
    )
    task = activity["tasks"][0]
    grant(planning, "agent", "expense.record", "deny")
    body = {
        "action": "record",
        "expected_version": activity["version"],
        "expected_approved_revision_id": activity["approved_revision_id"],
        "progress": "50",
        "execution_completed": False,
        "execution_observation": "Travail en cours",
        "actual_spent": "1000",
    }
    path = execution_path(activity, task)
    denied = patch(planning["agent"], path, body)
    assert denied.status_code == 403, denied.text
    body["actual_spent"] = None
    progress = patch(planning["agent"], path, body)
    assert progress.status_code == 200, progress.text
    assert progress.json()["tasks"][0]["progress"] == "50.00"
    assert progress.json()["tasks"][0]["actual_spent"] is None
    grant(planning, "agent", "expense.record")
    grant(planning, "agent", "execution.progress", "deny")
    body.update(
        expected_version=progress.json()["version"],
        actual_spent="1000",
        correction_reason="Dépense reçue",
    )
    recorded = patch(planning["agent"], path, body)
    assert recorded.status_code == 200, recorded.text
    assert recorded.json()["tasks"][0]["actual_spent"] == "1000"
    body.update(
        expected_version=recorded.json()["version"],
        progress="100",
        execution_completed=True,
    )
    denied = patch(planning["agent"], path, body)
    assert denied.status_code == 403, denied.text


def test_financial_review_uses_grants_and_keeps_distinct_reviewers(planning):
    from tests.execution.test_zero_spending import collection, finish_zero_activity
    from tests.planning.test_planning import post

    activity = finish_zero_activity(planning)
    submitted = post(
        planning["agent"],
        collection(activity),
        {
            "expected_version": activity["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "reason": "Aucune dépense engagée",
        },
    )
    assert submitted.status_code == 201, submitted.text
    request = submitted.json()
    path = f"{collection(activity)}{request['id']}/decisions/"
    grant(planning, "agent2", "zero_spending.prevalidate")
    grant(planning, "agent2", "zero_spending.approve")
    first = post(
        planning["agent2"],
        path,
        {"expected_version": request["activity_version"], "decision": "prevalidate"},
    )
    assert first.status_code == 201, first.text
    assert first.json()["decisions"][0]["actor_role"] == "AGENT_SAISIE"
    same = post(
        planning["agent2"],
        path,
        {"expected_version": first.json()["activity_version"], "decision": "approve"},
    )
    assert same.status_code == 409, same.text
    grant(planning, "agent", "zero_spending.approve")
    own = post(
        planning["agent"],
        path,
        {"expected_version": first.json()["activity_version"], "decision": "approve"},
    )
    assert own.status_code == 409, own.text
    grant(planning, "supervisor", "zero_spending.approve")
    final = post(
        planning["supervisor"],
        path,
        {"expected_version": first.json()["activity_version"], "decision": "approve"},
    )
    assert final.status_code == 201, final.text
    assert final.json()["decisions"][-1]["actor_role"] == "AGENT_VERIFICATEUR"
    import pytest
    from alembic import command
    from alembic.config import Config

    with pytest.raises(
        RuntimeError, match="Cannot discard custom assignments or permission versions"
    ):
        command.downgrade(Config("alembic.ini"), "0063_programming_permissions")
    still_approved = planning["agent"].get(collection(activity) + request["id"] + "/")
    assert still_approved.status_code == 200, still_approved.text
    assert still_approved.json()["state"] == "approved"


def test_expense_correction_is_independent_from_programming_permissions(planning):
    from tests.execution.test_virement import approved_disbursement
    from tests.planning.test_planning import post

    activity, source = approved_disbursement(planning)
    path = f"/api/v1/activities/{activity['id']}"
    grant(planning, "agent", "expense_correction.edit", "deny")
    frozen = planning["agent"].get(path + "/").json()
    assert "open_amendment" not in frozen["allowed_actions"]
    assert frozen["expense_correction_context"] is None
    grant(planning, "agent", "expense_correction.edit")
    grant(planning, "agent", "planning.amend", "deny")
    grant(planning, "agent", "planning.submit", "deny")
    opened = post(
        planning["agent"],
        path + "/amendments/",
        {
            "expected_version": source["activity_version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "reason": "Correction de facture",
            "expense_changes": [
                {"task_id": activity["tasks"][0]["id"], "amount": "70000"}
            ],
        },
    )
    assert opened.status_code == 201, opened.text
    submitted = post(
        planning["agent"],
        path + "/submissions/",
        {"expected_version": opened.json()["version"]},
    )
    assert submitted.status_code == 201, submitted.text
    grant(planning, "supervisor", "expense_correction.prevalidate", "deny")
    decisions = path + f"/revisions/{submitted.json()['id']}/decisions/"
    denied = post(
        planning["supervisor"],
        decisions,
        {
            "expected_version": submitted.json()["activity_version"],
            "decision": "prevalidate",
        },
    )
    assert denied.status_code == 403, denied.text
    grant(planning, "supervisor", "planning.prevalidate", "deny")
    grant(planning, "supervisor", "expense_correction.prevalidate")
    reviewed = post(
        planning["supervisor"],
        decisions,
        {
            "expected_version": submitted.json()["activity_version"],
            "decision": "prevalidate",
        },
    )
    assert reviewed.status_code == 201, reviewed.text

    first_page = planning["agent"].get(path + "/revisions/?limit=1").json()
    assert first_page["next"]
    grant(planning, "agent", "finance.read", "deny")
    later_page = planning["agent"].get(first_page["next"])
    assert later_page.status_code == 200, later_page.text
    assert later_page.json()["count"] == 1
    activity_list = f"/api/v1/ptas/{activity['pta_id']}/activities/"
    hidden_state = planning["agent"].get(activity_list + "?state=prevalidated")
    assert hidden_state.status_code == 200, hidden_state.text
    assert hidden_state.json()["count"] == 0
    approved_list = planning["agent"].get(activity_list + "?state=approved")
    assert approved_list.status_code == 200, approved_list.text
    assert activity["id"] in {row["id"] for row in approved_list.json()["data"]}
    context = planning["agent"].get(
        f"/api/v1/projects/{activity['project_id']}/ptas/{opened.json()['placement_year']}/"
    )
    assert context.status_code == 200, context.text
    assert context.json()["summary"]["review"] == 0
    assert context.json()["summary"]["approved"] == 1
    history = planning["agent"].get(path + "/history/")
    assert history.status_code == 200, history.text
    assert not any(
        row["revision_id"] == submitted.json()["id"] for row in history.json()["data"]
    )
    revision = planning["agent"].get(path + f"/revisions/{submitted.json()['id']}/")
    assert revision.status_code == 404, revision.text
    detail = planning["agent"].get(path + "/")
    assert detail.status_code == 200, detail.text
    assert detail.json()["amendment"] is None
    assert detail.json()["current_revision_id"] == activity["approved_revision_id"]
    assert detail.json()["current_revision_number"] == 1
    amendment_id = opened.json()["amendment"]["id"]
    amendment = planning["agent"].get(path + f"/amendments/{amendment_id}/")
    assert amendment.status_code == 404, amendment.text
    revisions = planning["agent"].get(path + "/revisions/")
    assert revisions.status_code == 200, revisions.text
    assert not any(
        row.get("amendment_id") == amendment_id for row in revisions.json()["data"]
    )

    grant(planning, "validator", "finance.read", "deny")
    groups = planning["validator"].get("/api/v1/audit-groups/?record_type=activity")
    assert groups.status_code == 200, groups.text
    group = next(
        row for row in groups.json()["data"] if row["record_id"] == activity["id"]
    )
    assert group["activity_context"]["amendment_id"] is None
    assert group["activity_context"]["state"] == "approved"

    grant(planning, "agent", "finance.read")
    current = planning["agent"].get(path + "/").json()
    cancelled = post(
        planning["agent"],
        path + f"/amendments/{amendment_id}/cancellation/",
        {
            "expected_version": current["version"],
            "expected_approved_revision_id": current["approved_revision_id"],
            "reason": "Conserver la dépense initiale",
        },
    )
    assert cancelled.status_code == 200, cancelled.text
    grant(planning, "agent", "finance.read", "deny")
    revisions = planning["agent"].get(path + "/revisions/")
    assert revisions.status_code == 200, revisions.text
    assert not any(
        row.get("amendment_id") == amendment_id for row in revisions.json()["data"]
    )
    history = planning["agent"].get(path + "/history/")
    assert history.status_code == 200, history.text
    assert not any(
        row["action"] in {"activity.amendment_open", "activity.amendment_cancel"}
        for row in history.json()["data"]
    )


def test_financial_only_responsible_can_handle_repayment_after_closure(planning):
    from datetime import datetime
    from zoneinfo import ZoneInfo

    from tests.execution.test_documents import pdf, upload
    from tests.execution.test_reversement import confirmed_virement, reversement_path
    from tests.execution.test_reversement_requests import review
    from tests.planning.test_planning import post, put

    activity, _, virement, confirmation, _ = confirmed_virement(planning)
    actor_id = grant(planning, "supervisor", "repayment.request")
    for action in (
        "repayment.declare",
        "repayment.correct_declaration",
        "activity.close",
    ):
        grant(planning, "supervisor", action)
    path = f"/api/v1/activities/{activity['id']}"
    choices_response = planning["validator"].get("/api/v1/assignment-agents/")
    assert choices_response.status_code == 200, choices_response.text
    choices = choices_response.json()["data"]
    assert actor_id in {row["id"] for row in choices}
    denied = post(
        planning["supervisor"],
        path + "/closure/",
        {"expected_version": confirmation["activity_version"]},
    )
    assert denied.status_code == 403, denied.text
    assigned = put(
        planning["validator"],
        path + "/assignments/",
        {"expected_version": confirmation["activity_version"], "agent_ids": [actor_id]},
    )
    assert assigned.status_code == 200, assigned.text
    closed = post(
        planning["supervisor"],
        path + "/closure/",
        {"expected_version": assigned.json()["version"]},
    )
    assert closed.status_code == 200, closed.text
    assert closed.json()["state"] == "closed"
    collection = path + "/reversement-requests/"
    submitted = post(
        planning["supervisor"],
        collection,
        {
            "expected_version": closed.json()["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
        },
    )
    assert submitted.status_code == 201, submitted.text
    grant(planning, "agent2", "repayment.prevalidate")
    first = review(planning, collection, submitted.json(), "agent2", "prevalidate")
    final = review(planning, collection, first, "validator", "approve")
    body = {
        "expected_version": final["activity_version"],
        "return_date": datetime.now(ZoneInfo("Africa/Porto-Novo")).date().isoformat(),
        "note": "Retour externe effectué",
    }
    declared = post(planning["supervisor"], reversement_path(activity, virement), body)
    assert declared.status_code == 201, declared.text
    body.update(
        expected_version=declared.json()["activity_version"],
        note="Référence corrigée",
        reason="Référence précisée",
    )
    corrected = post(
        planning["supervisor"],
        reversement_path(activity, virement) + "corrections/",
        body,
    )
    assert corrected.status_code == 201, corrected.text
    evidence = upload(
        planning["supervisor"],
        activity["id"],
        pdf(),
        name="preuve.pdf",
        media="application/pdf",
        purpose="reversement",
    )
    assert evidence.status_code == 201, evidence.text
    grant(planning, "supervisor", "document.upload", "deny")
    blocked = upload(
        planning["supervisor"],
        activity["id"],
        pdf(),
        name="preuve.pdf",
        media="application/pdf",
        purpose="reversement",
    )
    assert blocked.status_code == 403, blocked.text
    grant(planning, "supervisor", "repayment.correct_declaration", "deny")
    body.update(
        expected_version=corrected.json()["activity_version"], note="Autre référence"
    )
    blocked = post(
        planning["supervisor"],
        reversement_path(activity, virement) + "corrections/",
        body,
    )
    assert blocked.status_code == 403, blocked.text


def test_denied_execution_actions_cannot_normalize_unrecorded_progress(planning):
    activity = approved_execution_activity(
        planning, planned_end=f"{date.today().year}-12-31"
    )
    task = activity["tasks"][0]
    grant(planning, "agent", "execution.progress", "deny")
    grant(planning, "agent", "expense.record", "deny")
    response = patch(
        planning["agent"],
        execution_path(activity, task),
        {
            "action": "record",
            "expected_version": activity["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "progress": "0",
            "execution_completed": False,
            "execution_observation": "",
            "actual_spent": None,
        },
    )
    assert response.status_code == 403, response.text
    current = planning["agent"].get(f"/api/v1/activities/{activity['id']}/").json()
    assert current["version"] == activity["version"]


@pytest.mark.parametrize("withdrawal", ["action", "admission"])
def test_return_only_financial_review_and_queued_mail_recheck(
    planning, monkeypatch, withdrawal
):
    from sqlalchemy import select
    from sqlalchemy.orm import Session

    from app.planning.core.models import FinancialWorkflowNotification
    from app.planning.notifications.financial_notifications import (
        deliver_financial_notification,
    )
    from tests.auth.test_auth import messages
    from tests.execution.test_financial_returns import request_fixture
    from tests.planning.test_planning import post

    grant(planning, "supervisor", "disbursement.prevalidate", "deny")
    activity, path, request, _ = request_fixture(planning, "disbursement")
    inbox = planning["supervisor"].get("/api/v1/notifications/").json()
    assert any(
        row["kind"] == "financial_review" and row["activity_id"] == activity["id"]
        for row in inbox["data"]
    )
    detail = planning["supervisor"].get(path + request["id"] + "/").json()
    assert set(detail["allowed_actions"]) == {"read", "return"}
    monkeypatch.setattr(
        "app.webapi.activity_disbursements.deliver_financial_notification",
        lambda *args: None,
    )
    returned = post(
        planning["supervisor"],
        path + request["id"] + "/decisions/",
        {
            "expected_version": request["activity_version"],
            "decision": "return",
            "reason": "Préciser le montant",
        },
    )
    assert returned.status_code == 201, returned.text
    with Session(planning["auth"].engine) as db:
        identifier = db.scalar(
            select(FinancialWorkflowNotification.id).where(
                FinancialWorkflowNotification.request_id == request["id"],
                FinancialWorkflowNotification.kind == "financial_correction",
                FinancialWorkflowNotification.email_status == "unconfirmed",
            )
        )
    assert identifier is not None
    if withdrawal == "action":
        grant(planning, "agent", "disbursement.request", "deny")
    else:
        from sqlalchemy import text

        with planning["auth"].engine.begin() as db:
            db.execute(
                text(
                    "UPDATE auth_user SET application_access=false "
                    "WHERE email='agent@example.test'"
                )
            )
    assert deliver_financial_notification(planning["auth"], identifier) == "skipped"
    assert not [
        m
        for m in messages(planning["auth"].mail.directory)
        if m["kind"] == "financial_correction"
    ]
    inbox = planning["agent"].get("/api/v1/notifications/")
    if withdrawal == "action":
        assert not any(
            row["kind"] == "financial_correction" for row in inbox.json()["data"]
        )
    else:
        assert inbox.status_code == 401
