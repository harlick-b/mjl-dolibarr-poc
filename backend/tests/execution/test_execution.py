# ruff: noqa: F401, F811, E501
from datetime import UTC, datetime, timedelta
from urllib.parse import urlsplit
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, select, text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session, SessionTransaction

from app.auth.models import Audit
from app.planning.core.models import Activity, Operation
from tests.auth.test_access import headers
from tests.planning.test_amendments import cancel_amendment, open_amendment
from tests.planning.test_planning import (  # noqa: F401
    admin,
    ordered_advisory_race,
    patch,
    plan,
    planning,
    post,
    put,
    references,
)
from tests.planning.test_transfers import shifted_transfer_tasks


def execution_path(activity, operation):
    return f"/api/v1/activities/{activity['id']}/tasks/{operation['id']}/execution/"


def approved_execution_activity(
    clients,
    *,
    planned_start=None,
    planned_end=None,
    allocations=None,
    weights=None,
    assigned_agents=("agent", "agent2"),
    with_subtasks=False,
):
    _partner, operation_type, project = references(clients)
    today = datetime.now(ZoneInfo("Africa/Porto-Novo")).date()
    if today.year != 2027:
        created_pta = post(
            clients["supervisor"],
            f"/api/v1/projects/{project['id']}/ptas/",
            {"year": today.year, "name": f"PTA {today.year}"},
        )
        assert created_pta.status_code == 201, created_pta.text
    plan_changes = {
        "planned_start": planned_start or today.isoformat(),
        "planned_end": planned_end or (today + timedelta(days=90)).isoformat(),
    }
    if allocations is not None:
        plan_changes.update(
            {
                "allocation": str(sum(allocations)),
                "tasks": [
                    {
                        "type_id": operation_type["id"],
                        "name": f"Opération {position}",
                        "allocation": str(amount),
                        **(
                            {"weight": weights[position - 1]}
                            if weights is not None
                            else {}
                        ),
                    }
                    for position, amount in enumerate(allocations, 1)
                ],
            }
        )
    agent_ids = [
        clients[name].get("/api/v1/auth/session").json()["user"]["id"]
        for name in assigned_agents
    ]
    body = plan(operation_type, **plan_changes)
    if with_subtasks:
        task = body["tasks"][0]
        task["subtasks"] = [
            {
                "name": "Dépense détaillée",
                "description": "",
                "allocation": task["allocation"],
                "weight": "100",
                "planned_start": task["planned_start"],
                "planned_end": task["planned_end"],
            }
        ]
    created_response = post(
        clients["agent"],
        f"/api/v1/projects/{project['id']}/ptas/{today.year}/activities/",
        {
            **body,
            "request_key": str(uuid4()),
        },
    )
    assert created_response.status_code == 201, created_response.text
    created = created_response.json()
    revision = post(
        clients["agent"],
        f"/api/v1/activities/{created['id']}/submissions/",
        {"expected_version": created["version"]},
    )
    assert revision.status_code == 201, revision.text
    revision = revision.json()
    assigned = put(
        clients["validator"],
        f"/api/v1/activities/{created['id']}/assignments/",
        {
            "expected_version": revision["activity_version"],
            "agent_ids": agent_ids,
        },
    )
    assert assigned.status_code == 200, assigned.text
    prevalidated = post(
        clients["supervisor"],
        f"/api/v1/activities/{created['id']}/revisions/{revision['id']}/decisions/",
        {"expected_version": assigned.json()["version"], "decision": "prevalidate"},
    )
    assert prevalidated.status_code == 201, prevalidated.text
    prevalidated = prevalidated.json()
    approved = post(
        clients["validator"],
        f"/api/v1/activities/{created['id']}/revisions/{revision['id']}/decisions/",
        {"expected_version": prevalidated["activity_version"], "decision": "approve"},
    )
    assert approved.status_code == 201, approved.text
    return clients["agent"].get(f"/api/v1/activities/{created['id']}/").json()


def test_first_operation_submission_records_start_and_result_with_history(planning):
    activity = approved_execution_activity(planning)
    operation = activity["tasks"][0]

    recorded = patch(
        planning["agent"],
        execution_path(activity, operation),
        {
            "action": "record",
            "expected_version": activity["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "progress": "100",
            "actual_spent": "100000",
            "execution_completed": True,
            "execution_observation": "Opération terminée.",
        },
    )
    assert recorded.status_code == 200, recorded.text
    recorded_operation = recorded.json()["tasks"][0]
    assert recorded_operation["execution_started_at"] is not None
    assert recorded_operation["actual_spent"] == "100000"
    assert recorded_operation["execution_completed"] is True

    rejected = patch(
        planning["agent"],
        execution_path(activity, operation),
        {
            "action": "record",
            "expected_version": recorded.json()["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "progress": "50",
            "actual_spent": None,
            "execution_completed": False,
            "execution_observation": "Progression initiale enregistrée.",
        },
    )
    assert rejected.status_code == 422

    corrected = patch(
        planning["agent2"],
        execution_path(activity, operation),
        {
            "action": "record",
            "expected_version": recorded.json()["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "progress": "50",
            "actual_spent": None,
            "execution_completed": False,
            "execution_observation": "Progression initiale enregistrée.",
            "correction_reason": "Le montant et la fin ont été saisis trop tôt.",
        },
    )
    assert corrected.status_code == 200, corrected.text
    corrected_operation = corrected.json()["tasks"][0]
    assert corrected_operation["actual_spent"] is None
    assert corrected_operation["execution_completed"] is False
    assert corrected_operation["execution_started_at"] is not None
    assert (
        post(
            planning["agent"],
            f"/api/v1/activities/{activity['id']}/withdrawals/",
            {
                "expected_version": corrected.json()["version"],
                "expected_approved_revision_id": activity["approved_revision_id"],
                "reason": "Le démarrage conservé bloque ce retrait.",
            },
        ).status_code
        == 409
    )

    history = planning["supervisor"].get(
        f"/api/v1/activities/{activity['id']}/execution/history/",
        params={"limit": 1},
    )
    assert history.status_code == 200, history.text
    first_page = history.json()
    assert first_page["count"] == 2
    assert [row["action"] for row in first_page["data"]] == [
        "operation.execution_recorded"
    ]
    assert first_page["previous"] is None
    assert urlsplit(first_page["next"]).path.endswith("/execution/history/")

    second_response = planning["supervisor"].get(first_page["next"])
    assert second_response.status_code == 200, second_response.text
    second_page = second_response.json()
    assert [row["action"] for row in second_page["data"]] == [
        "operation.execution_corrected"
    ]
    assert second_page["next"] is None
    assert urlsplit(second_page["previous"]).path.endswith("/execution/history/")
    assert second_page["data"][0]["correction_reason"] == (
        "Le montant et la fin ont été saisis trop tôt."
    )

    previous_response = planning["supervisor"].get(second_page["previous"])
    assert previous_response.status_code == 200, previous_response.text
    assert [row["action"] for row in previous_response.json()["data"]] == [
        "operation.execution_recorded"
    ]
    with Session(planning["auth"].engine) as db:
        audits = list(
            db.scalars(
                select(Audit).where(
                    Audit.target == operation["id"],
                    Audit.action.like("operation.execution_%"),
                )
            )
        )
        assert len(audits) == 2


def test_explicit_start_action_is_not_available(planning):
    activity = approved_execution_activity(planning)
    operation = activity["tasks"][0]
    response = patch(
        planning["agent"],
        execution_path(activity, operation),
        {
            "action": "start",
            "expected_version": activity["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
        },
    )
    assert response.status_code == 422


def test_empty_first_operation_submission_does_not_record_a_start(planning):
    activity = approved_execution_activity(planning)
    operation = activity["tasks"][0]
    response = patch(
        planning["agent"],
        execution_path(activity, operation),
        {
            "action": "record",
            "expected_version": activity["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "actual_spent": None,
            "progress": "0",
            "execution_completed": False,
            "execution_observation": "",
        },
    )
    assert response.status_code == 422
    assert response.json()["code"] == "execution_progress_required"

    refreshed = planning["agent"].get(f"/api/v1/activities/{activity['id']}/execution")
    assert refreshed.status_code == 200, refreshed.text
    assert refreshed.json()["tasks"][0]["execution_started_at"] is None


def test_execution_is_role_date_revision_and_workflow_guarded(planning):
    activity = approved_execution_activity(planning)
    operation = activity["tasks"][0]
    body = {
        "action": "record",
        "actual_spent": None,
        "progress": "0",
        "execution_completed": False,
        "execution_observation": "Progression initiale enregistrée.",
        "expected_version": activity["version"],
        "expected_approved_revision_id": activity["approved_revision_id"],
    }
    original_clock = planning["auth"].clock
    planned_start = datetime.fromisoformat(activity["planned_start"]).replace(
        tzinfo=UTC
    )
    planning["auth"].clock = lambda: planned_start - timedelta(days=1)
    assert (
        patch(planning["agent"], execution_path(activity, operation), body).status_code
        == 409
    )
    planning["auth"].clock = original_clock
    eligible = (
        planning["agent"].get(f"/api/v1/activities/{activity['id']}/execution").json()
    )
    assert eligible["mutation_unavailable_reason"] is None
    assert (
        patch(
            planning["supervisor"], execution_path(activity, operation), body
        ).status_code
        == 403
    )
    assert (
        patch(
            planning["validator"], execution_path(activity, operation), body
        ).status_code
        == 403
    )
    assert (
        patch(planning["admin"], execution_path(activity, operation), body).status_code
        == 403
    )
    stale = patch(
        planning["agent"],
        execution_path(activity, operation),
        {
            **body,
            "expected_approved_revision_id": "00000000-0000-4000-8000-000000000000",
        },
    )
    assert stale.status_code == 409

    today = datetime.now(ZoneInfo("Africa/Porto-Novo")).date()
    after_end = approved_execution_activity(
        planning,
        planned_start=(today - timedelta(days=2)).isoformat(),
        planned_end=(today - timedelta(days=1)).isoformat(),
    )
    after_end_operation = after_end["tasks"][0]
    accepted = patch(
        planning["agent"],
        execution_path(after_end, after_end_operation),
        {
            "action": "record",
            "actual_spent": None,
            "progress": "0",
            "execution_completed": False,
            "execution_observation": "Progression initiale enregistrée.",
            "expected_version": after_end["version"],
            "expected_approved_revision_id": after_end["approved_revision_id"],
        },
    )
    assert accepted.status_code == 200, accepted.text


def test_execution_reads_are_scoped_paginated_and_read_only_for_reviewers(planning):
    activity = approved_execution_activity(planning)
    detail = planning["supervisor"].get(
        f"/api/v1/activities/{activity['id']}/execution/"
    )
    assert detail.status_code == 200, detail.text
    assert detail.json()["task_count"] == 2
    assert detail.json()["tasks"][0]["allowed_actions"] == []
    assert detail.json()["mutation_unavailable_reason"] == "reviewer_read_only"
    assert detail.json()["project_name"] == activity["project_name"]
    assert detail.json()["partner_name"] == activity["partner_name"]
    assert detail.json()["pta_name"] == activity["pta_name"]
    assert detail.json()["description"] == activity["description"]
    assert "approved_revision_number" not in detail.json()
    assert detail.json()["agents"] == [
        row["full_name"] or row["email"] for row in activity["agents"]
    ]
    listing = planning["validator"].get(
        f"/api/v1/ptas/{activity['pta_id']}/execution/?limit=1"
    )
    assert listing.status_code == 200, listing.text
    assert listing.json()["object"] == "list"
    assert listing.json()["count"] == 1
    assert listing.json()["data"][0]["id"] == activity["id"]
    assert "approved_revision_number" not in listing.json()["data"][0]
    assert listing.json()["data"][0]["project_name"] == "Projet test"
    agent = planning["agent"].get("/api/v1/auth/session").json()["user"]
    assigned = planning["supervisor"].put(
        f"/api/v1/activities/{activity['id']}/assignments/",
        headers=headers(planning["supervisor"]),
        json={"expected_version": activity["version"], "agent_ids": [agent["id"]]},
    )
    assert assigned.status_code == 200, assigned.text
    endpoint = f"/api/v1/ptas/{activity['pta_id']}/execution/"
    assert planning["validator"].get(endpoint).json()["data"][0]["agents"] == [
        agent["full_name"] or "Agent"
    ]
    assert (
        planning["validator"].get(endpoint, params={"state": "ongoing"}).json()["count"]
        == 1
    )
    assert (
        planning["validator"]
        .get(
            endpoint,
            params={
                "from": activity["planned_end"],
                "to": activity["planned_end"],
            },
        )
        .json()["count"]
        == 1
    )
    outside_period = (
        datetime.fromisoformat(activity["planned_end"]).date() + timedelta(days=1)
    ).isoformat()
    assert (
        planning["validator"]
        .get(
            endpoint,
            params={"from": outside_period, "to": outside_period},
        )
        .json()["count"]
        == 0
    )
    amendment = open_amendment(planning, assigned.json())
    candidate_date = (
        datetime.fromisoformat(activity["planned_start"]).date() + timedelta(days=1)
    ).isoformat()
    moved_candidate = patch(
        planning["agent"],
        f"/api/v1/activities/{activity['id']}",
        {
            "expected_version": amendment["version"],
            "name": amendment["name"],
            "description": amendment["description"],
            "planned_start": candidate_date,
            "planned_end": candidate_date,
            "allocation": amendment["allocation"],
            "tasks": [
                {
                    "id": row["id"],
                    "type_id": row["type_id"],
                    "name": row["name"],
                    "allocation": row["allocation"],
                }
                for row in amendment["tasks"]
            ],
        },
    )
    assert moved_candidate.status_code == 200, moved_candidate.text
    assert (
        planning["validator"]
        .get(
            endpoint,
            params={
                "from": activity["planned_start"],
                "to": activity["planned_start"],
            },
        )
        .json()["count"]
        == 1
    )
    assert (
        planning["validator"]
        .get(endpoint, params={"from": outside_period, "to": outside_period})
        .json()["count"]
        == 0
    )
    agent_options = f"/api/v1/ptas/{activity['pta_id']}/execution/agents/"
    assert planning["validator"].get(
        agent_options, params={"q": agent["full_name"] or agent["email"]}
    ).json()["data"] == [
        {"id": agent["id"], "label": agent["full_name"] or agent["email"]}
    ]
    assert (
        planning["validator"]
        .get(agent_options, params={"q": "personne absente"})
        .json()["data"]
        == []
    )
    assert planning["validator"].get(
        agent_options, params={"selected": agent["id"]}
    ).json()["data"] == [
        {"id": agent["id"], "label": agent["full_name"] or agent["email"]}
    ]
    removed = planning["supervisor"].put(
        f"/api/v1/activities/{activity['id']}/assignments/",
        headers=headers(planning["supervisor"]),
        json={"expected_version": assigned.json()["version"], "agent_ids": []},
    )
    assert removed.status_code == 422, removed.text
    assert planning["validator"].get(endpoint).json()["data"][0]["agents"] == [
        agent["full_name"] or "Agent"
    ]
    assert (
        planning["admin"]
        .get(f"/api/v1/activities/{activity['id']}/execution")
        .status_code
        == 403
    )
    assert (
        planning["agent"]
        .get("/api/v1/activities/00000000-0000-4000-8000-000000000000/execution")
        .status_code
        == 404
    )


def test_execution_mutation_rejects_parent_state_and_request_forgery(planning):
    activity = approved_execution_activity(planning)
    operation = activity["tasks"][0]
    body = {
        "action": "record",
        "actual_spent": None,
        "progress": "0",
        "execution_completed": False,
        "execution_observation": "Progression initiale enregistrée.",
        "expected_version": activity["version"],
        "expected_approved_revision_id": activity["approved_revision_id"],
    }
    other = approved_execution_activity(planning)
    assert (
        patch(
            planning["agent"],
            execution_path(activity, other["tasks"][0]),
            body,
        ).status_code
        == 404
    )
    assert (
        planning["agent"]
        .patch(execution_path(activity, operation), json=body)
        .status_code
        == 403
    )
    _partner, operation_type, project = references(planning)
    year = 2027  # references() creates this PTA explicitly.
    unapproved = post(
        planning["agent"],
        f"/api/v1/projects/{project['id']}/ptas/{year}/activities/",
        {
            **plan(
                operation_type,
                planned_start=f"{year}-01-01",
                planned_end=f"{year}-12-31",
            ),
            "request_key": str(uuid4()),
        },
    ).json()
    assert (
        patch(
            planning["agent"],
            execution_path(unapproved, unapproved["tasks"][0]),
            {
                **body,
                "expected_version": unapproved["version"],
                "expected_approved_revision_id": str(uuid4()),
            },
        ).status_code
        == 409
    )
    agent2_session = planning["agent2"].get("/api/v1/auth/session").json()
    agent2_id = agent2_session["user"]["id"]
    with planning["auth"].engine.begin() as db:
        db.execute(
            text("UPDATE auth_context SET state='revoked' WHERE user_id=:id"),
            {"id": agent2_id},
        )
    assert (
        planning["agent2"]
        .patch(
            execution_path(activity, operation),
            headers={
                "Origin": "http://localhost",
                "X-CSRF-Token": agent2_session["csrf"],
            },
            json=body,
        )
        .status_code
        == 401
    )

    # Separate the synthetic authentication burst from the next workflow case.
    previous_clock = planning["auth"].clock
    planning["auth"].clock = lambda: (
        (previous_clock() if previous_clock else datetime.now(UTC))
        + timedelta(seconds=61)
    )
    withdrawn = approved_execution_activity(planning, assigned_agents=("agent",))
    request = post(
        planning["agent"],
        f"/api/v1/activities/{withdrawn['id']}/withdrawals/",
        {
            "expected_version": withdrawn["version"],
            "expected_approved_revision_id": withdrawn["approved_revision_id"],
            "reason": "Retrait synthétique avant réalisation.",
        },
    ).json()
    prevalidated = post(
        planning["supervisor"],
        f"/api/v1/activities/{withdrawn['id']}/revisions/{request['id']}/decisions/",
        {"expected_version": request["activity_version"], "decision": "prevalidate"},
    ).json()
    assert (
        post(
            planning["validator"],
            f"/api/v1/activities/{withdrawn['id']}/revisions/{request['id']}/decisions/",
            {
                "expected_version": prevalidated["activity_version"],
                "decision": "approve",
            },
        ).status_code
        == 201
    )
    withdrawn = planning["agent"].get(f"/api/v1/activities/{withdrawn['id']}/").json()
    assert (
        patch(
            planning["agent"],
            execution_path(withdrawn, withdrawn["tasks"][0]),
            {
                **body,
                "expected_version": withdrawn["version"],
                "expected_approved_revision_id": withdrawn["approved_revision_id"],
            },
        ).status_code
        == 403
    )

    # Reuse the untouched approved Activity for the closed-Project case.
    inactive = activity
    with planning["auth"].engine.begin() as db:
        db.execute(
            text("UPDATE pta_project SET state='closed' WHERE id=:id"),
            {"id": inactive["project_id"]},
        )
    assert (
        patch(
            planning["agent"],
            execution_path(inactive, inactive["tasks"][0]),
            {
                **body,
                "expected_version": inactive["version"],
                "expected_approved_revision_id": inactive["approved_revision_id"],
            },
        ).status_code
        == 409
    )


def test_zero_overspend_and_optional_observation_rules(planning):
    activity = approved_execution_activity(planning)
    operation = activity["tasks"][0]
    zero = patch(
        planning["agent"],
        execution_path(activity, operation),
        {
            "action": "record",
            "expected_version": activity["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "actual_spent": "0",
            "progress": "100",
            "execution_completed": True,
            "execution_observation": "",
        },
    )
    assert zero.status_code == 200, zero.text
    assert zero.json()["tasks"][0]["actual_spent"] == "0"
    assert zero.json()["tasks"][0]["variance"] == "-100000"
    overflow = patch(
        planning["agent"],
        execution_path(activity, activity["tasks"][1]),
        {
            "action": "record",
            "expected_version": zero.json()["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "actual_spent": "9223372036854775808",
            "progress": "0",
            "execution_completed": False,
            "execution_observation": "",
        },
    )
    assert overflow.status_code == 422
    overspent = patch(
        planning["agent"],
        execution_path(activity, activity["tasks"][1]),
        {
            "action": "record",
            "expected_version": zero.json()["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "actual_spent": "350000",
            "progress": "100",
            "execution_completed": True,
            "execution_observation": "Dépassement justifié.",
        },
    )
    assert overspent.status_code == 200, overspent.text
    assert overspent.json()["balance"] == "-50000"


def test_blank_initial_reason_and_bounded_unicode_observation_are_accepted(planning):
    activity = approved_execution_activity(planning)
    operation = activity["tasks"][0]
    response = patch(
        planning["agent"],
        execution_path(activity, operation),
        {
            "action": "record",
            "expected_version": activity["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "actual_spent": "100000",
            "progress": "100",
            "execution_completed": True,
            "execution_observation": "🙂" * 4000,
            "correction_reason": "   ",
        },
    )
    assert response.status_code == 200, response.text


def test_started_activity_blocks_withdrawal_and_operation_removal(planning):
    activity = approved_execution_activity(planning)
    operation = activity["tasks"][0]
    started = patch(
        planning["agent"],
        execution_path(activity, operation),
        {
            "action": "record",
            "actual_spent": None,
            "progress": "0",
            "execution_completed": False,
            "execution_observation": "Progression initiale enregistrée.",
            "expected_version": activity["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
        },
    ).json()
    withdrawal = post(
        planning["agent2"],
        f"/api/v1/activities/{activity['id']}/withdrawals/",
        {
            "expected_version": started["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "reason": "Retrait impossible après démarrage.",
        },
    )
    assert withdrawal.status_code == 409
    amendment = open_amendment(planning, started)
    remaining = amendment["tasks"][1]
    removal = patch(
        planning["agent"],
        f"/api/v1/activities/{activity['id']}",
        {
            "expected_version": amendment["version"],
            "name": amendment["name"],
            "description": amendment["description"],
            "planned_start": amendment["planned_start"],
            "planned_end": amendment["planned_end"],
            "allocation": remaining["allocation"],
            "tasks": [
                {
                    "id": remaining["id"],
                    "type_id": remaining["type_id"],
                    "name": remaining["name"],
                    "allocation": remaining["allocation"],
                }
            ],
        },
    )
    assert removal.status_code == 409


def test_started_activity_can_request_transfer_without_changing_started_dates(planning):
    activity = approved_execution_activity(planning)
    started = patch(
        planning["agent"],
        execution_path(activity, activity["tasks"][0]),
        {
            "action": "record",
            "actual_spent": None,
            "progress": "0",
            "execution_completed": False,
            "execution_observation": "Progression initiale enregistrée.",
            "expected_version": activity["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
        },
    ).json()
    target_year = int(activity["placement_year"]) + 1
    target_end = f"{target_year}-06-30"
    pta_path = f"/api/v1/projects/{activity['project_id']}/ptas/"
    destination = planning["supervisor"].get(f"{pta_path}{target_year}/").json()["pta"]
    if destination is None:
        created = post(
            planning["supervisor"],
            pta_path,
            {"year": target_year, "name": f"PTA {target_year}"},
        )
        assert created.status_code == 201, created.text
        destination = created.json()
    tasks = [
        {
            "id": task["id"],
            "planned_start": (
                task["planned_start"] if index == 0 else f"{target_year}-01-01"
            ),
            "planned_end": target_end,
            "subtasks": [],
        }
        for index, task in enumerate(activity["tasks"])
    ]
    transfer = post(
        planning["agent2"],
        f"/api/v1/activities/{activity['id']}/transfers/",
        {
            "expected_version": started["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "reason": "Reporter le travail restant.",
            "target_pta_id": destination["id"],
            "planned_start": activity["planned_start"],
            "planned_end": target_end,
            "tasks": tasks,
        },
    )
    assert transfer.status_code == 201, transfer.text
    assert transfer.json()["snapshot"]["planned_start"] == activity["planned_start"]


def test_amendment_draft_allows_execution_and_submission_pauses(planning):
    activity = approved_execution_activity(planning)
    operation = activity["tasks"][0]
    started = patch(
        planning["agent"],
        execution_path(activity, operation),
        {
            "action": "record",
            "actual_spent": None,
            "progress": "25",
            "execution_completed": False,
            "execution_observation": "Progression initiale enregistrée.",
            "expected_version": activity["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
        },
    ).json()
    amended = open_amendment(planning, started)
    edited = patch(
        planning["agent"],
        f"/api/v1/activities/{activity['id']}",
        plan(
            {"id": amended["tasks"][0]["type_id"]},
            name=amended["name"],
            description="Modification précise préparée par l’Agent.",
            planned_start=amended["planned_start"],
            planned_end=amended["planned_end"],
            allocation=amended["allocation"],
            tasks=amended["tasks"],
            expected_version=amended["version"],
        ),
    )
    assert edited.status_code == 200, edited.text
    amended = edited.json()
    drafting = (
        planning["agent"].get(f"/api/v1/activities/{activity['id']}/execution").json()
    )
    assert drafting["execution_paused"] is False
    assert drafting["pause_reason"] is None
    assert drafting["tasks"][0]["execution_started_at"] is not None
    recorded = patch(
        planning["agent"],
        execution_path(activity, operation),
        {
            "action": "record",
            "expected_version": amended["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "actual_spent": "100000",
            "progress": "100",
            "execution_completed": True,
            "execution_observation": "Terminé.",
            "correction_reason": "Progression finalisée pendant la préparation.",
        },
    )
    assert recorded.status_code == 200, recorded.text
    drafting = planning["agent"].get(f"/api/v1/activities/{activity['id']}/execution")
    assert drafting.json()["disbursement_can_submit"] is False
    submitted = post(
        planning["agent"],
        f"/api/v1/activities/{activity['id']}/submissions/",
        {
            "expected_version": recorded.json()["version"],
        },
    )
    assert submitted.status_code == 201, submitted.text
    paused = (
        planning["agent"].get(f"/api/v1/activities/{activity['id']}/execution").json()
    )
    assert paused["execution_paused"] is True
    assert paused["pause_reason"] == "amendment_pending"


@pytest.mark.parametrize("candidate_dates", ["future", "blank"])
def test_amendment_draft_uses_approved_dates_and_hierarchy_for_execution(
    planning, candidate_dates
):
    activity = approved_execution_activity(planning)
    operation = activity["tasks"][0]
    amended = open_amendment(planning, activity)
    tomorrow = datetime.now(ZoneInfo("Africa/Porto-Novo")).date() + timedelta(days=1)
    candidate_start = tomorrow.isoformat() if candidate_dates == "future" else None
    candidate_end = (
        (tomorrow + timedelta(days=30)).isoformat()
        if candidate_dates == "future"
        else None
    )
    edited = patch(
        planning["agent"],
        f"/api/v1/activities/{activity['id']}",
        plan(
            {"id": amended["tasks"][0]["type_id"]},
            name=amended["name"],
            description=amended["description"],
            planned_start=candidate_start,
            planned_end=candidate_end,
            allocation=amended["allocation"],
            tasks=[
                {**task, "planned_start": candidate_start, "planned_end": candidate_end}
                for task in amended["tasks"]
            ]
            + [
                {
                    "type_id": amended["tasks"][0]["type_id"],
                    "name": "Tâche proposée",
                    "allocation": "0",
                    "weight": "0",
                }
            ],
            expected_version=amended["version"],
        ),
    )
    assert edited.status_code == 200, edited.text
    draft = edited.json()
    execution = planning["agent"].get(f"/api/v1/activities/{activity['id']}/execution")
    assert execution.status_code == 200, execution.text
    assert execution.json()["execution_paused"] is False
    recorded = patch(
        planning["agent"],
        execution_path(activity, operation),
        {
            "action": "record",
            "expected_version": draft["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "actual_spent": None,
            "progress": "25",
            "execution_completed": False,
            "execution_observation": "Poursuite pendant la préparation.",
        },
    )
    assert recorded.status_code == 200, recorded.text


@pytest.mark.parametrize("future_start", [False, True])
def test_approved_budget_amendment_preserves_execution_and_recording_basis(
    planning, future_start
):
    today = datetime.now(ZoneInfo("Africa/Porto-Novo")).date()
    tomorrow = today + timedelta(days=1)
    if future_start and tomorrow.year != today.year:
        pytest.skip("No future same-year amendment date exists on December 31")
    activity = approved_execution_activity(planning)
    operation = activity["tasks"][0]
    recorded = patch(
        planning["agent"],
        execution_path(activity, operation),
        {
            "action": "record",
            "expected_version": activity["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "actual_spent": "110000",
            "progress": "100",
            "execution_completed": True,
            "execution_observation": "Dépassement initial justifié.",
        },
    ).json()
    opened = open_amendment(planning, recorded)
    operations = [
        {
            "id": row["id"],
            "type_id": row["type_id"],
            "name": row["name"],
            "allocation": "120000"
            if row["id"] == operation["id"]
            else row["allocation"],
            "weight": row["weight"],
            "planned_start": tomorrow.isoformat()
            if future_start
            else row["planned_start"],
            "planned_end": row["planned_end"],
        }
        for row in opened["tasks"]
    ]
    changed = patch(
        planning["agent2"],
        f"/api/v1/activities/{activity['id']}",
        {
            "expected_version": opened["version"],
            "name": opened["name"],
            "description": opened["description"],
            "planned_start": tomorrow.isoformat()
            if future_start
            else opened["planned_start"],
            "planned_end": opened["planned_end"],
            "allocation": "320000",
            "tasks": operations,
        },
    ).json()
    revision = post(
        planning["agent2"],
        f"/api/v1/activities/{activity['id']}/submissions/",
        {"expected_version": changed["version"]},
    ).json()
    prevalidated = post(
        planning["supervisor"],
        f"/api/v1/activities/{activity['id']}/revisions/{revision['id']}/decisions/",
        {"expected_version": revision["activity_version"], "decision": "prevalidate"},
    ).json()
    approved = post(
        planning["validator"],
        f"/api/v1/activities/{activity['id']}/revisions/{revision['id']}/decisions/",
        {"expected_version": prevalidated["activity_version"], "decision": "approve"},
    )
    assert approved.status_code == 201, approved.text
    execution = (
        planning["supervisor"]
        .get(f"/api/v1/activities/{activity['id']}/execution")
        .json()
    )
    assert execution["tasks"][0]["actual_spent"] == "110000"
    assert execution["tasks"][0]["execution_completed"] is True
    assert execution["tasks"][0]["execution_observation"] == (
        "Dépassement initial justifié."
    )
    assert execution["tasks"][0]["approved_allocation"] == "120000"
    from tests.execution.test_funding import authorize

    assert execution["pause_reason"] == "funding_required"
    authorize(planning, activity)
    agent_execution = (
        planning["agent"].get(f"/api/v1/activities/{activity['id']}/execution").json()
    )
    assert agent_execution["tasks"][0]["allowed_actions"] == ["record"]
    assert agent_execution["tasks"][1]["allowed_actions"] == (
        [] if future_start else ["record"]
    )
    history = (
        planning["validator"]
        .get(f"/api/v1/activities/{activity['id']}/execution/history/")
        .json()["data"]
    )
    recorded_event = next(
        row for row in history if row["action"] == "operation.execution_recorded"
    )
    assert recorded_event["approved_revision_id"] == activity["approved_revision_id"]
    assert recorded_event["approved_allocation"] == "100000"


def test_execution_audit_failure_rolls_back_operation_and_activity(
    planning, monkeypatch
):
    activity = approved_execution_activity(planning)
    operation = activity["tasks"][0]
    original = planning["auth"].business_audit

    def fail_execution(db, action, actor, target, business):
        if action == "operation.execution_recorded":
            raise RuntimeError("synthetic audit failure")
        return original(db, action, actor, target, business)

    monkeypatch.setattr(planning["auth"], "business_audit", fail_execution)
    with pytest.raises(RuntimeError, match="synthetic audit failure"):
        patch(
            planning["agent"],
            execution_path(activity, operation),
            {
                "action": "record",
                "actual_spent": None,
                "progress": "0",
                "execution_completed": False,
                "execution_observation": "Progression initiale enregistrée.",
                "expected_version": activity["version"],
                "expected_approved_revision_id": activity["approved_revision_id"],
            },
        )
    with Session(planning["auth"].engine) as db:
        persisted_operation = db.get(Operation, operation["id"])
        persisted_activity = db.get(Activity, activity["id"])
        assert persisted_operation.execution_started_at is None
        assert persisted_activity.version == activity["version"]
        assert not db.scalar(
            select(Audit.id).where(
                Audit.target == operation["id"],
                Audit.action == "operation.execution_recorded",
            )
        )


@pytest.mark.parametrize("failure", ["constraint", "commit"])
def test_execution_constraint_or_commit_failure_rolls_back(
    planning, monkeypatch, failure
):
    activity = approved_execution_activity(planning)
    operation = activity["tasks"][0]
    original_audit = planning["auth"].business_audit

    def mark_failure(db, action, *args, **kwargs):
        result = original_audit(db, action, *args, **kwargs)
        if action == "operation.execution_recorded":
            if failure == "constraint":
                db.execute(
                    text(
                        "INSERT INTO mjl_ownership_context (id,created_at) "
                        "VALUES ('NOT_MJL',clock_timestamp())"
                    )
                )
            else:
                db.info["fail_execution_commit"] = True
        return result

    monkeypatch.setattr(planning["auth"], "business_audit", mark_failure)
    if failure == "commit":
        original_commit = SessionTransaction.commit

        def fail_commit(transaction, *args, **kwargs):
            if transaction.session.info.pop("fail_execution_commit", False):
                raise IntegrityError(
                    "synthetic execution commit failure", {}, Exception()
                )
            return original_commit(transaction, *args, **kwargs)

        monkeypatch.setattr(SessionTransaction, "commit", fail_commit)
    response = patch(
        planning["agent"],
        execution_path(activity, operation),
        {
            "action": "record",
            "actual_spent": None,
            "progress": "0",
            "execution_completed": False,
            "execution_observation": "Progression initiale enregistrée.",
            "expected_version": activity["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
        },
    )
    assert response.status_code == 503
    with Session(planning["auth"].engine) as db:
        persisted_operation = db.get(Operation, operation["id"])
        persisted_activity = db.get(Activity, activity["id"])
        assert persisted_operation.execution_started_at is None
        assert persisted_activity.version == activity["version"]
        assert not db.scalar(
            select(Audit.id).where(
                Audit.target == operation["id"],
                Audit.action == "operation.execution_recorded",
            )
        )


def test_first_submission_and_amendment_race_serializes_without_lost_state(planning):
    activity = approved_execution_activity(planning)
    operation = activity["tasks"][0]
    record_body = {
        "action": "record",
        "actual_spent": None,
        "progress": "0",
        "execution_completed": False,
        "execution_observation": "Progression initiale enregistrée.",
        "expected_version": activity["version"],
        "expected_approved_revision_id": activity["approved_revision_id"],
    }
    amendment_body = {
        "expected_version": activity["version"],
        "expected_approved_revision_id": activity["approved_revision_id"],
        "reason": "Ajustement concurrent.",
    }
    started, stale_amendment = ordered_advisory_race(
        planning["auth"],
        lambda: patch(
            planning["agent"], execution_path(activity, operation), record_body
        ),
        lambda: post(
            planning["agent2"],
            f"/api/v1/activities/{activity['id']}/amendments/",
            amendment_body,
        ),
    )
    assert started.status_code == 200
    assert stale_amendment.status_code == 409
    current = (
        planning["agent"].get(f"/api/v1/activities/{activity['id']}/execution").json()
    )
    assert current["tasks"][0]["execution_started_at"] is not None
    assert current["execution_paused"] is False

    activity2 = approved_execution_activity(planning)
    operation2 = activity2["tasks"][0]
    opened, blocked_start = ordered_advisory_race(
        planning["auth"],
        lambda: post(
            planning["agent2"],
            f"/api/v1/activities/{activity2['id']}/amendments/",
            {
                **amendment_body,
                "expected_version": activity2["version"],
                "expected_approved_revision_id": activity2["approved_revision_id"],
            },
        ),
        lambda: patch(
            planning["agent"],
            execution_path(activity2, operation2),
            {
                **record_body,
                "expected_version": activity2["version"],
                "expected_approved_revision_id": activity2["approved_revision_id"],
            },
        ),
    )
    assert opened.status_code == 201
    assert blocked_start.status_code == 409
    assert blocked_start.json()["code"] == "activity_stale"
    paused = (
        planning["agent"].get(f"/api/v1/activities/{activity2['id']}/execution").json()
    )
    assert paused["execution_paused"] is False
    assert paused["tasks"][0]["execution_started_at"] is None


@pytest.mark.parametrize("kind", ["withdrawals", "transfers"])
@pytest.mark.parametrize("first", ["execution", "lifecycle"])
def test_first_submission_and_lifecycle_request_serialize(planning, kind, first):
    activity = approved_execution_activity(planning)
    operation = activity["tasks"][0]

    def execute():
        return patch(
            planning["agent"],
            execution_path(activity, operation),
            {
                "action": "record",
                "actual_spent": None,
                "progress": "0",
                "execution_completed": False,
                "execution_observation": "Progression initiale enregistrée.",
                "expected_version": activity["version"],
                "expected_approved_revision_id": activity["approved_revision_id"],
            },
        )

    def lifecycle():
        body = {
            "expected_version": activity["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "reason": "Concurrence synthétique contrôlée.",
        }
        if kind == "transfers":
            target_year = int(activity["placement_year"]) + 1
            body.update(
                planned_start=f"{target_year}-02-01",
                planned_end=f"{target_year}-08-31",
                tasks=shifted_transfer_tasks(activity, f"{target_year}-02-01"),
            )
        return post(
            planning["agent2"],
            f"/api/v1/activities/{activity['id']}/{kind}",
            body,
        )

    one, two = ordered_advisory_race(
        planning["auth"],
        execute if first == "execution" else lifecycle,
        lifecycle if first == "execution" else execute,
    )
    assert one.status_code in {200, 201}
    assert two.status_code == 409
    detail = planning["agent"].get(f"/api/v1/activities/{activity['id']}/").json()
    execution = (
        planning["agent"].get(f"/api/v1/activities/{activity['id']}/execution").json()
    )
    if first == "execution":
        assert execution["tasks"][0]["execution_started_at"] is not None
        assert "request_withdrawal" not in detail["allowed_actions"]
        assert "request_transfer" not in detail["allowed_actions"]
    else:
        assert execution["execution_paused"] is True
        assert execution["tasks"][0]["execution_started_at"] is None


def test_concurrent_execution_edits_reject_stale_second_write(planning):
    activity = approved_execution_activity(planning)
    operation = activity["tasks"][0]
    started = patch(
        planning["agent"],
        execution_path(activity, operation),
        {
            "action": "record",
            "actual_spent": None,
            "progress": "0",
            "execution_completed": False,
            "execution_observation": "Progression initiale enregistrée.",
            "expected_version": activity["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
        },
    ).json()

    def record(amount):
        return patch(
            planning["agent"],
            execution_path(activity, operation),
            {
                "action": "record",
                "expected_version": started["version"],
                "expected_approved_revision_id": activity["approved_revision_id"],
                "actual_spent": amount,
                "progress": "100",
                "execution_completed": True,
                "execution_observation": "Résultat concurrent justifié.",
                "correction_reason": "Résultat final saisi après la progression.",
            },
        )

    first, second = ordered_advisory_race(
        planning["auth"], lambda: record("100000"), lambda: record("110000")
    )
    assert (first.status_code, second.status_code) == (200, 409)


def test_execution_openapi_exposes_closure_responsibility(planning):
    paths = planning["agent"].app.openapi()["paths"]
    assert set(paths["/api/v1/ptas/{identifier}/execution/"]) == {"get"}
    assert set(paths["/api/v1/activities/{identifier}/execution/"]) == {"get"}
    history = "/api/v1/activities/{identifier}/execution/history/"
    assert set(paths[history]) == {"get"}
    mutation = "/api/v1/activities/{identifier}/tasks/{task_id}/execution/"
    assert set(paths[mutation]) == {"patch"}
    closure = "/api/v1/activities/{identifier}/closure/"
    assert set(paths[closure]) == {"post"}
    headers_present = {
        parameter["name"]
        for parameter in paths[mutation]["patch"]["parameters"]
        if parameter["in"] == "header"
    }
    assert headers_present == {"Origin", "X-CSRF-Token"}
    closure_headers = {
        parameter["name"]
        for parameter in paths[closure]["post"]["parameters"]
        if parameter["in"] == "header"
    }
    assert closure_headers == {"Origin", "X-CSRF-Token"}


def test_execution_audit_rejects_unbounded_or_unexpected_facts(planning):
    activity = approved_execution_activity(planning)
    operation = activity["tasks"][0]
    facts = {
        "execution_started_at": None,
        "execution_completed": False,
        "actual_spent": None,
        "execution_observation": "",
    }
    invalid = {
        "context_id": "MJL",
        "activity_id": activity["id"],
        "operation_id": operation["id"],
        "approved_revision_id": activity["approved_revision_id"],
        "approved_allocation": operation["allocation"],
        "before": facts,
        "after": facts,
        "correction_reason": None,
        "unexpected": "not allowed",
    }
    with Session(planning["auth"].engine) as db, db.begin():
        with pytest.raises(ValueError, match="Invalid business audit facts"):
            planning["auth"].business_audit(
                db,
                "operation.execution_recorded",
                "actor",
                operation["id"],
                invalid,
            )
    with Session(planning["auth"].engine) as db:
        assert not db.scalar(
            select(Audit.id).where(
                Audit.target == operation["id"],
                Audit.action == "operation.execution_recorded",
            )
        )


def test_clean_predecessor_round_trip_preserves_approved_history(planning, auth_env):
    activity = approved_execution_activity(planning)
    amended = open_amendment(planning, activity, "Historique avant migration.")
    activity = cancel_amendment(planning, amended, "Conserver le plan approuvé.")
    withdrawal = post(
        planning["agent"],
        f"/api/v1/activities/{activity['id']}/withdrawals/",
        {
            "expected_version": activity["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "reason": "Historique de retrait avant migration.",
        },
    ).json()
    activity = post(
        planning["agent2"],
        f"/api/v1/activities/{activity['id']}/withdrawals/"
        f"{withdrawal['snapshot']['withdrawal']['id']}/cancellation/",
        {
            "expected_version": withdrawal["activity_version"],
            "expected_revision_id": withdrawal["id"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "reason": "Conserver l’Activité approuvée.",
        },
    ).json()
    target_year = int(activity["placement_year"]) + 1
    pta_path = f"/api/v1/projects/{activity['project_id']}/ptas/"
    destination = planning["supervisor"].get(f"{pta_path}{target_year}/").json()["pta"]
    if destination is None:
        created = post(
            planning["supervisor"],
            pta_path,
            {"year": target_year, "name": f"PTA {target_year}"},
        )
        assert created.status_code == 201, created.text
        destination = created.json()
    approved = planning["agent"].get(f"/api/v1/activities/{activity['id']}/").json()
    transfer = post(
        planning["agent"],
        f"/api/v1/activities/{activity['id']}/transfers/",
        {
            "expected_version": activity["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "reason": "Historique de transfert avant migration.",
            "planned_start": f"{target_year}-02-01",
            "planned_end": f"{target_year}-08-31",
            "target_pta_id": destination["id"],
            "tasks": shifted_transfer_tasks(approved, f"{target_year}-02-01"),
        },
    ).json()
    activity = post(
        planning["agent2"],
        f"/api/v1/activities/{activity['id']}/transfers/"
        f"{transfer['snapshot']['transfer']['id']}/cancellation/",
        {
            "expected_version": transfer["activity_version"],
            "expected_revision_id": transfer["id"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "reason": "Conserver le calendrier approuvé.",
        },
    ).json()
    with planning["auth"].engine.connect() as db:
        before_activity = tuple(
            db.execute(
                text(
                    "SELECT id,state,current_revision_id,approved_revision_id,version "
                    "FROM pta_activity WHERE id=:id"
                ),
                {"id": activity["id"]},
            ).one()
        )
        before_revisions = tuple(
            db.execute(
                text(
                    "SELECT id,fingerprint,snapshot FROM pta_activity_revision "
                    "WHERE activity_id=:id ORDER BY revision_number"
                ),
                {"id": activity["id"]},
            ).all()
        )
        assert len(before_revisions) >= 3
        before_audits = tuple(
            db.execute(
                text(
                    "SELECT id,action,business FROM auth_audit "
                    "WHERE business IS NOT NULL ORDER BY id"
                )
            ).all()
        )
        assert {
            action.split("_")[0]
            for _identifier, action, _business in before_audits
            if action.startswith("activity.")
        } >= {"activity.amendment", "activity.withdrawal", "activity.transfer"}
    planning["auth"].engine.dispose()
    config = Config("alembic.ini")
    command.downgrade(config, "0009_pta2b2b")
    engine = create_engine(auth_env.url)
    try:
        with engine.connect() as db:
            assert db.scalar(text("SELECT version_num FROM alembic_version")) == (
                "0009_pta2b2b"
            )
    finally:
        engine.dispose()
    command.upgrade(config, "head")
    engine = create_engine(auth_env.url)
    try:
        with engine.connect() as db:
            assert (
                tuple(
                    db.execute(
                        text(
                            "SELECT id,state,current_revision_id,approved_revision_id,version "
                            "FROM pta_activity WHERE id=:id"
                        ),
                        {"id": activity["id"]},
                    ).one()
                )
                == before_activity
            )
            assert (
                tuple(
                    db.execute(
                        text(
                            "SELECT id,fingerprint,snapshot FROM pta_activity_revision "
                            "WHERE activity_id=:id ORDER BY revision_number"
                        ),
                        {"id": activity["id"]},
                    ).all()
                )
                == before_revisions
            )
            assert (
                tuple(
                    db.execute(
                        text(
                            "SELECT id,action,business FROM auth_audit "
                            "WHERE business IS NOT NULL ORDER BY id"
                        )
                    ).all()
                )
                == before_audits
            )
            assert db.scalar(
                text(
                    "SELECT count(*) FROM pta_operation WHERE activity_id=:id "
                    "AND execution_started_at IS NULL AND execution_completed=false "
                    "AND actual_spent IS NULL AND execution_observation=''"
                ),
                {"id": activity["id"]},
            ) == len(activity["tasks"])
    finally:
        engine.dispose()


def test_execution_evidence_refuses_destructive_downgrade(planning, auth_env):
    activity = approved_execution_activity(planning)
    operation = activity["tasks"][0]
    response = patch(
        planning["agent"],
        execution_path(activity, operation),
        {
            "action": "record",
            "actual_spent": None,
            "progress": "0",
            "execution_completed": False,
            "execution_observation": "Progression initiale enregistrée.",
            "expected_version": activity["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
        },
    )
    assert response.status_code == 200
    with planning["auth"].engine.connect() as db:
        original_head = db.scalar(text("SELECT version_num FROM alembic_version"))
    planning["auth"].engine.dispose()
    with pytest.raises(Exception, match="Refusing destructive PTA-3A downgrade"):
        command.downgrade(Config("alembic.ini"), "0009_pta2b2b")
    engine = create_engine(auth_env.url)
    try:
        with engine.connect() as db:
            assert (
                db.scalar(text("SELECT version_num FROM alembic_version"))
                == original_head
            )
            assert (
                db.scalar(
                    text(
                        "SELECT count(*) FROM pta_operation "
                        "WHERE activity_id=:id AND execution_started_at IS NOT NULL"
                    ),
                    {"id": activity["id"]},
                )
                == 1
            )
    finally:
        engine.dispose()


def test_reasoned_withdrawal_cancellation_preserves_late_execution_evidence(planning):
    activity = approved_execution_activity(planning)
    requested = post(
        planning["agent"],
        f"/api/v1/activities/{activity['id']}/withdrawals/",
        {
            "expected_version": activity["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "reason": "Demande à annuler après constat.",
        },
    ).json()
    withdrawal = requested["snapshot"]["withdrawal"]
    operation = activity["tasks"][0]
    with planning["auth"].engine.begin() as db:
        db.execute(
            text(
                "UPDATE pta_operation SET execution_started_at=clock_timestamp() "
                "WHERE id=:id"
            ),
            {"id": operation["id"]},
        )
    cancelled = post(
        planning["agent2"],
        f"/api/v1/activities/{activity['id']}/withdrawals/"
        f"{withdrawal['id']}/cancellation/",
        {
            "expected_version": requested["activity_version"],
            "expected_revision_id": requested["id"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "reason": "Conserver l’activité et son travail enregistré.",
        },
    )
    assert cancelled.status_code == 200, cancelled.text
    execution = (
        planning["supervisor"]
        .get(f"/api/v1/activities/{activity['id']}/execution")
        .json()
    )
    assert execution["execution_paused"] is False
    assert execution["tasks"][0]["execution_started_at"] is not None


def test_database_rejects_reset_removal_and_deletion_of_started_operation(planning):
    activity = approved_execution_activity(planning)
    operation = activity["tasks"][0]
    unstarted = activity["tasks"][1]
    for statement in (
        "UPDATE pta_operation SET actual_spent=0 WHERE id=:id",
        "UPDATE pta_operation SET execution_observation='fait' WHERE id=:id",
        "UPDATE pta_operation SET execution_completed=true WHERE id=:id",
    ):
        with pytest.raises(DBAPIError):
            with Session(planning["auth"].engine) as db, db.begin():
                db.execute(text(statement), {"id": unstarted["id"]})
    started = patch(
        planning["agent"],
        execution_path(activity, operation),
        {
            "action": "record",
            "actual_spent": None,
            "progress": "0",
            "execution_completed": False,
            "execution_observation": "Progression initiale enregistrée.",
            "expected_version": activity["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
        },
    )
    assert started.status_code == 200
    statements = (
        "UPDATE pta_operation SET execution_started_at=NULL WHERE id=:id",
        "UPDATE pta_operation SET removed_at=clock_timestamp() WHERE id=:id",
        "DELETE FROM pta_operation WHERE id=:id",
    )
    for statement in statements:
        with pytest.raises(DBAPIError):
            with Session(planning["auth"].engine) as db, db.begin():
                db.execute(text(statement), {"id": operation["id"]})
    with Session(planning["auth"].engine) as db:
        persisted = db.get(Operation, operation["id"])
        assert persisted is not None
        assert persisted.execution_started_at is not None
        assert persisted.removed_at is None


@pytest.mark.parametrize("first", ["execution", "deactivation"])
def test_execution_and_actor_deactivation_serialize(planning, first):
    activity = approved_execution_activity(planning)
    operation = activity["tasks"][0]
    account = next(
        row
        for row in planning["admin"].get("/api/v1/access/users").json()["items"]
        if row["email"] == "agent2@example.test"
    )

    def execute():
        return patch(
            planning["agent2"],
            execution_path(activity, operation),
            {
                "action": "record",
                "actual_spent": None,
                "progress": "0",
                "execution_completed": False,
                "execution_observation": "Progression initiale enregistrée.",
                "expected_version": activity["version"],
                "expected_approved_revision_id": activity["approved_revision_id"],
            },
        )

    def deactivate():
        return planning["admin"].patch(
            f"/api/v1/access/users/{account['id']}",
            headers=headers(planning["admin"]),
            json={"expected_version": account["version"], "deactivate": True},
        )

    first_response, second_response = ordered_advisory_race(
        planning["auth"],
        execute if first == "execution" else deactivate,
        deactivate if first == "execution" else execute,
    )
    if first == "execution":
        assert (first_response.status_code, second_response.status_code) == (200, 409)
        with Session(planning["auth"].engine) as db:
            assert db.get(Operation, operation["id"]).execution_started_at is not None
    else:
        assert first_response.status_code == 409
        assert second_response.status_code == 200
        with Session(planning["auth"].engine) as db:
            assert db.get(Operation, operation["id"]).execution_started_at is not None


def test_execution_filters_use_approved_name_and_do_not_change_authorization(planning):
    activity = approved_execution_activity(planning)
    client = planning["agent"]
    path = f"/api/v1/ptas/{activity['pta_id']}/execution/"
    assert (
        client.get(path, params={"q": activity["name"], "state": "ongoing"}).json()[
            "count"
        ]
        == 1
    )
    assert client.get(path, params={"q": "Introuvable"}).json()["count"] == 0
    assert client.get(path, params={"state": "closed"}).json()["count"] == 0
    assert client.get(path, params={"state": "invalid"}).status_code == 422
    assert client.get(path, params={"agent": "invalid"}).status_code == 422


def test_execution_filter_ignores_new_unapproved_tasks(planning):
    activity = approved_execution_activity(
        planning, allocations=[100000], weights=["100"]
    )
    operation = activity["tasks"][0]
    agent = planning["agent"]
    recorded = patch(
        agent,
        execution_path(activity, operation),
        {
            "action": "record",
            "expected_version": activity["version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "actual_spent": "100000",
            "execution_completed": True,
            "progress": "100",
            "execution_observation": "Terminée.",
        },
    )
    assert recorded.status_code == 200, recorded.text
    opened = open_amendment(planning, recorded.json())
    changed = patch(
        planning["agent2"],
        f"/api/v1/activities/{activity['id']}",
        {
            "expected_version": opened["version"],
            "name": "Nom non approuvé",
            "description": opened["description"],
            "planned_start": opened["planned_start"],
            "planned_end": opened["planned_end"],
            "allocation": "110000",
            "tasks": [
                {
                    key: operation[key]
                    for key in ["id", "type_id", "name", "allocation"]
                },
                {
                    "type_id": operation["type_id"],
                    "name": "Nouvelle opération",
                    "allocation": "10000",
                },
            ],
        },
    )
    assert changed.status_code == 200, changed.text
    path = f"/api/v1/ptas/{activity['pta_id']}/execution/"
    physical = agent.get(path, params={"state": "physical", "q": activity["name"]})
    assert physical.status_code == 200, physical.text
    assert physical.json()["count"] == 1
    assert agent.get(path, params={"state": "ongoing"}).json()["count"] == 0
    assert agent.get(path, params={"q": "Nom non approuvé"}).json()["count"] == 0
    agents_path = path + "agents/"
    options = agent.get(agents_path)
    assert options.status_code == 200, options.text
    assert planning["admin"].get(agents_path).status_code == 403
    assert agent.get(agents_path, params={"limit": 0}).status_code == 422
    assert agent.get(agents_path, params={"cursor": "invalid"}).status_code == 422
