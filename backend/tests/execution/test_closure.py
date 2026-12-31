# ruff: noqa: F401, F811
import os
from datetime import UTC, datetime
from io import BytesIO
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from pypdf import PdfReader
from sqlalchemy import create_engine, event, inspect, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session, SessionTransaction

from app.auth.models import Audit, User
from app.planning.core.models import Activity, ActivityAssignment, Operation
from app.planning.operations.execution import closed_reversement_statuses
from app.query.activity_fiche import (
    _template_projection,
)
from app.query.activity_fiche import (
    projection as fiche_projection,
)
from tests.auth.test_access import headers
from tests.execution.test_disbursement import collection as disbursement_collection
from tests.execution.test_disbursement import finish_activity
from tests.execution.test_execution import approved_execution_activity
from tests.execution.test_reversement import confirmed_virement, reversement_path
from tests.execution.test_reversement_requests import approve_reversement
from tests.execution.test_virement import (
    approved_disbursement,
    approved_virement,
    virement_collection,
)
from tests.planning.test_planning import (
    admin,
    assign_agents,
    ordered_advisory_race,
    patch,
    planning,
    post,
    put,
)


def close_path(activity):
    return f"/api/v1/activities/{activity['id']}/closure/"


def settled_activity(clients, *, reversement=True, return_date=None):
    amounts = (80_000, 120_000) if reversement else (100_000, 200_000)
    activity, _source, request, confirmation, _ = confirmed_virement(
        clients, amounts=amounts, allocations=(100_000, 200_000)
    )
    version = confirmation["activity_version"]
    if reversement:
        approved = approve_reversement(clients, activity, version)
        version = approved["activity_version"]
        declaration = post(
            clients["agent"],
            reversement_path(activity, request),
            {
                "expected_version": version,
                "return_date": return_date
                or datetime.now(ZoneInfo("Africa/Porto-Novo")).date().isoformat(),
                "note": "REVERSEMENT-CLOTURE",
            },
        )
        assert declaration.status_code == 201, declaration.text
        version = declaration.json()["activity_version"]
    agent_id = clients["agent"].get("/api/v1/auth/session").json()["user"]["id"]
    assigned = put(
        clients["supervisor"],
        f"/api/v1/activities/{activity['id']}/assignments/",
        {"expected_version": version, "agent_ids": [agent_id]},
    )
    assert assigned.status_code == 200, assigned.text
    version = assigned.json()["version"]
    return activity, request, version


def test_agent_closes_complete_activity_atomically(planning):
    activity, _request, version = settled_activity(planning)
    list_path = f"/api/v1/ptas/{activity['pta_id']}/execution/"
    responsible_agent = planning["agent"].get("/api/v1/auth/session").json()["user"]
    ready = planning["validator"].get(list_path, params={"state": "ready"}).json()
    assert [row["id"] for row in ready["data"]] == [activity["id"]]

    response = post(
        planning["agent"], close_path(activity), {"expected_version": version}
    )
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["state"] == "closed"
    assert result["version"] == version + 1
    assert result["closure"]["closed_by_id"]
    assert result["closure"]["closed_by_name"] == responsible_agent["full_name"]
    assert result["closure"]["closed_at"]
    assert result["closure_blockers"] == []
    assert result["allowed_actions"] == ["read"]
    assert (
        planning["validator"].get(list_path, params={"state": "ready"}).json()["count"]
        == 0
    )
    closed = planning["validator"].get(list_path, params={"state": "closed"}).json()
    assert closed["data"][0]["id"] == activity["id"]
    assert closed["data"][0]["agents"] == [responsible_agent["full_name"]]

    with Session(planning["auth"].engine) as db:
        stored = db.get(Activity, activity["id"])
        assert stored.state == "closed"
        assert stored.closed_at is not None
        assert stored.closed_by_id == result["closure"]["closed_by_id"]
        assert not list(
            db.scalars(
                select(ActivityAssignment).where(
                    ActivityAssignment.activity_id == activity["id"],
                    ActivityAssignment.ended_at.is_(None),
                )
            )
        )
        audit = db.scalar(
            select(Audit).where(
                Audit.action == "activity.closed", Audit.target == activity["id"]
            )
        )
        assert audit is not None

    replay = post(
        planning["agent"], close_path(activity), {"expected_version": version}
    )
    assert replay.status_code == 403


def test_ready_filter_reuses_verified_closure_basis(planning):
    activity, _request, _version = settled_activity(planning)
    list_path = f"/api/v1/ptas/{activity['pta_id']}/execution/"

    with Session(planning["auth"].engine) as db, db.begin():
        recorded = db.scalar(
            select(Operation).where(Operation.activity_id == activity["id"])
        )
        assert recorded is not None
        values = {
            column.name: getattr(recorded, column.name)
            for column in Operation.__table__.columns
        }
        values.update(
            id=str(uuid4()),
            removed_at=recorded.updated_at,
            removed_by_id=recorded.updated_by_id,
        )
        db.add(Operation(**values))

    detail = planning["validator"].get(f"/api/v1/activities/{activity['id']}/execution")
    assert detail.status_code == 200, detail.text
    assert detail.json()["closure_blockers"] == ["execution_ineligible"]

    ready = planning["validator"].get(list_path, params={"state": "ready"})
    assert ready.status_code == 200, ready.text
    assert ready.json()["data"] == []
    assert ready.json()["count"] == 0


@pytest.mark.parametrize(
    ("reversement", "expected_actions"),
    [(True, ["read", "correct"]), (False, ["read"])],
)
def test_closed_activity_financial_detail_keeps_only_reversement_actions(
    planning, reversement, expected_actions
):
    activity, request, version = settled_activity(planning, reversement=reversement)
    response = post(
        planning["agent"], close_path(activity), {"expected_version": version}
    )
    assert response.status_code == 200, response.text
    financial = planning["agent"].get(
        f"/api/v1/activities/{activity['id']}/virement-requests/{request['id']}"
    )
    assert financial.status_code == 200, financial.text
    assert financial.json()["allowed_actions"] == ["read"]
    assert financial.json()["reversement"]["allowed_actions"] == expected_actions


@pytest.mark.parametrize("first", ["activity", "project"])
def test_activity_and_project_closure_serialize(planning, first):
    activity, _request, version = settled_activity(planning)

    def close_activity():
        return post(
            planning["agent"], close_path(activity), {"expected_version": version}
        )

    def close_project():
        return put(
            planning["validator"],
            f"/api/v1/projects/{activity['project_id']}/",
            {"expected_version": 1, "action": "close"},
        )

    first_response, second_response = ordered_advisory_race(
        planning["auth"],
        close_activity if first == "activity" else close_project,
        close_project if first == "activity" else close_activity,
    )
    activity_response = first_response if first == "activity" else second_response
    project_response = second_response if first == "activity" else first_response
    assert activity_response.status_code == 200, activity_response.text
    assert project_response.status_code == (200 if first == "activity" else 409)


def test_terminal_activity_does_not_hide_unfinished_sibling(planning):
    activity, _request, version = settled_activity(planning)
    closed = post(
        planning["agent"], close_path(activity), {"expected_version": version}
    )
    assert closed.status_code == 200, closed.text
    terminal = planning["agent"].get(f"/api/v1/activities/{activity['id']}/").json()
    operation_type = {"id": terminal["tasks"][0]["type_id"]}
    draft = post(
        planning["agent2"],
        f"/api/v1/projects/{terminal['project_id']}/ptas/"
        f"{terminal['placement_year']}/activities",
        {
            "name": "Activité encore inachevée",
            "description": "Doit continuer à bloquer le Projet.",
            "planned_start": f"{terminal['placement_year']}-06-01",
            "planned_end": f"{terminal['placement_year']}-09-01",
            "allocation": "1000",
            "tasks": [
                {
                    "type_id": operation_type["id"],
                    "name": "Travail restant",
                    "allocation": "1000",
                }
            ],
            "request_key": str(uuid4()),
        },
    )
    assert draft.status_code == 201, draft.text

    response = put(
        planning["validator"],
        f"/api/v1/projects/{terminal['project_id']}/",
        {"expected_version": 1, "action": "close"},
    )
    assert response.status_code == 409
    assert response.json()["code"] == "project_not_empty"


def test_closure_accepts_zero_reversement_without_declaration(planning):
    activity, _request, version = settled_activity(planning, reversement=False)
    projection = (
        planning["agent"].get(f"/api/v1/activities/{activity['id']}/execution").json()
    )
    assert projection["balance"] == "0"
    assert projection["required_reversement"] == "0"
    assert projection["realization_status"] == "validated"
    response = post(
        planning["agent"], close_path(activity), {"expected_version": version}
    )
    assert response.status_code == 200, response.text
    assert response.json()["state"] == "closed"


def partial_settled_activity(planning, *, allocations=None):
    activity = finish_activity(planning, allocations=allocations)
    version = activity["version"]
    virement_request_ids = []

    def approve_disbursement(amount):
        nonlocal version
        submitted = post(
            planning["agent"],
            disbursement_collection(activity),
            {
                "expected_version": version,
                "expected_approved_revision_id": activity["approved_revision_id"],
                "amount": str(amount),
            },
        )
        assert submitted.status_code == 201, submitted.text
        prevalidated = post(
            planning["supervisor"],
            f"{disbursement_collection(activity)}{submitted.json()['id']}/decisions/",
            {
                "expected_version": submitted.json()["activity_version"],
                "decision": "prevalidate",
            },
        )
        assert prevalidated.status_code == 201, prevalidated.text
        approved = post(
            planning["validator"],
            f"{disbursement_collection(activity)}{submitted.json()['id']}/decisions/",
            {
                "expected_version": prevalidated.json()["activity_version"],
                "decision": "approve",
            },
        )
        assert approved.status_code == 201, approved.text
        version = approved.json()["activity_version"]
        return approved.json()

    def approve_and_confirm_virement(source, amount, transfer_date):
        nonlocal version
        submitted = post(
            planning["agent"],
            virement_collection(activity),
            {
                "expected_version": version,
                "expected_disbursement_request_id": source["id"],
                "amount": str(amount),
            },
        )
        assert submitted.status_code == 201, submitted.text
        prevalidated = post(
            planning["supervisor"],
            f"{virement_collection(activity)}{submitted.json()['id']}/decisions/",
            {
                "expected_version": submitted.json()["activity_version"],
                "decision": "prevalidate",
            },
        )
        approved = post(
            planning["validator"],
            f"{virement_collection(activity)}{submitted.json()['id']}/decisions/",
            {
                "expected_version": prevalidated.json()["activity_version"],
                "decision": "approve",
            },
        )
        assert approved.status_code == 201, approved.text
        confirmed = post(
            planning["agent"],
            f"{virement_collection(activity)}{submitted.json()['id']}/confirmation/",
            {
                "expected_version": approved.json()["activity_version"],
                "transfer_date": transfer_date,
                "note": "Virement partiel confirmé.",
            },
        )
        assert confirmed.status_code == 201, confirmed.text
        version = confirmed.json()["activity_version"]
        virement_request_ids.append(submitted.json()["id"])

    first_source = approve_disbursement(100_000)
    detail = (
        planning["agent"].get(f"/api/v1/activities/{activity['id']}/execution").json()
    )
    assert detail["disbursement_remaining_amount"] == "200000"
    assert detail["virement_context"]["amount"] == "100000"
    with Session(planning["auth"].engine) as db:
        stored_activity = db.get(Activity, activity["id"])
        assert stored_activity is not None
        partial_projection = _template_projection(
            fiche_projection(db, stored_activity, datetime.now(UTC))
        )
    assert partial_projection["realization"] == "Terminée - validation attendue"
    partial_fiche = planning["agent"].get(
        f"/api/v1/activities/{activity['id']}/fiche.pdf"
    )
    assert partial_fiche.status_code == 200, partial_fiche.text
    partial_content = "\n".join(
        page.extract_text() or ""
        for page in PdfReader(BytesIO(partial_fiche.content)).pages
    )
    assert "Réalisation validée" not in partial_content

    approve_and_confirm_virement(first_source, 60_000, "2026-10-26")
    detail = (
        planning["agent"].get(f"/api/v1/activities/{activity['id']}/execution").json()
    )
    assert detail["virement_context"]["amount"] == "40000"
    approve_and_confirm_virement(first_source, 40_000, "2026-10-27")

    second_source = approve_disbursement(200_000)
    approve_and_confirm_virement(second_source, 200_000, "2026-10-28")
    detail = (
        planning["agent"].get(f"/api/v1/activities/{activity['id']}/execution").json()
    )
    assert detail["disbursement_remaining_amount"] == "0"
    assert detail["virement_context"]["can_submit"] is False
    assert detail["closure_blockers"] == []
    assert detail["reversement_status"] == (
        "required" if allocations else "not_required"
    )
    return activity, version, virement_request_ids


def test_partial_financial_requests_accumulate_before_closure(planning):
    activity, version, _request_ids = partial_settled_activity(planning)

    closed = post(
        planning["agent"], close_path(activity), {"expected_version": version}
    )
    assert closed.status_code == 200, closed.text
    fiche = planning["agent"].get(f"/api/v1/activities/{activity['id']}/fiche.pdf")
    assert fiche.status_code == 200, fiche.text
    fiche_content = "\n".join(
        page.extract_text() or "" for page in PdfReader(BytesIO(fiche.content)).pages
    )
    for amount in ("Virement de 60 000 F CFA", "Virement de 40 000 F CFA"):
        assert amount in fiche_content


def test_partial_virements_share_one_activity_reversement(planning):
    activity, version, request_ids = partial_settled_activity(
        planning, allocations=(150_000, 250_000)
    )
    owner_id, other_id = request_ids[0], request_ids[-1]
    declared = post(
        planning["agent"],
        f"{virement_collection(activity)}{owner_id}/reversement/",
        {
            "expected_version": version,
            "return_date": "2026-10-29",
            "note": "Reversement global après virements partiels.",
        },
    )
    assert declared.status_code == 201, declared.text

    other = planning["agent"].get(f"{virement_collection(activity)}{other_id}/")
    assert other.status_code == 200, other.text
    projected = other.json()
    assert projected["reversement"]["current_declaration"]["request_id"] == owner_id
    assert projected["reversement"]["allowed_actions"] == ["read", "correct"]
    assert "correct_confirmation" not in projected["allowed_actions"]

    frozen = post(
        planning["agent"],
        f"{virement_collection(activity)}{other_id}/confirmation/corrections/",
        {
            "expected_version": declared.json()["activity_version"],
            "transfer_date": "2026-10-30",
            "note": "Correction interdite après reversement.",
            "reason": "Vérification du gel global.",
        },
    )
    assert frozen.status_code == 409, frozen.text
    assert frozen.json()["code"] == "confirmation_frozen"

    with pytest.raises(DBAPIError), planning["auth"].engine.begin() as db:
        db.execute(
            text("""
            INSERT INTO pta_virement_confirmation (
              id, activity_id, request_id, revision, amount, transfer_date,
              note, actor_id, recorded_at, correction_reason
            )
            SELECT :id, activity_id, request_id, revision + 1, amount,
              transfer_date, note, actor_id, recorded_at + interval '1 second',
              'Tentative directe après reversement'
            FROM pta_virement_confirmation
            WHERE request_id = :request_id
            ORDER BY revision DESC
            LIMIT 1
            """),
            {"id": str(uuid4()), "request_id": other_id},
        )

    closed = post(
        planning["agent"],
        close_path(activity),
        {"expected_version": declared.json()["activity_version"]},
    )
    assert closed.status_code == 200, closed.text


def test_closure_is_agent_only_and_requires_exact_version(planning):
    activity, _request, version = settled_activity(planning)
    path = close_path(activity)
    for client in (planning["supervisor"], planning["validator"], planning["admin"]):
        assert post(client, path, {"expected_version": version}).status_code in {
            401,
            403,
        }
    stale = post(planning["agent"], path, {"expected_version": version - 1})
    assert stale.status_code == 409
    assert (
        planning["agent"]
        .get(f"/api/v1/activities/{activity['id']}/execution")
        .json()["state"]
        == "approved"
    )


@pytest.mark.parametrize("actor", ["anonymous", "pending", "inactive"])
def test_closure_rejects_unverified_actor_without_mutation(planning, actor):
    activity, _request, version = settled_activity(planning)
    auth = planning["auth"]
    if actor == "anonymous":
        client = TestClient(planning["admin"].app, base_url="http://localhost")
        close_client = client
        request_headers = {
            "Origin": "http://localhost",
            "X-CSRF-Token": "anonymous",
        }
    else:
        client = None
        close_client = planning["agent"]
        active_headers = headers(close_client)
        agent_id = close_client.get("/api/v1/auth/session").json()["user"]["id"]
        with Session(auth.engine) as db, db.begin():
            user = db.get(User, agent_id, with_for_update=True)
            if actor == "pending":
                context, secret = auth.new_context(db, user)
                context.state = "pending"
                csrf = auth.csrf_token(context.id)
            else:
                user.state = "inactive"
                secret = None
                csrf = None
        if actor == "pending":
            close_client.cookies.clear()
            close_client.cookies.set("mjl_local", secret)
            request_headers = {
                "Origin": "http://localhost",
                "X-CSRF-Token": csrf,
            }
        else:
            request_headers = active_headers
    try:
        response = close_client.post(
            close_path(activity),
            headers=request_headers,
            json={"expected_version": version},
        )
        assert response.status_code == 401
    finally:
        if client is not None:
            client.close()
    with Session(auth.engine) as db:
        stored = db.get(Activity, activity["id"])
        assert stored.state == "approved"
        assert stored.version == version
        assert (
            db.scalar(
                select(Audit.id).where(
                    Audit.action == "activity.closed", Audit.target == activity["id"]
                )
            )
            is None
        )


def test_closure_rejects_csrf_origin_and_guessed_resource(planning):
    activity, _request, version = settled_activity(planning)
    path = close_path(activity)
    body = {"expected_version": version}
    assert planning["agent"].post(path, json=body).status_code in {401, 403}
    assert planning["agent"].post(
        path,
        headers={"Origin": "https://foreign.example", "X-CSRF-Token": "wrong"},
        json=body,
    ).status_code in {401, 403}
    assert (
        post(
            planning["agent"],
            "/api/v1/activities/00000000-0000-4000-8000-000000000000/closure/",
            body,
        ).status_code
        == 404
    )
    with Session(planning["auth"].engine) as db:
        stored = db.get(Activity, activity["id"])
        assert stored.state == "approved"
        assert stored.version == version


def test_closure_allows_responsible_agents_to_finish_reversement_afterward(planning):
    activity, _source, request, confirmation, _ = confirmed_virement(planning)
    response = post(
        planning["agent"],
        close_path(activity),
        {"expected_version": confirmation["activity_version"]},
    )
    assert response.status_code == 200, response.text
    closed = response.json()
    assert closed["state"] == "closed"
    assert closed["closure_blockers"] == []
    assert closed["reversement_status"] == "required"
    project_closed = put(
        planning["validator"],
        f"/api/v1/projects/{activity['project_id']}/",
        {"expected_version": 1, "action": "close"},
    )
    assert project_closed.status_code == 200, project_closed.text
    list_path = f"/api/v1/ptas/{activity['pta_id']}/execution/"
    pending_reversal = planning["validator"].get(
        list_path, params={"state": "reversal"}
    )
    assert pending_reversal.status_code == 200, pending_reversal.text
    assert [row["id"] for row in pending_reversal.json()["data"]] == [activity["id"]]
    assert pending_reversal.json()["data"][0]["reversement_status"] == "required"
    closed_filter = planning["validator"].get(list_path, params={"state": "closed"})
    assert closed_filter.status_code == 200, closed_filter.text
    assert [row["id"] for row in closed_filter.json()["data"]] == [activity["id"]]
    agent = planning["agent"].get("/api/v1/auth/session").json()["user"]
    assigned_reversal = planning["agent"].get(
        list_path,
        params={"state": "reversal", "agent": agent["id"]},
    )
    assert assigned_reversal.status_code == 200, assigned_reversal.text
    assert [row["id"] for row in assigned_reversal.json()["data"]] == [activity["id"]]
    agent_options = planning["validator"].get(
        f"{list_path}agents/", params={"selected": agent["id"]}
    )
    assert agent_options.status_code == 200, agent_options.text
    assert agent_options.json()["data"] == [
        {"id": agent["id"], "label": agent["full_name"] or agent["email"]}
    ]

    path = reversement_path(activity, request)
    financial = planning["agent"].get(
        f"{virement_collection(activity)}{request['id']}/"
    )
    assert financial.status_code == 200, financial.text
    assert financial.json()["reversement"]["allowed_actions"] == ["read", "declare"]
    declared = post(
        planning["agent"],
        path,
        {
            "expected_version": closed["version"],
            "return_date": "2026-10-28",
            "note": "Reversement déclaré après clôture.",
        },
    )
    assert declared.status_code == 201, declared.text
    corrected = post(
        planning["agent2"],
        path + "corrections/",
        {
            "expected_version": declared.json()["activity_version"],
            "return_date": "2026-10-29",
            "note": "Reversement corrigé après clôture.",
            "reason": "Correction de la date effective.",
        },
    )
    assert corrected.status_code == 201, corrected.text

    projection = (
        planning["agent"].get(f"/api/v1/activities/{activity['id']}/execution").json()
    )
    assert projection["balance"] == "100000"
    assert projection["required_reversement"] == "100000"
    assert projection["realization_status"] == "validated"
    assert projection["closure_blockers"] == []
    assert projection["reversement_status"] == "declared"
    reversal = planning["validator"].get(
        list_path,
        params={"state": "reversal"},
    )
    assert reversal.status_code == 200, reversal.text
    assert reversal.json()["data"] == []


def test_closed_reversement_statuses_batch_historical_facts(planning):
    def close_pending_reversement():
        activity, _source, _request, confirmation, _path = confirmed_virement(planning)
        closed = post(
            planning["agent"],
            close_path(activity),
            {"expected_version": confirmation["activity_version"]},
        )
        assert closed.status_code == 200, closed.text
        return activity

    def query_count(activity_ids):
        statements = []

        def record(_connection, _cursor, statement, *_args):
            statements.append(statement)

        engine = planning["auth"].engine
        with Session(engine) as db:
            activities = list(
                db.scalars(select(Activity).where(Activity.id.in_(activity_ids)))
            )
            event.listen(engine, "before_cursor_execute", record)
            try:
                statuses = closed_reversement_statuses(db, activities)
            finally:
                event.remove(engine, "before_cursor_execute", record)
        return len(statements), statuses

    first = close_pending_reversement()
    one_count, one = query_count([first["id"]])
    second = close_pending_reversement()
    two_count, two = query_count([first["id"], second["id"]])

    assert one == {first["id"]: "required"}
    assert two == {first["id"]: "required", second["id"]: "required"}
    assert two_count == one_count == 2


def test_agent_removed_before_closure_cannot_finish_reversement(planning):
    activity, _source, request, confirmation, _ = confirmed_virement(planning)
    current = {
        **activity,
        "version": confirmation["activity_version"],
    }
    reassigned = assign_agents(planning, current, planning["agent"])
    closed = post(
        planning["agent"],
        close_path(activity),
        {"expected_version": reassigned["version"]},
    )
    assert closed.status_code == 200, closed.text
    body = {
        "expected_version": closed.json()["version"],
        "return_date": "2026-10-28",
        "note": "Tentative d’un ancien responsable.",
    }
    denied = post(planning["agent2"], reversement_path(activity, request), body)
    assert denied.status_code == 403, denied.text
    assert denied.json()["code"] == "activity_assignment_required"
    allowed = post(planning["agent"], reversement_path(activity, request), body)
    assert allowed.status_code == 201, allowed.text


def test_pending_post_closure_reversement_blocks_incompatible_downgrade(
    planning, auth_env
):
    activity, _source, _request, confirmation, _ = confirmed_virement(planning)
    closed = post(
        planning["agent"],
        close_path(activity),
        {"expected_version": confirmation["activity_version"]},
    )
    assert closed.status_code == 200, closed.text
    planning["auth"].engine.dispose()
    with pytest.raises(
        Exception, match="Refusing to restore closure-before-Reversement ordering"
    ):
        command.downgrade(Config("alembic.ini"), "0044_subtask_progress")
    with create_engine(auth_env.url).connect() as db:
        assert db.scalar(text("SELECT version_num FROM alembic_version")) == (
            "0046_merge_activity_workflows"
        )
        assert (
            db.scalar(
                text("SELECT state FROM pta_activity WHERE id=:id"),
                {"id": activity["id"]},
            )
            == "closed"
        )


@pytest.mark.parametrize(
    ("stage", "expected"),
    [
        ("execution", "execution_incomplete"),
        ("disbursement", "disbursement_not_settled"),
        ("virement", "virement_not_settled"),
        ("confirmation", "virement_confirmation_required"),
    ],
)
def test_closure_reports_each_unsettled_stage_without_mutation(
    planning, stage, expected
):
    if stage == "execution":
        activity = approved_execution_activity(planning)
        version = activity["version"]
    elif stage == "disbursement":
        activity = finish_activity(planning)
        version = activity["version"]
    elif stage == "virement":
        activity, request = approved_disbursement(planning)
        version = request["activity_version"]
    else:
        activity, _source, request = approved_virement(planning)
        version = request["activity_version"]
    response = post(
        planning["agent"], close_path(activity), {"expected_version": version}
    )
    assert response.status_code == 409
    assert response.json()["code"] == expected
    with Session(planning["auth"].engine) as db:
        stored = db.get(Activity, activity["id"])
        assert stored.state == "approved"
        assert stored.closed_at is None


def test_closed_activity_rejects_changes_other_than_reversement(planning):
    activity, request, version = settled_activity(planning)
    before = (
        planning["agent"].get(f"/api/v1/activities/{activity['id']}/execution").json()
    )
    closed = post(
        planning["agent"], close_path(activity), {"expected_version": version}
    )
    assert closed.status_code == 200, closed.text
    operation = before["tasks"][0]
    execution = patch(
        planning["agent"],
        f"/api/v1/activities/{activity['id']}/tasks/{operation['id']}/execution",
        {
            "action": "record",
            "expected_version": version + 1,
            "expected_approved_revision_id": activity["approved_revision_id"],
            "actual_spent": operation["actual_spent"],
            "execution_completed": True,
            "execution_observation": "Tentative après clôture.",
            "correction_reason": "La clôture doit bloquer cette correction.",
        },
    )
    assert execution.status_code == 403
    confirmation = post(
        planning["agent"],
        f"/api/v1/activities/{activity['id']}/virement-requests/"
        f"{request['id']}/confirmation/corrections/",
        {
            "expected_version": version + 1,
            "transfer_date": "2026-10-26",
            "note": "Tentative après clôture",
            "reason": "La clôture doit bloquer cette correction.",
        },
    )
    assert confirmation.status_code == 403
    amendment = post(
        planning["agent"],
        f"/api/v1/activities/{activity['id']}/amendments/",
        {
            "expected_version": version + 1,
            "expected_approved_revision_id": activity["approved_revision_id"],
            "reason": "Tentative après clôture.",
        },
    )
    assert amendment.status_code == 403
    agent_id = planning["agent"].get("/api/v1/auth/session").json()["user"]["id"]
    assignment = put(
        planning["supervisor"],
        f"/api/v1/activities/{activity['id']}/assignments/",
        {"expected_version": version + 1, "agent_ids": [agent_id]},
    )
    assert assignment.status_code == 409
    planning_detail = planning["supervisor"].get(
        f"/api/v1/activities/{activity['id']}/"
    )
    assert planning_detail.status_code == 200
    assert planning_detail.json()["state"] == "closed"
    assert "assign_agents" not in planning_detail.json()["allowed_actions"]


def test_closed_activity_database_rejects_new_operation(planning):
    activity, _request, version = settled_activity(planning)
    closed = post(
        planning["agent"], close_path(activity), {"expected_version": version}
    )
    assert closed.status_code == 200, closed.text
    inserted_id = "ffffffff-ffff-4fff-8fff-ffffffffffff"
    with pytest.raises(DBAPIError), planning["auth"].engine.begin() as db:
        db.execute(
            text(
                "INSERT INTO pta_operation("
                "id,context_id,activity_id,type_id,name,allocation,position,"
                "creator_id,updated_by_id,created_at,updated_at,removed_at,"
                "removed_by_id,execution_started_at,execution_completed,"
                "actual_spent,execution_observation) "
                "SELECT :inserted_id,context_id,activity_id,type_id,"
                "'Ajout interdit après clôture',allocation,position+100,"
                "creator_id,updated_by_id,clock_timestamp(),clock_timestamp(),"
                "NULL,NULL,NULL,false,NULL,'' FROM pta_operation "
                "WHERE activity_id=:activity_id ORDER BY position LIMIT 1"
            ),
            {"inserted_id": inserted_id, "activity_id": activity["id"]},
        )
    with Session(planning["auth"].engine) as db:
        assert db.get(Operation, inserted_id) is None
        assert db.get(Activity, activity["id"]).state == "closed"


@pytest.mark.parametrize("failure", ["audit", "constraint", "commit"])
def test_closure_failure_rolls_back_state_and_assignments(
    planning, monkeypatch, failure
):
    activity, _request, version = settled_activity(planning)
    original = planning["auth"].business_audit

    def fail(db, action, actor, target, business):
        if action == "activity.closed" and failure == "audit":
            raise RuntimeError("synthetic closure audit failure")
        result = original(db, action, actor, target, business)
        if action == "activity.closed" and failure == "constraint":
            db.execute(
                text(
                    "INSERT INTO mjl_ownership_context(id,created_at) "
                    "VALUES ('BAD',clock_timestamp())"
                )
            )
        if action == "activity.closed" and failure == "commit":
            db.info["fail_closure_commit"] = True
        return result

    monkeypatch.setattr(planning["auth"], "business_audit", fail)
    if failure == "commit":
        original_commit = SessionTransaction.commit

        def fail_commit(transaction, *args, **kwargs):
            if transaction.session.info.pop("fail_closure_commit", False):
                raise IntegrityError(
                    "synthetic closure commit failure", {}, Exception()
                )
            return original_commit(transaction, *args, **kwargs)

        monkeypatch.setattr(SessionTransaction, "commit", fail_commit)
    if failure == "audit":
        with pytest.raises(RuntimeError, match="synthetic closure audit failure"):
            post(
                planning["agent"],
                close_path(activity),
                {"expected_version": version},
            )
    else:
        assert (
            post(
                planning["agent"],
                close_path(activity),
                {"expected_version": version},
            ).status_code
            == 503
        )
    with Session(planning["auth"].engine) as db:
        stored = db.get(Activity, activity["id"])
        assert stored.state == "approved"
        assert stored.closed_at is None
        assert db.scalar(
            select(ActivityAssignment.id).where(
                ActivityAssignment.activity_id == activity["id"],
                ActivityAssignment.ended_at.is_(None),
            )
        )
        assert (
            db.scalar(
                select(Audit.id).where(
                    Audit.action == "activity.closed", Audit.target == activity["id"]
                )
            )
            is None
        )


def test_duplicate_closure_serializes_to_one_winner(planning):
    activity, _request, version = settled_activity(planning)

    def close():
        return post(
            planning["agent"], close_path(activity), {"expected_version": version}
        )

    first, second = ordered_advisory_race(planning["auth"], close, close)
    assert (first.status_code, second.status_code) == (200, 403)
    with Session(planning["auth"].engine) as db:
        assert (
            db.scalar(
                select(Audit.id).where(
                    Audit.action == "activity.closed",
                    Audit.target == activity["id"],
                )
            )
            is not None
        )


@pytest.mark.parametrize(
    "competing",
    ["operation", "confirmation", "reversement", "amendment", "assignment"],
)
def test_closure_serializes_before_adjacent_mutations(planning, competing):
    activity, request, version = settled_activity(planning)
    execution = (
        planning["agent"].get(f"/api/v1/activities/{activity['id']}/execution").json()
    )
    operation = execution["tasks"][0]

    def close():
        return post(
            planning["agent"], close_path(activity), {"expected_version": version}
        )

    if competing == "operation":

        def mutate():
            return patch(
                planning["agent"],
                f"/api/v1/activities/{activity['id']}/tasks/"
                f"{operation['id']}/execution",
                {
                    "action": "record",
                    "expected_version": version,
                    "expected_approved_revision_id": activity["approved_revision_id"],
                    "actual_spent": operation["actual_spent"],
                    "execution_completed": True,
                    "execution_observation": "Correction concurrente.",
                    "correction_reason": "Vérification de la sérialisation.",
                },
            )
    elif competing == "confirmation":

        def mutate():
            return post(
                planning["agent"],
                f"/api/v1/activities/{activity['id']}/virement-requests/"
                f"{request['id']}/confirmation/corrections/",
                {
                    "expected_version": version,
                    "transfer_date": "2026-10-26",
                    "note": "Correction concurrente",
                    "reason": "Vérification de la sérialisation.",
                },
            )
    elif competing == "reversement":

        def mutate():
            return post(
                planning["agent"],
                reversement_path(activity, request) + "corrections/",
                {
                    "expected_version": version,
                    "return_date": datetime.now(ZoneInfo("Africa/Porto-Novo"))
                    .date()
                    .isoformat(),
                    "note": "Correction concurrente",
                    "reason": "Vérification de la sérialisation.",
                },
            )
    elif competing == "amendment":

        def mutate():
            return post(
                planning["agent"],
                f"/api/v1/activities/{activity['id']}/amendments/",
                {
                    "expected_version": version,
                    "expected_approved_revision_id": activity["approved_revision_id"],
                    "reason": "Modification concurrente synthétique.",
                },
            )
    else:
        agent_id = planning["agent"].get("/api/v1/auth/session").json()["user"]["id"]

        def mutate():
            return put(
                planning["supervisor"],
                f"/api/v1/activities/{activity['id']}/assignments/",
                {"expected_version": version, "agent_ids": [agent_id]},
            )

    closed, denied = ordered_advisory_race(planning["auth"], close, mutate)
    expected_denial = 409 if competing in {"assignment", "reversement"} else 403
    assert (closed.status_code, denied.status_code) == (200, expected_denial)
    if competing == "reversement":
        retried = post(
            planning["agent"],
            reversement_path(activity, request) + "corrections/",
            {
                "expected_version": version + 1,
                "return_date": datetime.now(ZoneInfo("Africa/Porto-Novo"))
                .date()
                .isoformat(),
                "note": "Correction après clôture",
                "reason": "Nouvelle tentative avec la version courante.",
            },
        )
        assert retried.status_code == 201, retried.text
    with Session(planning["auth"].engine) as db:
        stored = db.get(Activity, activity["id"])
        assert stored.state == "closed"
        assert stored.version == version + (2 if competing == "reversement" else 1)
        assert (
            len(
                list(
                    db.scalars(
                        select(Audit.id).where(
                            Audit.action == "activity.closed",
                            Audit.target == activity["id"],
                        )
                    )
                )
            )
            == 1
        )


def test_closure_serializes_with_account_lifecycle(planning):
    activity, request, version = settled_activity(planning)
    agent_id = planning["agent"].get("/api/v1/auth/session").json()["user"]["id"]
    account = next(
        row
        for row in planning["admin"].get("/api/v1/access/users").json()["items"]
        if row["id"] == agent_id
    )
    agent_headers = headers(planning["agent"])
    closed, deactivated = ordered_advisory_race(
        planning["auth"],
        lambda: post(
            planning["agent"], close_path(activity), {"expected_version": version}
        ),
        lambda: planning["admin"].patch(
            f"/api/v1/access/users/{agent_id}",
            headers=headers(planning["admin"]),
            json={"expected_version": account["version"], "deactivate": True},
        ),
    )
    assert (closed.status_code, deactivated.status_code) == (200, 200)
    with Session(planning["auth"].engine) as db:
        assert db.get(Activity, activity["id"]).state == "closed"
        assert db.get(User, agent_id).state == "inactive"
    denied = planning["agent"].post(
        reversement_path(activity, request) + "corrections/",
        headers=agent_headers,
        json={
            "expected_version": version + 1,
            "return_date": "2026-10-29",
            "note": "Tentative depuis un compte désactivé.",
            "reason": "Le compte actif reste obligatoire.",
        },
    )
    assert denied.status_code == 401, denied.text


def test_pta3f_migration_upgrades_clean_predecessor(
    auth_env, monkeypatch, alembic_head
):
    config = Config("alembic.ini")
    base = make_url(os.environ["TEST_DATABASE_URL"])
    canonical_name = "mjl_test_" + uuid4().hex
    admin_engine = create_engine(base, isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as db:
        db.execute(text(f"CREATE DATABASE {canonical_name}"))
    canonical_url = base.set(database=canonical_name).render_as_string(
        hide_password=False
    )
    monkeypatch.setenv("DATABASE_URL", canonical_url)
    command.upgrade(config, "0014_pta3e")
    canonical_engine = create_engine(canonical_url)
    try:
        with canonical_engine.connect() as db:
            canonical_trigger = db.scalar(
                text(
                    "SELECT pg_get_triggerdef(oid) FROM pg_trigger "
                    "WHERE tgname='operation_execution_immutable'"
                )
            )
            canonical_function = db.scalar(
                text(
                    "SELECT pg_get_functiondef("
                    "'pta_preserve_operation_execution()'::regprocedure)"
                )
            )
        command.upgrade(config, "head")
        with canonical_engine.connect() as db:
            assert db.scalar(text("SELECT version_num FROM alembic_version")) == (
                alembic_head
            )
            columns = {row["name"] for row in inspect(db).get_columns("pta_activity")}
            assert {"closed_at", "closed_by_id"} <= columns
            assert db.scalar(text("SELECT count(*) FROM pta_activity")) == 0
    finally:
        canonical_engine.dispose()
        with admin_engine.connect() as db:
            db.execute(text(f"DROP DATABASE {canonical_name} WITH (FORCE)"))
        admin_engine.dispose()
    monkeypatch.setenv("DATABASE_URL", auth_env.url)
    engine = create_engine(auth_env.url)
    try:
        with engine.connect() as db:
            assert db.scalar(text("SELECT version_num FROM alembic_version")) == (
                alembic_head
            )
            assert isinstance(canonical_trigger, str)
            assert isinstance(canonical_function, str)
            assert "INSERT" not in canonical_trigger
            assert "Closed Activity Operation is immutable" not in canonical_function
    finally:
        engine.dispose()


def test_zero_spending_closure_migration_round_trips_clean_predecessor(
    auth_env, monkeypatch
):
    from tests.conftest import reset_database_to_revision

    config = Config("alembic.ini")
    monkeypatch.setenv("DATABASE_URL", auth_env.url)
    reset_database_to_revision(auth_env.url, "0041_reviewer_finance")

    command.upgrade(config, "0042_zero_spending_closure")
    engine = create_engine(auth_env.url)
    try:
        with engine.connect() as db:
            function = db.scalar(
                text(
                    "SELECT pg_get_functiondef("
                    "'pta_validate_activity_closure()'::regprocedure)"
                )
            )
            assert "spent<0" in function.replace(" ", "")
            assert "Invalid zero-spending closure" in function
    finally:
        engine.dispose()

    command.downgrade(config, "0041_reviewer_finance")
    engine = create_engine(auth_env.url)
    try:
        with engine.connect() as db:
            assert db.scalar(text("SELECT version_num FROM alembic_version")) == (
                "0041_reviewer_finance"
            )
            function = db.scalar(
                text(
                    "SELECT pg_get_functiondef("
                    "'pta_validate_activity_closure()'::regprocedure)"
                )
            )
            assert "spent<=0" in function.replace(" ", "")
            assert "Invalid zero-spending closure" not in function
    finally:
        engine.dispose()
    command.upgrade(config, "head")


def test_closure_evidence_refuses_destructive_downgrade(auth_env, monkeypatch):
    config = Config("alembic.ini")
    base = make_url(os.environ["TEST_DATABASE_URL"])
    assert (base.database or "").startswith("mjl_test_")
    database_name = "mjl_test_" + uuid4().hex
    admin_engine = create_engine(base, isolation_level="AUTOCOMMIT")
    engine = None
    database_created = False
    try:
        with admin_engine.connect() as db:
            db.execute(text(f"CREATE DATABASE {database_name}"))
        database_created = True
        database_url = base.set(database=database_name).render_as_string(
            hide_password=False
        )
        monkeypatch.setenv("DATABASE_URL", database_url)
        command.upgrade(config, "0015_pta3f")
        engine = create_engine(database_url)
        target = str(uuid4())
        with engine.begin() as db:
            db.execute(
                text(
                    "INSERT INTO auth_audit "
                    "(occurred_at,action,actor,target,outcome,request_id) VALUES "
                    "(clock_timestamp(),'activity.closed','migration-fixture',"
                    ":target,'ok',:request_id)"
                ),
                {"target": target, "request_id": str(uuid4())},
            )
        with pytest.raises(Exception, match="Refusing destructive PTA-3F downgrade"):
            command.downgrade(config, "0014_pta3e")
        with engine.connect() as db:
            assert db.scalar(text("SELECT version_num FROM alembic_version")) == (
                "0015_pta3f"
            )
            assert (
                db.scalar(
                    text(
                        "SELECT count(*) FROM auth_audit "
                        "WHERE action='activity.closed' AND target=:target"
                    ),
                    {"target": target},
                )
                == 1
            )
    finally:
        if engine is not None:
            engine.dispose()
        if database_created:
            with admin_engine.connect() as db:
                db.execute(text(f"DROP DATABASE {database_name} WITH (FORCE)"))
        admin_engine.dispose()


def test_closure_schema_guard_rejects_function_drift(planning):
    activity, _request, version = settled_activity(planning)
    with planning["auth"].engine.begin() as db:
        original = db.scalar(
            text(
                "SELECT pg_get_functiondef("
                "'pta_validate_activity_closure()'::regprocedure)"
            )
        )
        assert isinstance(original, str)
        db.execute(
            text(
                "CREATE OR REPLACE FUNCTION pta_validate_activity_closure() "
                "RETURNS trigger LANGUAGE plpgsql AS "
                "$$ BEGIN RETURN NEW; END $$"
            )
        )
    try:
        response = post(
            planning["agent"], close_path(activity), {"expected_version": version}
        )
        assert response.status_code == 409
        assert response.json()["code"] == "eligibility_unverified"
    finally:
        with planning["auth"].engine.begin() as db:
            db.execute(text(original))
    with Session(planning["auth"].engine) as db:
        stored = db.get(Activity, activity["id"])
        assert stored.state == "approved"
        assert stored.closed_at is None
