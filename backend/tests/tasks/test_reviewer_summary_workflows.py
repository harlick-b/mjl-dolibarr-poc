# ruff: noqa: F401, F811
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.models import User
from app.planning.core.models import (
    OwnershipContext,
    Project,
    ProjectSupervisor,
    ReviewerSummaryDelivery,
)
from app.tasks.reviewer_summaries import dispatch_reviewer_summaries
from app.xlib.mail import MailDeliveryUncertain
from tests.auth.test_auth import messages
from tests.planning.test_planning import admin, create_activity, planning, post


def designate(planning, project_id):
    with Session(planning["auth"].engine) as db, db.begin():
        supervisor = db.scalar(
            select(User).where(User.email == "supervisor@example.test")
        )
        validator = db.scalar(
            select(User).where(User.email == "validator@example.test")
        )
        project = db.get(Project, project_id)
        project.supervisor_id = supervisor.id
        db.add(
            ProjectSupervisor(
                context_id="MJL",
                project_id=project_id,
                supervisor_id=supervisor.id,
                assigned_at=planning["auth"].now(db),
            )
        )
        db.get(OwnershipContext, "MJL").validator_recipient_id = validator.id


def summaries(planning):
    return [
        m
        for m in messages(planning["auth"].mail.directory)
        if m["kind"] == "reviewer_summary"
    ]


def at(day):
    return datetime(2026, 12, day, 8, tzinfo=ZoneInfo("Africa/Porto-Novo"))


def test_old_pending_without_notification_is_sent_once_and_stays_pending(
    planning, monkeypatch
):
    monkeypatch.setenv("MJL_REVIEWER_SUMMARY_ENABLED", "true")
    _, _, project, activity, _ = create_activity(planning)
    created = post(
        planning["validator"],
        f"/api/v1/projects/{project['id']}/ptas/",
        {"year": 2028, "name": "PTA 2028"},
    )
    assert created.status_code == 201, created.text
    with Session(planning["auth"].engine) as db, db.begin():
        supervisor = db.scalar(
            select(User).where(User.email == "supervisor@example.test")
        )
        supervisor.state = "inactive"
    submitted = post(
        planning["agent"],
        f"/api/v1/activities/{activity['id']}/submissions/",
        {"expected_version": activity["version"]},
    )
    assert submitted.status_code == 201, submitted.text
    with Session(planning["auth"].engine) as db, db.begin():
        db.scalar(
            select(User).where(User.email == "supervisor@example.test")
        ).state = "active"
    designate(planning, project["id"])
    with ThreadPoolExecutor(max_workers=2) as executor:
        counts = list(
            executor.map(
                lambda _: dispatch_reviewer_summaries(planning["auth"], at(4)), range(2)
            )
        )
    assert sum(counts) == 1
    mail = summaries(planning)
    assert len(mail) == 1
    assert mail[0]["recipient"] == "supervisor@example.test"
    assert activity["reference"] in mail[0]["text"]
    assert "Nouveau" in mail[0]["text"]
    assert dispatch_reviewer_summaries(planning["auth"], at(7)) == 1
    assert sum("Nouveau" in m["text"] for m in summaries(planning)) == 1
    assert not [
        m
        for m in messages(planning["auth"].mail.directory)
        if m["kind"].startswith("activity_review_")
    ]


def pending_activity(planning):
    _, _, project, activity, _ = create_activity(planning)
    created = post(
        planning["validator"],
        f"/api/v1/projects/{project['id']}/ptas/",
        {"year": 2028, "name": "PTA 2028"},
    )
    assert created.status_code == 201, created.text
    submitted = post(
        planning["agent"],
        f"/api/v1/activities/{activity['id']}/submissions/",
        {"expected_version": activity["version"]},
    )
    assert submitted.status_code == 201, submitted.text
    designate(planning, project["id"])
    return activity, submitted.json()


def test_overflow_remains_new_and_handled_work_disappears(planning, monkeypatch):
    import app.tasks.reviewer_summaries as task

    monkeypatch.setenv("MJL_REVIEWER_SUMMARY_ENABLED", "true")
    monkeypatch.setattr(task, "MAX_ITEMS", 1)
    pending = [pending_activity(planning) for _ in range(2)]
    assert task.dispatch_reviewer_summaries(planning["auth"], at(4)) == 1
    first = summaries(planning)[0]["text"]
    assert "1 demande(s) supplémentaire(s)" in first
    assert "/dashboard" in first
    assert task.dispatch_reviewer_summaries(planning["auth"], at(7)) == 1
    second = next(m["text"] for m in summaries(planning) if "07/12/2026" in m["text"])
    assert "Nouveau" in second
    assert sum(a["reference"] in first for a, _ in pending) == 1
    assert all(
        (a["reference"] in first) != (a["reference"] in second) for a, _ in pending
    )
    for activity, revision in pending:
        response = post(
            planning["supervisor"],
            f"/api/v1/activities/{activity['id']}/revisions/{revision['id']}/decisions/",
            {
                "expected_version": revision["activity_version"],
                "decision": "prevalidate",
            },
        )
        assert response.status_code == 201, response.text
    assert task.dispatch_reviewer_summaries(planning["auth"], at(8)) == 1
    latest = next(m for m in summaries(planning) if "08/12/2026" in m["text"])
    assert latest["recipient"] == "validator@example.test"
    assert "Nouveau" in latest["text"]


@pytest.mark.parametrize(
    "error,status", [(OSError, "failed"), (MailDeliveryUncertain, "uncertain")]
)
def test_unsuccessful_delivery_is_not_retried_same_day_and_remains_new(
    planning, monkeypatch, error, status
):
    monkeypatch.setenv("MJL_REVIEWER_SUMMARY_ENABLED", "true")
    activity, _ = pending_activity(planning)
    mail = planning["auth"].mail
    send = mail.send

    def unavailable(*args, **kwargs):
        raise error("Synthetic mail outage")

    monkeypatch.setattr(mail, "send", unavailable)
    assert dispatch_reviewer_summaries(planning["auth"], at(4)) == 1
    assert dispatch_reviewer_summaries(planning["auth"], at(4)) == 0
    with Session(planning["auth"].engine) as db:
        assert db.scalar(select(ReviewerSummaryDelivery.status)) == status
    monkeypatch.setattr(mail, "send", send)
    assert dispatch_reviewer_summaries(planning["auth"], at(7)) == 1
    assert activity["reference"] in summaries(planning)[0]["text"]
    assert "Nouveau" in summaries(planning)[0]["text"]


@pytest.mark.parametrize("state", ["closed", "transfer"])
def test_reversement_summary_obeys_current_processing_eligibility(
    planning, monkeypatch, state
):
    from tests.execution.test_reversement import confirmed_virement
    from tests.execution.test_reversement_requests import (
        submit_request,
        transfer_request,
    )

    monkeypatch.setenv("MJL_REVIEWER_SUMMARY_ENABLED", "true")
    activity, _, _, confirmation, _ = confirmed_virement(planning)
    version = confirmation["activity_version"]
    if state == "closed":
        closed = post(
            planning["agent"],
            f"/api/v1/activities/{activity['id']}/closure/",
            {"expected_version": version},
        )
        assert closed.status_code == 200, closed.text
        version = closed.json()["version"]
    path, request = submit_request(planning, activity, version)
    designate(planning, activity["project_id"])
    if state == "transfer":
        transfer_request(planning, activity)
    assert dispatch_reviewer_summaries(planning["auth"], at(4)) == 1
    text = summaries(planning)[0]["text"]
    if state == "closed":
        assert "Demande de reversement - 100 000 F CFA" in text
    else:
        assert "Demande de reversement" not in text
        assert "Demande de transfert" in text


def test_command_delivers_after_predecessor_upgrade_with_real_schema_guard(
    planning, monkeypatch
):
    import json
    import os
    import subprocess
    import sys
    from pathlib import Path

    from alembic import command
    from alembic.config import Config

    monkeypatch.setenv("MJL_REVIEWER_SUMMARY_ENABLED", "true")
    command.downgrade(Config("alembic.ini"), "0058_reversement_requests")
    command.upgrade(Config("alembic.ini"), "head")
    activity, _ = pending_activity(planning)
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
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "1"
    assert activity["reference"] in summaries(planning)[0]["text"]


@pytest.mark.parametrize("role", ["AGENT_VERIFICATEUR", "VALIDATEUR_DEFINITIF"])
def test_expense_correction_summary_excludes_its_execution_author(
    planning, monkeypatch, role
):
    from tests.execution.test_virement import approved_disbursement

    monkeypatch.setenv("MJL_REVIEWER_SUMMARY_ENABLED", "true")
    activity, source = approved_disbursement(planning, actor="agent2")
    path = f"/api/v1/activities/{activity['id']}"
    opened = post(
        planning["agent"],
        f"{path}/amendments/",
        {
            "expected_version": source["activity_version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "reason": "Corriger la dépense saisie.",
            "expense_changes": [
                {"task_id": activity["tasks"][0]["id"], "amount": "70000"}
            ],
        },
    )
    assert opened.status_code == 201, opened.text
    submitted = post(
        planning["agent"],
        f"{path}/submissions/",
        {"expected_version": opened.json()["version"]},
    )
    assert submitted.status_code == 201, submitted.text
    if role == "VALIDATEUR_DEFINITIF":
        revision = submitted.json()
        reviewed = post(
            planning["supervisor"],
            f"{path}/revisions/{revision['id']}/decisions/",
            {
                "expected_version": revision["activity_version"],
                "decision": "prevalidate",
            },
        )
        assert reviewed.status_code == 201, reviewed.text
    with Session(planning["auth"].engine) as db, db.begin():
        author = db.scalar(select(User).where(User.email == "agent2@example.test"))
        author.role = role
        if role == "AGENT_VERIFICATEUR":
            db.get(Project, activity["project_id"]).supervisor_id = author.id
            db.add(
                ProjectSupervisor(
                    context_id="MJL",
                    project_id=activity["project_id"],
                    supervisor_id=author.id,
                    assigned_at=planning["auth"].now(db),
                )
            )
        else:
            db.get(OwnershipContext, "MJL").validator_recipient_id = author.id
    assert dispatch_reviewer_summaries(planning["auth"], at(4)) == 0
    assert summaries(planning) == []


def test_nonpending_history_does_not_add_summary_queries(planning, monkeypatch):
    from sqlalchemy import event

    monkeypatch.setenv("MJL_REVIEWER_SUMMARY_ENABLED", "true")
    _, _, project, _, _ = create_activity(planning)
    designate(planning, project["id"])
    queries = []

    def observe(connection, cursor, statement, parameters, context, executemany):
        queries.append(statement)

    def empty_dispatch_query_count():
        queries.clear()
        event.listen(planning["auth"].engine, "before_cursor_execute", observe)
        try:
            assert dispatch_reviewer_summaries(planning["auth"], at(4)) == 0
            return len(queries)
        finally:
            event.remove(planning["auth"].engine, "before_cursor_execute", observe)

    before = empty_dispatch_query_count()
    _, _, other_project, _, _ = create_activity(planning)
    designate(planning, other_project["id"])
    assert empty_dispatch_query_count() <= before
    assert summaries(planning) == []


def test_already_attempted_recipient_does_not_rebuild_pending_queue(
    planning, monkeypatch
):
    from sqlalchemy import event

    monkeypatch.setenv("MJL_REVIEWER_SUMMARY_ENABLED", "true")
    pending_activity(planning)
    # Only the Supervisor has work. Disable the other recipient to isolate its
    # same-day fast path without replacing the actual query implementation.
    with Session(planning["auth"].engine) as db, db.begin():
        db.get(OwnershipContext, "MJL").validator_recipient_id = None
    assert dispatch_reviewer_summaries(planning["auth"], at(4)) == 1
    queries = []

    def observe(connection, cursor, statement, parameters, context, executemany):
        queries.append(statement)

    event.listen(planning["auth"].engine, "before_cursor_execute", observe)
    try:
        assert dispatch_reviewer_summaries(planning["auth"], at(4)) == 0
    finally:
        event.remove(planning["auth"].engine, "before_cursor_execute", observe)
    assert not any(
        "FROM pta_activity " in q or "FROM pta_activity\n" in q for q in queries
    )
    assert len(summaries(planning)) == 1
