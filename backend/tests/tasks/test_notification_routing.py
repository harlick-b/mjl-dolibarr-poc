# ruff: noqa: F401, F811
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.planning.core.models import (
    ActivityWorkflowNotification,
    FinancialWorkflowNotification,
)
from app.planning.notifications.financial_notifications import (
    deliver_financial_notification,
)
from app.planning.notifications.workflow_notifications import (
    deliver_workflow_notification,
)
from app.tasks.reviewer_summaries import dispatch_reviewer_summaries
from tests.auth.test_auth import messages
from tests.execution.test_financial_returns import request_fixture
from tests.execution.test_reminders import assign
from tests.planning.test_planning import admin, create_activity, planning, post
from tests.tasks.test_reviewer_summary_workflows import at, designate, summaries


@pytest.mark.parametrize("kind", ["activity", "disbursement"])
@pytest.mark.parametrize("retain_submitter", [True, False])
def test_return_emails_one_responsible_agent_but_keeps_all_in_app_notices(
    planning, kind, retain_submitter
):
    if kind == "activity":
        _, _, project, activity, _ = create_activity(planning)
        created = post(
            planning["validator"],
            f"/api/v1/projects/{project['id']}/ptas/",
            {"year": 2028, "name": "PTA 2028"},
        )
        assert created.status_code == 201, created.text
        response = post(
            planning["agent"],
            f"/api/v1/activities/{activity['id']}/submissions/",
            {"expected_version": activity["version"]},
        )
        assert response.status_code == 201, response.text
        request = response.json()
        path = f"/api/v1/activities/{activity['id']}/revisions"
        notice_kind = "activity_correction"
    else:
        activity, path, request, _ = request_fixture(planning, kind)
        path = path.rstrip("/")
        notice_kind = "financial_correction"
    current = planning["agent"].get(f"/api/v1/activities/{activity['id']}/").json()
    current, _ = assign(
        planning, current, *(["agent", "agent2"] if retain_submitter else ["agent2"])
    )
    response = post(
        planning["supervisor"],
        f"{path}/{request['id']}/decisions/",
        {
            "expected_version": current["version"],
            "decision": "return",
            "reason": "Préciser les montants.",
        },
    )
    assert response.status_code == 201, response.text
    mail = [
        m for m in messages(planning["auth"].mail.directory) if m["kind"] == notice_kind
    ]
    assert [m["recipient"] for m in mail] == [
        "agent@example.test" if retain_submitter else "agent2@example.test"
    ]
    for actor in ["agent", "agent2"] if retain_submitter else ["agent2"]:
        notices = planning[actor].get("/api/v1/notifications/").json()["data"]
        assert any(
            n["kind"] == notice_kind and n["reason"] == "Préciser les montants."
            for n in notices
        )
    if retain_submitter:
        # Simulate an older unattempted notification for the other Agent. Even
        # after reassignment, it must not send a second email for this return.
        model = (
            ActivityWorkflowNotification
            if kind == "activity"
            else FinancialWorkflowNotification
        )
        deliver = (
            deliver_workflow_notification
            if kind == "activity"
            else deliver_financial_notification
        )
        other_id = planning["agent2"].get("/api/v1/auth/session").json()["user"]["id"]
        with Session(planning["auth"].engine) as db, db.begin():
            other = db.scalar(
                select(model).where(
                    model.kind == notice_kind, model.recipient_id == other_id
                )
            )
            other.email_status = "unconfirmed"
            other.email_completed_at = None
            identifier = other.id
        current = planning["agent"].get(f"/api/v1/activities/{activity['id']}/").json()
        assign(planning, current, "agent2")
        assert deliver(planning["auth"], identifier) == "skipped"
        assert deliver(planning["auth"], identifier) is None
        assert (
            len(
                [
                    m
                    for m in messages(planning["auth"].mail.directory)
                    if m["kind"] == notice_kind
                ]
            )
            == 1
        )


@pytest.mark.parametrize("old_setting", [None, "false"])
def test_summary_rule_does_not_require_an_opt_in_setting(
    planning, monkeypatch, old_setting
):
    if old_setting is None:
        monkeypatch.delenv("MJL_REVIEWER_SUMMARY_ENABLED", raising=False)
    else:
        monkeypatch.setenv("MJL_REVIEWER_SUMMARY_ENABLED", old_setting)
    _, _, project, activity, _ = create_activity(planning)
    created = post(
        planning["validator"],
        f"/api/v1/projects/{project['id']}/ptas/",
        {"year": 2028, "name": "PTA 2028"},
    )
    assert created.status_code == 201, created.text
    designate(planning, project["id"])
    submitted = post(
        planning["agent"],
        f"/api/v1/activities/{activity['id']}/submissions/",
        {"expected_version": activity["version"]},
    )
    assert submitted.status_code == 201, submitted.text
    assert not [
        m
        for m in messages(planning["auth"].mail.directory)
        if m["kind"].startswith("activity_review_")
    ]
    # A legacy reviewer notice cannot restore individual delivery either.
    with Session(planning["auth"].engine) as db, db.begin():
        notice = db.scalar(
            select(ActivityWorkflowNotification).where(
                ActivityWorkflowNotification.kind == "activity_review"
            )
        )
        notice.email_status = "unconfirmed"
        notice.email_completed_at = None
        identifier = notice.id
    assert deliver_workflow_notification(planning["auth"], identifier) == "skipped"
    # The API fixture grants lifecycle access in memory; a separate process
    # needs that same test-only database authorization in its policy file.
    policy_path = Path(os.environ["MJL_AUTH_POLICY_FILE"])
    policy = json.loads(policy_path.read_text())
    policy["lifecycle_database"] = planning["auth"].engine.url.database
    policy_path.write_text(json.dumps(policy))
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "app.tasks.reviewer_summaries",
            "--now",
            at(4).isoformat(),
        ],
        env=os.environ.copy(),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "1"
    assert dispatch_reviewer_summaries(planning["auth"], at(4)) == 0
    assert [m["recipient"] for m in summaries(planning)] == ["supervisor@example.test"]


@pytest.mark.parametrize("submitter_active", [True, False])
def test_closed_reversement_prefers_newer_submitter_then_oldest_responsible_agent(
    planning, auth_env, submitter_active
):
    from contextlib import ExitStack

    from app.auth.models import User
    from tests.execution.test_reversement import confirmed_virement
    from tests.planning.test_planning import invite

    activity, _, _, _, _ = confirmed_virement(planning)
    current = planning["agent"].get(f"/api/v1/activities/{activity['id']}/").json()
    current, _ = assign(planning, current, "agent", "agent2")
    with ExitStack() as stack:
        planning["agent3"] = invite(
            planning["admin"], auth_env, stack, "agent3@example.test", "AGENT_SAISIE"
        )
        # The extra TestClient starts the app lifespan again. Restore the
        # disposable lifecycle authorization supplied by the planning fixture.
        auth = planning["admin"].app.state.auth
        auth.policy = auth.policy.model_copy(
            update={"lifecycle_database": auth.engine.url.database}
        )
        current, _ = assign(planning, current, "agent", "agent2", "agent3")
        closed = post(
            planning["agent"],
            f"/api/v1/activities/{activity['id']}/closure/",
            {"expected_version": current["version"]},
        )
        assert closed.status_code == 200, closed.text
        path = f"/api/v1/activities/{activity['id']}/reversement-requests/"
        submitted = post(
            planning["agent2"],
            path,
            {
                "expected_version": closed.json()["version"],
                "expected_approved_revision_id": current["approved_revision_id"],
            },
        )
        assert submitted.status_code == 201, submitted.text
        if not submitter_active:
            # Model a no-longer-active submitter after closure. The other two
            # responsible Agents remain eligible, with different assignment ages.
            with Session(planning["auth"].engine) as db, db.begin():
                db.scalar(
                    select(User).where(User.email == "agent2@example.test")
                ).state = "inactive"
        returned = post(
            planning["supervisor"],
            f"{path}{submitted.json()['id']}/decisions/",
            {
                "expected_version": submitted.json()["activity_version"],
                "decision": "return",
                "reason": "Préciser le reversement.",
            },
        )
        assert returned.status_code == 201, returned.text
        mail = [
            m
            for m in messages(planning["auth"].mail.directory)
            if m["kind"] == "financial_correction"
        ]
        assert [m["recipient"] for m in mail] == [
            "agent2@example.test" if submitter_active else "agent@example.test"
        ]
        for actor in ("agent", "agent3"):
            assert any(
                n["kind"] == "financial_correction"
                for n in planning[actor].get("/api/v1/notifications/").json()["data"]
            )
