# ruff: noqa: F401, F811
import os
from datetime import datetime
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session, SessionTransaction

from app.auth.models import Audit
from app.controllers.authentication import AuthError
from app.planning.core.models import ReversementDeclaration, VirementConfirmation
from app.planning.finance.reversement import required_amount
from tests.auth.test_access import headers
from tests.execution.test_execution import approved_execution_activity
from tests.execution.test_virement import (
    approved_virement,
    submit_virement,
    virement_collection,
)
from tests.planning.test_planning import (
    admin,
    assign_agents,
    ordered_advisory_race,
    planning,
    post,
)


def confirmed_virement(
    clients, *, amounts=(80_000, 120_000), allocations=(100_000, 200_000)
):
    activity, source, request = approved_virement(
        clients, amounts=amounts, allocations=allocations
    )
    confirmation_path = f"{virement_collection(activity)}{request['id']}/confirmation/"
    confirmation = post(
        clients["agent"],
        confirmation_path,
        {
            "expected_version": request["activity_version"],
            "transfer_date": "2026-10-27",
            "note": "Virement externe TEST",
        },
    )
    assert confirmation.status_code == 201, confirmation.text
    return activity, source, request, confirmation.json(), confirmation_path


def reversement_path(activity, request):
    return f"{virement_collection(activity)}{request['id']}/reversement/"


def test_approved_reversement_request_remains_usable_after_transfer(planning):
    from tests.planning.test_transfers import approve_transfer

    activity, _source, virement, confirmation, _ = confirmed_virement(planning)
    request_path = f"/api/v1/activities/{activity['id']}/reversement-requests/"
    submitted = post(
        planning["agent"],
        request_path,
        {
            "expected_version": confirmation["activity_version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
        },
    )
    assert submitted.status_code == 201, submitted.text
    review_path = f"{request_path}{submitted.json()['id']}/decisions/"
    prevalidated = post(
        planning["supervisor"],
        review_path,
        {
            "expected_version": submitted.json()["activity_version"],
            "decision": "prevalidate",
        },
    )
    assert prevalidated.status_code == 201, prevalidated.text
    approved_request = post(
        planning["validator"],
        review_path,
        {
            "expected_version": prevalidated.json()["activity_version"],
            "decision": "approve",
        },
    )
    assert approved_request.status_code == 201, approved_request.text
    current = planning["agent"].get(f"/api/v1/activities/{activity['id']}/").json()
    target_year = int(current["placement_year"]) + 1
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
    transfer = post(
        planning["agent"],
        f"/api/v1/activities/{activity['id']}/transfers/",
        {
            "expected_version": current["version"],
            "expected_approved_revision_id": current["approved_revision_id"],
            "target_pta_id": destination["id"],
            "reason": "Reporter la période sans changer les dépenses réalisées.",
            "planned_start": current["planned_start"],
            "planned_end": f"{target_year}-12-31",
            "tasks": [
                {
                    "id": task["id"],
                    "planned_start": task["planned_start"],
                    "planned_end": task["planned_end"],
                    "subtasks": [
                        {
                            "id": child["id"],
                            "planned_start": child["planned_start"],
                            "planned_end": child["planned_end"],
                        }
                        for child in task["subtasks"]
                    ],
                }
                for task in current["tasks"]
            ],
        },
    )
    assert transfer.status_code == 201, transfer.text
    moved = approve_transfer(planning, current, transfer.json())
    closed = post(
        planning["agent"],
        f"/api/v1/activities/{activity['id']}/closure/",
        {"expected_version": moved["version"]},
    )
    assert closed.status_code == 200, closed.text
    declared = post(
        planning["agent"],
        reversement_path(activity, virement),
        {
            "expected_version": closed.json()["version"],
            "return_date": datetime.now(ZoneInfo("Africa/Porto-Novo"))
            .date()
            .isoformat(),
            "note": "Reversement après transfert",
        },
    )
    assert declared.status_code == 201, declared.text
    assert declared.json()["returned_amount"] == approved_request.json()["amount"]


@pytest.mark.parametrize("prevalidate", [False, True])
def test_request_cancellation_audits_actual_review_state(planning, prevalidate):
    activity, _source, _request, confirmation, _path = confirmed_virement(planning)
    path = f"/api/v1/activities/{activity['id']}/reversement-requests/"
    submitted = post(
        planning["agent"],
        path,
        {
            "expected_version": confirmation["activity_version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
        },
    )
    assert submitted.status_code == 201, submitted.text
    request = submitted.json()
    if prevalidate:
        reviewed = post(
            planning["supervisor"],
            f"{path}{request['id']}/decisions/",
            {
                "expected_version": request["activity_version"],
                "decision": "prevalidate",
            },
        )
        assert reviewed.status_code == 201, reviewed.text
        request = reviewed.json()
    cancelled = post(
        planning["agent"],
        f"{path}{request['id']}/cancellation/",
        {"expected_version": request["activity_version"], "reason": "Nouvelle demande"},
    )
    assert cancelled.status_code == 201, cancelled.text
    assert cancelled.json()["state"] == "cancelled"
    with Session(planning["auth"].engine) as db:
        audit = db.scalar(
            select(Audit).where(
                Audit.action == "reversement.cancel", Audit.target == request["id"]
            )
        )
        assert audit is not None
        assert audit.business["before_state"] == (
            "prevalidated" if prevalidate else "submitted"
        )
        assert audit.business["after_state"] == "cancelled"


def test_agent_declares_exact_reversement_and_corrects_history(planning):
    activity, _source, request, confirmation, _confirmation_path = confirmed_virement(
        planning
    )
    detail = planning["supervisor"].get(
        f"{virement_collection(activity)}{request['id']}/"
    )
    assert detail.status_code == 200, detail.text
    assert detail.json()["reversement"] == {
        "required_amount": "100000",
        "declared_amount": "0",
        "status": "required",
        "current_declaration": None,
        "allowed_actions": ["read"],
    }

    path = reversement_path(activity, request)
    declared = post(
        planning["agent"],
        path,
        {
            "expected_version": confirmation["activity_version"],
            "return_date": "2026-10-28",
            "note": "REVERSEMENT-001",
        },
    )
    assert declared.status_code == 201, declared.text
    assert declared.headers["location"] == f"http://localhost{path}"
    assert declared.json()["returned_amount"] == "100000"
    assert declared.json()["revision"] == 1
    assert "actor_id" not in declared.json()

    corrected = post(
        planning["agent2"],
        path + "corrections/",
        {
            "expected_version": declared.json()["activity_version"],
            "return_date": "2026-10-29",
            "note": "REVERSEMENT-002",
            "reason": "Correction de la date et de la référence.",
        },
    )
    assert corrected.status_code == 201, corrected.text
    assert "actor_id" not in corrected.json()
    assert corrected.headers["location"] == f"http://localhost{path}"
    assert corrected.json()["revision"] == 2
    assert corrected.json()["confirmation_id"] == confirmation["id"]

    history = planning["validator"].get(path + "history/")
    assert history.status_code == 200, history.text
    assert history.json()["count"] == 2
    assert [row["revision"] for row in history.json()["data"]] == [2, 1]
    assert [row["actor_name"] for row in history.json()["data"]] == [
        "Test User",
        "Test User",
    ]
    assert history.json()["data"][1]["note"] == "REVERSEMENT-001"

    current = (
        planning["agent"].get(f"{virement_collection(activity)}{request['id']}/").json()
    )
    assert current["reversement"]["status"] == "declared"
    assert current["reversement"]["declared_amount"] == "100000"
    assert current["reversement"]["allowed_actions"] == ["read", "correct"]
    assert "correct_confirmation" not in current["allowed_actions"]
    assert planning["validator"].get(path + "history/?limit=101").status_code == 422


def test_reversement_history_has_absolute_bidirectional_cursor_links(planning):
    activity, _source, request, confirmation, _ = confirmed_virement(planning)
    path = reversement_path(activity, request)
    current_version = confirmation["activity_version"]
    for revision in range(1, 4):
        target = path if revision == 1 else path + "corrections/"
        body = {
            "expected_version": current_version,
            "return_date": "2026-10-28",
            "note": f"Référence {revision}",
        }
        if revision > 1:
            body["reason"] = f"Correction {revision}."
        response = post(planning["agent"], target, body)
        assert response.status_code == 201, response.text
        current_version = response.json()["activity_version"]

    first = planning["validator"].get(path + "history/?limit=1").json()
    assert [row["revision"] for row in first["data"]] == [3]
    assert first["next"].startswith("http://localhost/api/v1/")
    assert first["previous"] is None
    second = planning["validator"].get(first["next"]).json()
    assert [row["revision"] for row in second["data"]] == [2]
    assert second["next"].startswith("http://localhost/api/v1/")
    assert second["previous"].startswith("http://localhost/api/v1/")
    third = planning["validator"].get(second["next"]).json()
    assert [row["revision"] for row in third["data"]] == [1]
    assert third["next"] is None
    back_to_second = planning["validator"].get(third["previous"]).json()
    assert [row["revision"] for row in back_to_second["data"]] == [2]
    assert back_to_second["next"].startswith("http://localhost/api/v1/")
    back_to_first = planning["validator"].get(back_to_second["previous"]).json()
    assert [row["revision"] for row in back_to_first["data"]] == [3]
    assert back_to_first["previous"] is None


def test_reversement_formula_and_large_exact_xof(planning):
    assert required_amount({"allocation": "3000000"}, 2_700_000) == 300_000
    assert required_amount({"allocation": "3000000"}, 3_000_000) == 0
    with pytest.raises(AuthError, match="financial_insufficiency_unresolved"):
        required_amount({"allocation": "3000000"}, 3_000_001)

    activity, _source, request, confirmation, _ = confirmed_virement(
        planning,
        amounts=(4_000_000_000, 5_000_000_000),
        allocations=(4_100_000_000, 5_400_000_000),
    )
    maximum = "é" * 4000
    declared = post(
        planning["agent"],
        reversement_path(activity, request),
        {
            "expected_version": confirmation["activity_version"],
            "return_date": "2026-10-28",
            "note": maximum,
        },
    )
    assert declared.status_code == 201, declared.text
    assert declared.json()["returned_amount"] == "500000000"
    corrected = post(
        planning["agent2"],
        reversement_path(activity, request) + "corrections/",
        {
            "expected_version": declared.json()["activity_version"],
            "return_date": "2026-10-29",
            "note": None,
            "reason": maximum,
        },
    )
    assert corrected.status_code == 201, corrected.text
    assert corrected.json()["correction_reason"] == maximum


def test_zero_reversement_is_settled_without_declaration(planning):
    activity, _source, request, confirmation, _ = confirmed_virement(
        planning,
        amounts=(100_000, 200_000),
        allocations=(100_000, 200_000),
    )
    detail = (
        planning["agent"].get(f"{virement_collection(activity)}{request['id']}/").json()
    )
    assert detail["reversement"] == {
        "required_amount": "0",
        "declared_amount": "0",
        "status": "not_required",
        "current_declaration": None,
        "allowed_actions": ["read"],
    }
    rejected = post(
        planning["agent"],
        reversement_path(activity, request),
        {
            "expected_version": confirmation["activity_version"],
            "return_date": "2026-10-28",
            "note": None,
        },
    )
    assert rejected.status_code == 409
    assert rejected.json()["code"] == "reversement_not_required"
    with Session(planning["auth"].engine) as db:
        assert db.scalar(select(ReversementDeclaration.id)) is None
        assert (
            db.scalar(select(Audit.id).where(Audit.action.like("reversement.%")))
            is None
        )


def test_reversement_rejects_client_amount_role_dates_and_noop(planning):
    activity, _source, request, confirmation, _ = confirmed_virement(planning)
    path = reversement_path(activity, request)
    body = {
        "expected_version": confirmation["activity_version"],
        "return_date": "2026-10-28",
        "note": "TEST",
    }
    assert post(planning["agent"], path, {**body, "amount": "1"}).status_code == 422
    assert (
        post(planning["agent"], path, {**body, "return_date": "2026-10-26"}).status_code
        == 422
    )
    assert (
        post(planning["agent"], path, {**body, "return_date": "2999-01-01"}).status_code
        == 422
    )
    declared = post(planning["agent"], path, body)
    assert declared.status_code == 201, declared.text
    unchanged = post(
        planning["agent2"],
        path + "corrections/",
        {
            **body,
            "expected_version": declared.json()["activity_version"],
            "reason": "Aucun changement.",
        },
    )
    assert unchanged.status_code == 409
    assert unchanged.json()["code"] == "reversement_unchanged"


def test_reversement_enforces_roles_origin_scope_and_active_session(planning):
    activity, _source, request, confirmation, _ = confirmed_virement(planning)
    other_activity = approved_execution_activity(planning)
    path = reversement_path(activity, request)
    body = {
        "expected_version": confirmation["activity_version"],
        "return_date": "2026-10-28",
        "note": "TEST",
    }
    assert post(planning["supervisor"], path, body).status_code == 403
    assert post(planning["validator"], path, body).status_code == 403
    assert post(planning["admin"], path, body).status_code == 403
    assert planning["agent"].post(path, json=body).status_code in {401, 403}
    wrong_origin = headers(planning["agent"])
    wrong_origin["Origin"] = "https://attacker.invalid"
    assert (
        planning["agent"].post(path, headers=wrong_origin, json=body).status_code == 403
    )
    assert (
        post(
            planning["agent"],
            f"{virement_collection(activity)}not-a-request/reversement/",
            body,
        ).status_code
        == 404
    )
    foreign = post(
        planning["agent"],
        f"{virement_collection(other_activity)}{request['id']}/reversement/",
        {**body, "expected_version": other_activity["version"]},
    )
    assert foreign.status_code == 404
    assert other_activity["id"] != activity["id"]


def test_reversement_rejects_already_inactive_agent(planning):
    activity, _source, request, confirmation, _ = confirmed_virement(planning)
    current = planning["agent"].get(f"/api/v1/activities/{activity['id']}/").json()
    assign_agents(planning, current, planning["agent"])
    account = next(
        row
        for row in planning["admin"].get("/api/v1/access/users").json()["items"]
        if row["email"] == "agent2@example.test"
    )
    revoked_headers = headers(planning["agent2"])
    deactivated = planning["admin"].patch(
        f"/api/v1/access/users/{account['id']}",
        headers=headers(planning["admin"]),
        json={"expected_version": account["version"], "deactivate": True},
    )
    assert deactivated.status_code == 200, deactivated.text
    assert (
        planning["agent2"]
        .post(
            reversement_path(activity, request),
            headers=revoked_headers,
            json={
                "expected_version": confirmation["activity_version"],
                "return_date": "2026-10-28",
                "note": None,
            },
        )
        .status_code
        == 401
    )


def test_reversement_requires_approved_virement_and_current_confirmation(planning):
    activity, _source, unapproved = submit_virement(planning)
    body = {
        "expected_version": unapproved["activity_version"],
        "return_date": "2026-10-28",
        "note": None,
    }
    rejected = post(planning["agent"], reversement_path(activity, unapproved), body)
    assert rejected.status_code == 409
    assert rejected.json()["code"] == "virement_not_approved"

    approved_activity, _source, approved = approved_virement(planning)
    missing = post(
        planning["agent"],
        reversement_path(approved_activity, approved),
        {
            "expected_version": approved["activity_version"],
            "return_date": "2026-10-28",
            "note": None,
        },
    )
    assert missing.status_code == 409
    assert missing.json()["code"] == "virement_confirmation_required"


def test_reversement_rechecks_locked_financial_and_latest_confirmation_basis(
    planning, monkeypatch
):
    activity, _source, request, confirmation, confirmation_path = confirmed_virement(
        planning
    )
    import app.planning.finance.virement as virement_module

    original_basis = virement_module.verified_financial_basis

    def stale_spending(db, item, *, lock=False):
        total, operations, authors = original_basis(db, item, lock=lock)
        return total + 1, operations, authors

    monkeypatch.setattr(virement_module, "verified_financial_basis", stale_spending)
    stale = post(
        planning["agent"],
        reversement_path(activity, request),
        {
            "expected_version": confirmation["activity_version"],
            "return_date": "2026-10-28",
            "note": None,
        },
    )
    assert stale.status_code == 409
    assert stale.json()["code"] == "virement_not_settled"
    monkeypatch.setattr(virement_module, "verified_financial_basis", original_basis)

    corrected = post(
        planning["agent2"],
        confirmation_path + "corrections/",
        {
            "expected_version": confirmation["activity_version"],
            "transfer_date": "2026-10-28",
            "note": "Confirmation actuelle",
            "reason": "Correction avant reversement.",
        },
    )
    assert corrected.status_code == 201, corrected.text

    import app.controllers.activity_settlements as settlement_controller

    original_current = settlement_controller.current_confirmation

    def stale_confirmation(db, request_id, *, lock=False):
        statement = select(VirementConfirmation).where(
            VirementConfirmation.id == confirmation["id"]
        )
        if lock:
            statement = statement.with_for_update()
        return db.scalar(statement)

    monkeypatch.setattr(
        settlement_controller, "current_confirmation", stale_confirmation
    )
    rejected = post(
        planning["agent"],
        reversement_path(activity, request),
        {
            "expected_version": corrected.json()["activity_version"],
            "return_date": "2026-10-29",
            "note": None,
        },
    )
    assert rejected.status_code == 503
    monkeypatch.setattr(settlement_controller, "current_confirmation", original_current)
    with Session(planning["auth"].engine) as db:
        assert db.scalar(select(ReversementDeclaration.id)) is None


def test_reversement_is_immutable_serialized_and_freezes_confirmation(planning):
    activity, _source, request, confirmation, confirmation_path = confirmed_virement(
        planning
    )
    path = reversement_path(activity, request)
    body = {
        "expected_version": confirmation["activity_version"],
        "return_date": "2026-10-28",
        "note": None,
    }
    responses = ordered_advisory_race(
        planning["auth"],
        lambda: post(planning["agent"], path, body),
        lambda: post(planning["agent2"], path, body),
    )
    assert sorted(response.status_code for response in responses) == [201, 409]
    winner = next(
        response.json() for response in responses if response.status_code == 201
    )

    frozen = post(
        planning["agent"],
        confirmation_path + "corrections/",
        {
            "expected_version": winner["activity_version"],
            "transfer_date": "2026-10-28",
            "note": "Correction tardive",
            "reason": "Tentative après reversement.",
        },
    )
    assert frozen.status_code == 409
    assert frozen.json()["code"] == "confirmation_frozen"

    with Session(planning["auth"].engine) as db:
        declaration = db.scalar(select(ReversementDeclaration))
        assert declaration
        declaration_id = declaration.id
    with pytest.raises(DBAPIError), Session(planning["auth"].engine) as db, db.begin():
        db.execute(
            text("UPDATE pta_reversement_declaration SET amount=1 WHERE id=:id"),
            {"id": declaration_id},
        )
    with pytest.raises(DBAPIError), Session(planning["auth"].engine) as db, db.begin():
        db.execute(
            text(
                "INSERT INTO pta_virement_confirmation"
                "(id,activity_id,request_id,revision,amount,transfer_date,note,"
                "actor_id,recorded_at,correction_reason) "
                "SELECT 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',activity_id,"
                "request_id,revision+1,amount,transfer_date,NULL,actor_id,"
                "recorded_at+interval '1 second','Correction directe' "
                "FROM pta_virement_confirmation WHERE id=:id"
            ),
            {"id": confirmation["id"]},
        )


def test_reversement_openapi_has_only_three_responsibilities(planning):
    paths = planning["agent"].app.openapi()["paths"]
    base = "/api/v1/activities/{identifier}/virement-requests/{request_id}/reversement/"
    assert set(paths[base]) == {"post"}
    assert set(paths[base + "corrections/"]) == {"post"}
    assert set(paths[base + "history/"]) == {"get"}
    schemas = planning["agent"].app.openapi()["components"]["schemas"]
    assert schemas["ReversementDeclaration"]["additionalProperties"] is False
    assert schemas["ReversementCorrection"]["additionalProperties"] is False


def test_reversement_schema_guard_and_destructive_downgrade(planning, auth_env):
    with planning["auth"].engine.connect() as db:
        transaction = db.begin()
        db.execute(
            text(
                "CREATE OR REPLACE FUNCTION pta_preserve_reversement_declaration() "
                "RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RETURN OLD; END $$"
            )
        )
        with pytest.raises(AuthError, match="eligibility_unverified"):
            planning["auth"].environment_verified(db)
        transaction.rollback()

    activity, _source, request, confirmation, _ = confirmed_virement(planning)
    declared = post(
        planning["agent"],
        reversement_path(activity, request),
        {
            "expected_version": confirmation["activity_version"],
            "return_date": "2026-10-28",
            "note": None,
        },
    )
    assert declared.status_code == 201, declared.text
    planning["auth"].engine.dispose()
    with pytest.raises(
        Exception,
        match=(
            "Reviewer eligibility repair is irreversible|"
            "Refusing destructive PTA-3E downgrade"
        ),
    ):
        command.downgrade(Config("alembic.ini"), "0013_pta3d")
    engine = create_engine(auth_env.url)
    try:
        with engine.connect() as db:
            assert db.scalar(text("SELECT version_num FROM alembic_version")) == (
                "0046_merge_activity_workflows"
            )
    finally:
        engine.dispose()


@pytest.mark.parametrize("failure", ["audit", "constraint", "commit"])
def test_reversement_failure_rolls_back_all_effects(planning, monkeypatch, failure):
    activity, _source, request, confirmation, _ = confirmed_virement(planning)
    path = reversement_path(activity, request)
    with planning["auth"].engine.connect() as db:
        before = db.execute(
            text(
                "SELECT version,"
                "(SELECT count(*) FROM pta_reversement_declaration "
                "WHERE activity_id=:id),"
                "(SELECT count(*) FROM auth_audit "
                "WHERE action LIKE 'reversement.%' "
                "AND business->>'activity_id'=:id) "
                "FROM pta_activity WHERE id=:id"
            ),
            {"id": activity["id"]},
        ).one()
    original = planning["auth"].business_audit

    def inject_failure(db, action, *args, **kwargs):
        if action == "reversement.declared" and failure == "audit":
            raise RuntimeError("synthetic reversement audit failure")
        result = original(db, action, *args, **kwargs)
        if action == "reversement.declared" and failure == "constraint":
            db.execute(
                text(
                    "INSERT INTO mjl_ownership_context(id,created_at) "
                    "VALUES ('BAD',clock_timestamp())"
                )
            )
        if action == "reversement.declared" and failure == "commit":
            db.info["fail_reversement_commit"] = True
        return result

    monkeypatch.setattr(planning["auth"], "business_audit", inject_failure)
    if failure == "commit":
        original_commit = SessionTransaction.commit

        def fail_commit(transaction, *args, **kwargs):
            if transaction.session.info.pop("fail_reversement_commit", False):
                raise IntegrityError(
                    "synthetic reversement commit failure", {}, Exception()
                )
            return original_commit(transaction, *args, **kwargs)

        monkeypatch.setattr(SessionTransaction, "commit", fail_commit)

    body = {
        "expected_version": confirmation["activity_version"],
        "return_date": "2026-10-28",
        "note": None,
    }
    if failure == "audit":
        with pytest.raises(RuntimeError, match="synthetic reversement audit failure"):
            post(planning["agent"], path, body)
    else:
        assert post(planning["agent"], path, body).status_code == 503
    with planning["auth"].engine.connect() as db:
        after = db.execute(
            text(
                "SELECT version,"
                "(SELECT count(*) FROM pta_reversement_declaration "
                "WHERE activity_id=:id),"
                "(SELECT count(*) FROM auth_audit "
                "WHERE action LIKE 'reversement.%' "
                "AND business->>'activity_id'=:id) "
                "FROM pta_activity WHERE id=:id"
            ),
            {"id": activity["id"]},
        ).one()
    assert after == before


def test_deactivation_serializes_before_reversement(planning):
    activity, _source, request, confirmation, _ = confirmed_virement(planning)
    current = planning["agent"].get(f"/api/v1/activities/{activity['id']}/").json()
    assign_agents(planning, current, planning["agent"])
    account = next(
        row
        for row in planning["admin"].get("/api/v1/access/users").json()["items"]
        if row["email"] == "agent2@example.test"
    )
    deactivated, denied = ordered_advisory_race(
        planning["auth"],
        lambda: planning["admin"].patch(
            f"/api/v1/access/users/{account['id']}",
            headers=headers(planning["admin"]),
            json={"expected_version": account["version"], "deactivate": True},
        ),
        lambda: post(
            planning["agent2"],
            reversement_path(activity, request),
            {
                "expected_version": confirmation["activity_version"],
                "return_date": "2026-10-28",
                "note": None,
            },
        ),
    )
    assert (deactivated.status_code, denied.status_code) == (200, 401)
    with Session(planning["auth"].engine) as db:
        assert db.scalar(select(ReversementDeclaration.id)) is None


def test_confirmation_correction_commits_before_fresh_reversement(planning):
    activity, _source, request, confirmation, confirmation_path = confirmed_virement(
        planning
    )
    corrected = post(
        planning["agent2"],
        confirmation_path + "corrections/",
        {
            "expected_version": confirmation["activity_version"],
            "transfer_date": "2026-10-28",
            "note": "Confirmation corrigée",
            "reason": "Correction avant reversement.",
        },
    )
    assert corrected.status_code == 201, corrected.text
    declared = post(
        planning["agent"],
        reversement_path(activity, request),
        {
            "expected_version": corrected.json()["activity_version"],
            "return_date": "2026-10-29",
            "note": None,
        },
    )
    assert declared.status_code == 201, declared.text
    assert declared.json()["confirmation_id"] == corrected.json()["id"]


@pytest.mark.parametrize("first", ["reversement", "confirmation"])
def test_confirmation_correction_and_reversement_have_one_serial_winner(
    planning, first
):
    activity, _source, request, confirmation, confirmation_path = confirmed_virement(
        planning
    )

    def declaration():
        return post(
            planning["agent"],
            reversement_path(activity, request),
            {
                "expected_version": confirmation["activity_version"],
                "return_date": "2026-10-29",
                "note": None,
            },
        )

    def correction():
        return post(
            planning["agent2"],
            confirmation_path + "corrections/",
            {
                "expected_version": confirmation["activity_version"],
                "transfer_date": "2026-10-28",
                "note": "Correction concurrente",
                "reason": "Correction concurrente avant reversement.",
            },
        )

    responses = ordered_advisory_race(
        planning["auth"],
        declaration if first == "reversement" else correction,
        correction if first == "reversement" else declaration,
    )
    assert [response.status_code for response in responses] == [201, 409]
    with Session(planning["auth"].engine) as db:
        declarations = list(db.scalars(select(ReversementDeclaration)))
    assert len(declarations) == (1 if first == "reversement" else 0)


def test_clean_pta3d_predecessor_upgrades_to_current_reversement_schema(
    auth_env, monkeypatch, alembic_head
):
    config = Config("alembic.ini")
    base = make_url(os.environ["TEST_DATABASE_URL"])
    database_name = "mjl_test_" + uuid4().hex
    admin_engine = create_engine(base, isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as db:
        db.execute(text(f"CREATE DATABASE {database_name}"))
    database_url = base.set(database=database_name).render_as_string(
        hide_password=False
    )
    monkeypatch.setenv("DATABASE_URL", database_url)
    command.upgrade(config, "0013_pta3d")
    candidate = create_engine(database_url)
    try:
        with candidate.connect() as db:
            assert db.scalar(text("SELECT version_num FROM alembic_version")) == (
                "0013_pta3d"
            )
            assert "pta_reversement_declaration" not in inspect(db).get_table_names()
        command.upgrade(config, "head")
        with candidate.connect() as db:
            assert db.scalar(text("SELECT version_num FROM alembic_version")) == (
                alembic_head
            )
            assert (
                db.scalar(text("SELECT count(*) FROM pta_reversement_declaration")) == 0
            )
    finally:
        candidate.dispose()
        with admin_engine.connect() as db:
            db.execute(text(f"DROP DATABASE {database_name} WITH (FORCE)"))
        admin_engine.dispose()
        monkeypatch.setenv("DATABASE_URL", auth_env.url)
