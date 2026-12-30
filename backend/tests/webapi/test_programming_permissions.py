# ruff: noqa: F401, F811
from uuid import uuid4

from sqlalchemy import text

from tests.planning.test_planning import (
    admin,
    patch,
    plan,
    planning,
    post,
    put,
    references,
)


def grant(planning, name, action, effect="allow"):
    identifier = planning[name].get("/api/v1/auth/session").json()["user"]["id"]
    client = planning["admin"]
    path = f"/api/v1/access/users/{identifier}/permissions"
    current = client.get(path).json()
    result = patch(
        client,
        path,
        {
            "expected_version": current["version"],
            "role_version": current["role_version"],
            "exceptions": {**current["exceptions"], action: effect},
        },
    )
    assert result.status_code == 200, result.text
    return identifier


def test_review_stage_uses_action_and_preserves_real_actor_and_distinct_reviewers(
    planning,
):
    _, category, project = references(planning)
    created = post(
        planning["agent"],
        f"/api/v1/projects/{project['id']}/ptas/2027/activities/",
        {**plan(category, planned_end="2027-12-20"), "request_key": str(uuid4())},
    )
    assert created.status_code == 201, created.text
    activity = created.json()
    submitted = post(
        planning["agent"],
        f"/api/v1/activities/{activity['id']}/submissions/",
        {"expected_version": activity["version"]},
    )
    assert submitted.status_code == 201, submitted.text
    revision = submitted.json()
    path = f"/api/v1/activities/{activity['id']}/revisions/{revision['id']}/decisions/"
    grant(planning, "agent2", "planning.prevalidate")
    grant(planning, "agent2", "planning.approve")
    first = post(
        planning["agent2"],
        path,
        {"expected_version": revision["activity_version"], "decision": "prevalidate"},
    )
    assert first.status_code == 201, first.text
    assert first.json()["actor_role"] == "AGENT_SAISIE"
    same_actor = post(
        planning["agent2"],
        path,
        {"expected_version": first.json()["activity_version"], "decision": "approve"},
    )
    assert same_actor.status_code == 409
    grant(planning, "agent", "planning.approve")
    assert (
        post(
            planning["agent"],
            path,
            {
                "expected_version": first.json()["activity_version"],
                "decision": "approve",
            },
        ).status_code
        == 409
    )
    grant(planning, "supervisor", "planning.approve")
    last = post(
        planning["supervisor"],
        path,
        {"expected_version": first.json()["activity_version"], "decision": "approve"},
    )
    assert last.status_code == 201, last.text
    assert last.json()["actor_role"] == "AGENT_VERIFICATEUR"
    # Rolling back must not discard the newly valid actor/stage evidence.
    import pytest
    from alembic import command
    from alembic.config import Config

    with pytest.raises(
        RuntimeError, match="Cannot discard custom assignments or permission versions"
    ):
        command.downgrade(Config("alembic.ini"), "0062_permission_foundation")

    assert (
        planning["agent"].get(f"/api/v1/activities/{activity['id']}/").json()["state"]
        == "approved"
    )


def test_assignment_and_current_permissions_control_content_in_same_session(planning):
    _, category, project = references(planning)
    agent_id = grant(planning, "agent", "activity.assign")
    supervisor_id = grant(planning, "supervisor", "planning.edit")
    grant(planning, "supervisor", "planning.submit")
    created = post(
        planning["agent"],
        f"/api/v1/projects/{project['id']}/ptas/2027/activities/",
        {**plan(category, planned_end="2027-12-20"), "request_key": str(uuid4())},
    ).json()
    path = f"/api/v1/activities/{created['id']}"
    assert planning["supervisor"].get(path + "/").status_code == 404
    assert (
        post(
            planning["supervisor"],
            path + "/submissions/",
            {
                "expected_version": created["version"],
            },
        ).status_code
        == 404
    )
    choices = planning["agent"].get("/api/v1/assignment-agents/").json()
    assert supervisor_id in {row["id"] for row in choices["data"]}
    assigned = put(
        planning["agent"],
        path + "/assignments/",
        {
            "expected_version": created["version"],
            "agent_ids": [agent_id, supervisor_id],
        },
    )
    assert assigned.status_code == 200, assigned.text
    detail = planning["supervisor"].get(path + "/").json()
    assert {"edit", "submit"} <= set(detail["allowed_actions"])
    grant(planning, "supervisor", "planning.edit", "deny")
    current = planning["supervisor"].get(path + "/").json()
    assert "edit" not in current["allowed_actions"]
    assert "submit" in current["allowed_actions"]
    denied = patch(
        planning["supervisor"],
        path + "/",
        {
            **plan(category, planned_end="2027-12-20"),
            "expected_version": current["version"],
        },
    )
    assert denied.status_code == 403, denied.text
    choices = planning["agent"].get("/api/v1/assignment-agents/").json()
    assert supervisor_id in {row["id"] for row in choices["data"]}
    submitted = post(
        planning["supervisor"],
        path + "/submissions/",
        {
            "expected_version": current["version"],
        },
    )
    assert submitted.status_code == 201, submitted.text
    assert (
        "planning.edit"
        not in planning["supervisor"]
        .get("/api/v1/auth/session")
        .json()["user"]["permissions"]
    )
    own_review = post(
        planning["supervisor"],
        path + f"/revisions/{submitted.json()['id']}/decisions/",
        {
            "expected_version": submitted.json()["activity_version"],
            "decision": "prevalidate",
        },
    )
    assert own_review.status_code == 409


def test_cross_profile_reviewer_notifications_follow_current_actions(planning):
    from app.tasks.reviewer_summaries import dispatch_reviewer_summaries
    from tests.tasks.test_reviewer_summary_workflows import at, summaries

    _, category, project = references(planning)
    reviewer_id = grant(planning, "agent2", "planning.prevalidate")
    validator = planning["validator"]
    options = validator.get("/api/v1/projects/reviewer-options/").json()
    assert reviewer_id in {
        row["id"] for row in options["supervisors"] if row["eligible"]
    }
    saved = put(
        validator,
        f"/api/v1/projects/{project['id']}/reviewer-settings/",
        {
            "supervisor_id": reviewer_id,
            "validator_recipient_id": None,
            "expected_project_version": project["version"],
            "expected_reviewer_version": options["reviewer_version"],
        },
    )
    assert saved.status_code == 200, saved.text
    created = post(
        planning["agent"],
        f"/api/v1/projects/{project['id']}/ptas/2027/activities/",
        {
            **plan(category, planned_end="2027-12-20"),
            "request_key": str(uuid4()),
        },
    ).json()
    submitted = post(
        planning["agent"],
        f"/api/v1/activities/{created['id']}/submissions/",
        {
            "expected_version": created["version"],
        },
    )
    assert submitted.status_code == 201, submitted.text
    inbox = planning["agent2"].get("/api/v1/notifications/").json()
    assert any(
        row["kind"] == "activity_review" and row["activity_id"] == created["id"]
        for row in inbox["data"]
    )
    assert dispatch_reviewer_summaries(planning["auth"], at(4)) == 1
    assert len(summaries(planning)) == 1
    grant(planning, "agent2", "planning.prevalidate", "deny")
    assert planning["agent2"].get("/api/v1/notifications/").json()["count"] == 0
    assert dispatch_reviewer_summaries(planning["auth"], at(7)) == 0
    assert len(summaries(planning)) == 1


def test_assignment_mail_rechecks_admission_before_each_delivery(planning, monkeypatch):
    _, _, project = references(planning)
    first = planning["agent"].get("/api/v1/auth/session").json()["user"]
    second = planning["agent2"].get("/api/v1/auth/session").json()["user"]
    sent = []
    auth = planning["auth"]
    original = auth.send_mail

    def send(recipient, kind, **context):
        if kind == "activity_assignment":
            sent.append(recipient)
            with auth.engine.begin() as db:
                db.execute(
                    text("UPDATE auth_user SET application_access=false WHERE id=:id"),
                    {
                        "id": second["id"]
                        if recipient == first["email"]
                        else first["id"]
                    },
                )
        return original(recipient, kind, **context)

    monkeypatch.setattr(auth, "send_mail", send)
    result = post(
        planning["supervisor"],
        f"/api/v1/projects/{project['id']}/ptas/2027/activities/",
        {
            "name": "Responsabilités terrain",
            "request_key": str(uuid4()),
            "agent_ids": [first["id"], second["id"]],
        },
    )
    assert result.status_code == 201, result.text
    assert len(sent) == 1
    assert sent[0] in {first["email"], second["email"]}
