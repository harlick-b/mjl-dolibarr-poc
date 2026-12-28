# ruff: noqa: F401, F811
from copy import deepcopy

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.auth.models import User
from app.planning.core.models import ActivityRevision, Operation
from app.planning.core.service import fingerprint
from tests.execution.test_virement import (
    approved_disbursement,
    approved_virement,
    virement_collection,
)
from tests.planning.test_planning import (
    admin,
    login_existing,
    ordered_advisory_race,
    planning,
    post,
)
from tests.reports.test_fiche import fiche_path, pdf_text


def test_payment_can_finish_during_correction_draft_but_then_blocks_submission(
    planning,
):
    activity, source, payment = approved_virement(planning)
    path = f"/api/v1/activities/{activity['id']}"
    opened = post(
        planning["agent"],
        f"{path}/amendments/",
        {
            "expected_version": payment["activity_version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "reason": "Facture à vérifier.",
            "expense_changes": [
                {"task_id": activity["tasks"][0]["id"], "amount": "70000"}
            ],
        },
    )
    assert opened.status_code == 201, opened.text
    confirmation = post(
        planning["agent"],
        f"{path}/virement-requests/{payment['id']}/confirmation/",
        {
            "expected_version": opened.json()["version"],
            "transfer_date": "2026-10-28",
        },
    )
    assert confirmation.status_code == 201, confirmation.text
    submitted = post(
        planning["agent"],
        f"{path}/submissions/",
        {
            "expected_version": confirmation.json()["activity_version"],
        },
    )
    assert submitted.status_code == 409, submitted.text
    assert submitted.json()["code"] == "correction_after_transfer"
    cancelled = post(
        planning["agent"],
        f"{path}/amendments/{opened.json()['amendment']['id']}/cancellation/",
        {
            "expected_version": confirmation.json()["activity_version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "reason": "Virement effectué, abandon de la correction.",
        },
    )
    assert cancelled.status_code == 200, cancelled.text


def test_correction_submission_cancels_approved_untransferred_payment(planning):
    activity, source, payment = approved_virement(planning)
    path = f"/api/v1/activities/{activity['id']}"
    opened = post(
        planning["agent"],
        f"{path}/amendments/",
        {
            "expected_version": payment["activity_version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "reason": "Erreur de saisie de la dépense.",
            "expense_changes": [
                {"task_id": activity["tasks"][0]["id"], "amount": "70000"}
            ],
        },
    )
    assert opened.status_code == 201, opened.text
    before = planning["agent"].get(virement_collection(activity)).json()["data"]
    assert before[0]["state"] == "approved"
    submitted = post(
        planning["agent"],
        f"{path}/submissions/",
        {
            "expected_version": opened.json()["version"],
        },
    )
    assert submitted.status_code == 201, submitted.text
    after = planning["agent"].get(virement_collection(activity)).json()["data"]
    assert after[0]["state"] == "cancelled"
    assert len(after[0]["decisions"]) == 2
    current = planning["agent"].get("/api/v1/dashboard/").json()
    historical = planning["agent"].get("/api/v1/dashboard/?view=period").json()
    assert current["total"]["authorized_transfers"]["value"] == "0"
    assert historical["total"]["authorized_transfers"]["value"] == payment["amount"]
    assert historical["total"]["recorded_spending"]["value"] is None
    details = (
        planning["agent"]
        .get("/api/v1/dashboard/contributions/?view=period&metric=authorized_transfers")
        .json()
    )
    assert details["data"][0]["state"] == "cancelled"
    assert details["data"][0]["metric"]["value"] == payment["amount"]

    assert after[0]["cancellation"]["correction_revision_id"] == submitted.json()["id"]
    returned = post(
        planning["supervisor"],
        f"{path}/revisions/{submitted.json()['id']}/decisions/",
        {
            "expected_version": submitted.json()["activity_version"],
            "decision": "return",
            "reason": "Vérifier la facture.",
        },
    )
    assert returned.status_code == 201, returned.text
    cancelled = post(
        planning["agent"],
        f"{path}/amendments/{opened.json()['amendment']['id']}/cancellation/",
        {
            "expected_version": returned.json()["activity_version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "reason": "La dépense initiale était correcte.",
        },
    )
    assert cancelled.status_code == 200, cancelled.text
    assert (
        planning["agent"].get(f"{path}/execution").json()["spending_total"] == "300000"
    )
    fresh = post(
        planning["agent"],
        f"{path}/virement-requests/",
        {
            "expected_version": cancelled.json()["version"],
            "expected_disbursement_request_id": source["id"],
            "amount": "300000",
        },
    )
    assert fresh.status_code == 201, fresh.text


@pytest.mark.parametrize("confirmation_first", [False, True])
def test_correction_submission_and_confirmation_serialize(planning, confirmation_first):
    activity, _source, payment = approved_virement(planning)
    path = f"/api/v1/activities/{activity['id']}"
    opened = post(
        planning["agent"],
        f"{path}/amendments/",
        {
            "expected_version": payment["activity_version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "reason": "Correction avant paiement.",
            "expense_changes": [
                {"task_id": activity["tasks"][0]["id"], "amount": "70000"}
            ],
        },
    )
    assert opened.status_code == 201, opened.text
    version = opened.json()["version"]

    def submit():
        return post(
            planning["agent"], f"{path}/submissions/", {"expected_version": version}
        )

    def confirm():
        return post(
            planning["agent2"],
            f"{path}/virement-requests/{payment['id']}/confirmation/",
            {
                "expected_version": version,
                "transfer_date": "2026-10-28",
            },
        )

    first, second = ordered_advisory_race(
        planning["auth"],
        confirm if confirmation_first else submit,
        submit if confirmation_first else confirm,
    )
    assert first.status_code == 201, first.text
    assert second.status_code == 409, second.text
    current = planning["agent"].get(f"{path}/virement-requests/").json()["data"][0]
    assert current["state"] == ("approved" if confirmation_first else "cancelled")


@pytest.mark.parametrize("legacy", [False, True])
def test_reviewed_itemized_correction_updates_current_spending_not_old_approval(
    planning,
    legacy,
):
    activity, source, payment = approved_virement(planning)
    if legacy:
        # Reproduce an approved pre-weighting record in this isolated database.
        with Session(planning["auth"].engine) as db, db.begin():
            db.execute(text("ALTER TABLE pta_activity_revision DISABLE TRIGGER USER"))
            revision = db.get(ActivityRevision, activity["approved_revision_id"])
            snapshot = deepcopy(revision.snapshot)
            for task in snapshot["operations"]:
                task.pop("weight", None)
                task.pop("planned_start", None)
                task.pop("planned_end", None)
            snapshot.pop("content_fingerprint", None)
            digest = fingerprint(snapshot)
            snapshot["content_fingerprint"] = digest
            revision.snapshot = snapshot
            revision.fingerprint = digest
            for task in db.scalars(
                select(Operation).where(Operation.activity_id == activity["id"])
            ):
                task.weight_basis_points = None
                task.planned_start = None
                task.planned_end = None
            db.flush()
            db.execute(text("ALTER TABLE pta_activity_revision ENABLE TRIGGER USER"))
    path = f"/api/v1/activities/{activity['id']}"
    task = activity["tasks"][0]
    opened = post(
        planning["agent"],
        f"{path}/amendments/",
        {
            "expected_version": payment["activity_version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "reason": "Montant de la première tâche saisi par erreur.",
            "expense_changes": [{"task_id": task["id"], "amount": "70000"}],
        },
    )
    assert opened.status_code == 201, opened.text
    assert (
        planning["agent"].get(f"{path}/execution").json()["spending_total"] == "300000"
    )
    submitted = post(
        planning["agent"],
        f"{path}/submissions/",
        {
            "expected_version": opened.json()["version"],
        },
    )
    assert submitted.status_code == 201, submitted.text
    revision = submitted.json()
    facts = revision["snapshot"]["expense_correction"]
    assert facts["old_amount"] == "300000"
    assert facts["new_amount"] == "270000"
    assert facts["items"][0]["old_amount"] == "100000"
    revision_id = revision["id"]
    for role, decision in [("supervisor", "prevalidate"), ("validator", "approve")]:
        result = post(
            planning[role],
            f"{path}/revisions/{revision_id}/decisions/",
            {
                "expected_version": revision["activity_version"],
                "decision": decision,
            },
        )
        assert result.status_code == 201, result.text
        revision = result.json()
    current = planning["agent"].get(f"{path}/execution").json()
    assert current["spending_total"] == "270000"
    assert current["tasks"][0]["actual_spent"] == "70000"
    history = planning["agent"].get(f"{path}/history/")
    assert history.status_code == 200, history.text
    approval = next(
        row for row in history.json()["data"] if row["action"] == "activity.approve"
    )
    assert any(
        change["before"] == "100000" and change["after"] == "70000"
        for change in approval["changes"]
    )
    old = planning["agent"].get(f"{path}/disbursement-requests/").json()["data"][0]
    assert old["amount"] == "300000"
    duplicate = post(
        planning["agent"],
        f"{path}/disbursement-requests/",
        {
            "expected_version": current["version"],
            "expected_approved_revision_id": current["approved_revision_id"],
            "amount": "270000",
        },
    )
    assert duplicate.status_code == 409, duplicate.text
    replacement = post(
        planning["agent"],
        f"{path}/virement-requests/",
        {
            "expected_version": current["version"],
            "expected_disbursement_request_id": source["id"],
            "amount": "270000",
        },
    )
    assert replacement.status_code == 201, replacement.text
    payment = replacement.json()
    payment_id = payment["id"]
    for role, decision in [("supervisor", "prevalidate"), ("validator", "approve")]:
        result = post(
            planning[role],
            f"{path}/virement-requests/{payment_id}/decisions/",
            {
                "expected_version": payment["activity_version"],
                "decision": decision,
            },
        )
        assert result.status_code == 201, result.text
        payment = result.json()
    confirmation = post(
        planning["agent"],
        f"{path}/virement-requests/{payment_id}/confirmation/",
        {
            "expected_version": payment["activity_version"],
            "transfer_date": "2026-10-28",
        },
    )
    assert confirmation.status_code == 201, confirmation.text
    payments = planning["agent"].get(f"{path}/virement-requests/").json()["data"]
    replacement = next(row for row in payments if row["id"] == payment_id)
    assert replacement["reversement"]["required_amount"] == "30000"
    closed = post(
        planning["agent"],
        f"{path}/closure/",
        {
            "expected_version": confirmation.json()["activity_version"],
        },
    )
    assert closed.status_code == 200, closed.text
    returned = post(
        planning["agent"],
        f"{path}/virement-requests/{payment_id}/reversement/",
        {
            "expected_version": closed.json()["version"],
            "return_date": "2026-10-28",
        },
    )
    assert returned.status_code == 201, returned.text
    assert returned.json()["returned_amount"] == "30000"
    fiche = planning["agent"].get(fiche_path(activity))
    assert fiche.status_code == 200, fiche.text
    content = pdf_text(fiche)
    assert "Dépenses corrigées" in content
    assert "270 000" in content and "70 000" in content


@pytest.mark.parametrize("zero", [False, True])
def test_partial_authority_and_corrected_zero_remain_recoverable(planning, zero):
    activity, source = approved_disbursement(planning, requested_amount=100000)
    path = f"/api/v1/activities/{activity['id']}"
    changes = [
        {"task_id": activity["tasks"][0]["id"], "amount": "0" if zero else "70000"}
    ]
    if zero:
        changes.append({"task_id": activity["tasks"][1]["id"], "amount": "0"})
    opened = post(
        planning["agent"],
        f"{path}/amendments/",
        {
            "expected_version": source["activity_version"],
            "expected_approved_revision_id": activity["approved_revision_id"],
            "reason": "Correction des justificatifs.",
            "expense_changes": changes,
        },
    )
    assert opened.status_code == 201, opened.text
    version = opened.json()["version"]
    if zero:
        pending = post(
            planning["agent"],
            f"{path}/disbursement-requests/",
            {
                "expected_version": version,
                "expected_approved_revision_id": activity["approved_revision_id"],
                "amount": "200000",
            },
        )
        assert pending.status_code == 201, pending.text
        version = pending.json()["activity_version"]
        blocked = post(
            planning["agent"], f"{path}/submissions/", {"expected_version": version}
        )
        assert blocked.status_code == 409, blocked.text
        assert blocked.json()["code"] == "disbursement_exists"
        detail = planning["agent"].get(path).json()
        assert detail["expense_correction_context"]["disbursement_pending"] is True
        cancelled = post(
            planning["agent"],
            f"{path}/disbursement-requests/{pending.json()['id']}/cancellation/",
            {
                "expected_version": version,
                "reason": "Corriger la dépense avant la demande.",
            },
        )
        assert cancelled.status_code == 201, cancelled.text
        version = cancelled.json()["activity_version"]
    submitted = post(
        planning["agent"],
        f"{path}/submissions/",
        {"expected_version": version},
    )
    assert submitted.status_code == 201, submitted.text
    revision_id = submitted.json()["id"]
    version = submitted.json()["activity_version"]
    for role, decision in [("supervisor", "prevalidate"), ("validator", "approve")]:
        result = post(
            planning[role],
            f"{path}/revisions/{revision_id}/decisions/",
            {
                "expected_version": version,
                "decision": decision,
            },
        )
        assert result.status_code == 201, result.text
        version = result.json()["activity_version"]
    current = planning["agent"].get(f"{path}/execution").json()
    if zero:
        assert current["spending_total"] == "0"
        assert current["realization_status"] == "validated"
        closed = post(
            planning["agent"], f"{path}/closure/", {"expected_version": version}
        )
        assert closed.status_code == 200, closed.text
    else:
        rejected = post(
            planning["agent"],
            f"{path}/disbursement-requests/",
            {
                "expected_version": version,
                "expected_approved_revision_id": current["approved_revision_id"],
                "amount": "270000",
            },
        )
        assert rejected.status_code == 422, rejected.text
        remainder = post(
            planning["agent"],
            f"{path}/disbursement-requests/",
            {
                "expected_version": version,
                "expected_approved_revision_id": current["approved_revision_id"],
                "amount": "170000",
            },
        )
        assert remainder.status_code == 201, remainder.text
        remaining_source = remainder.json()
        for role, decision in [("supervisor", "prevalidate"), ("validator", "approve")]:
            result = post(
                planning[role],
                f"{path}/disbursement-requests/{remaining_source['id']}/decisions/",
                {
                    "expected_version": remaining_source["activity_version"],
                    "decision": decision,
                },
            )
            assert result.status_code == 201, result.text
            remaining_source = result.json()
        version = remaining_source["activity_version"]
        for authorized in [source, remaining_source]:
            result = post(
                planning["agent"],
                f"{path}/virement-requests/",
                {
                    "expected_version": version,
                    "expected_disbursement_request_id": authorized["id"],
                    "amount": authorized["amount"],
                },
            )
            assert result.status_code == 201, result.text
            payment = result.json()
            for role, decision in [
                ("supervisor", "prevalidate"),
                ("validator", "approve"),
            ]:
                result = post(
                    planning[role],
                    f"{path}/virement-requests/{payment['id']}/decisions/",
                    {
                        "expected_version": payment["activity_version"],
                        "decision": decision,
                    },
                )
                assert result.status_code == 201, result.text
                payment = result.json()
            result = post(
                planning["agent"],
                f"{path}/virement-requests/{payment['id']}/confirmation/",
                {
                    "expected_version": payment["activity_version"],
                    "transfer_date": "2026-10-28",
                },
            )
            assert result.status_code == 201, result.text
            version = result.json()["activity_version"]
        closed = post(
            planning["agent"], f"{path}/closure/", {"expected_version": version}
        )
        assert closed.status_code == 200, closed.text


def test_two_subtask_corrections_preserve_original_payment_source(planning):
    activity, source = approved_disbursement(planning, with_subtasks=True)
    path = f"/api/v1/activities/{activity['id']}"
    task = activity["tasks"][0]
    version = source["activity_version"]
    approved_id = activity["approved_revision_id"]
    for amount in ["70000", "60000"]:
        opened = post(
            planning["agent"],
            f"{path}/amendments/",
            {
                "expected_version": version,
                "expected_approved_revision_id": approved_id,
                "reason": "Correction détaillée du justificatif.",
                "expense_changes": [
                    {
                        "task_id": task["id"],
                        "subtask_id": task["subtasks"][0]["id"],
                        "amount": amount,
                    }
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
        revision = submitted.json()
        revision_id = revision["id"]
        for role, decision in [("supervisor", "prevalidate"), ("validator", "approve")]:
            result = post(
                planning[role],
                f"{path}/revisions/{revision_id}/decisions/",
                {
                    "expected_version": revision["activity_version"],
                    "decision": decision,
                },
            )
            assert result.status_code == 201, result.text
            revision = result.json()
        version = revision["activity_version"]
        approved_id = revision_id
        current = planning["agent"].get(f"{path}/execution").json()
        assert current["tasks"][0]["actual_spent"] == amount
        assert current["tasks"][0]["subtasks"][0]["actual_spent"] == amount
    replacement = post(
        planning["agent"],
        f"{path}/virement-requests/",
        {
            "expected_version": version,
            "expected_disbursement_request_id": source["id"],
            "amount": "260000",
        },
    )
    assert replacement.status_code == 201, replacement.text
    assert current["spending_total"] == "260000"


def test_correction_excludes_execution_author_at_both_reviews(planning, auth_env):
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
    revision = submitted.json()
    revision_id = revision["id"]
    author_id = planning["agent2"].get("/api/v1/auth/session").json()["user"]["id"]
    for role, decision in [
        ("AGENT_VERIFICATEUR", "prevalidate"),
        ("VALIDATEUR_DEFINITIF", "approve"),
    ]:
        with Session(planning["auth"].engine) as db, db.begin():
            db.get(User, author_id, with_for_update=True).role = role
        with TestClient(planning["admin"].app, base_url="http://localhost") as reviewer:
            reviewer.app.state.auth.policy = reviewer.app.state.auth.policy.model_copy(
                update={
                    "resend_seconds": 0,
                    "lifecycle_database": reviewer.app.state.auth.engine.url.database,
                }
            )
            login_existing(reviewer, auth_env.mailbox, "agent2@example.test")
            denied = post(
                reviewer,
                f"{path}/revisions/{revision_id}/decisions/",
                {
                    "expected_version": revision["activity_version"],
                    "decision": decision,
                },
            )
            assert denied.status_code == 409, denied.text
            assert denied.json()["code"] == "reviewer_contributed"
        accepted = post(
            planning["supervisor" if decision == "prevalidate" else "validator"],
            f"{path}/revisions/{revision_id}/decisions/",
            {
                "expected_version": revision["activity_version"],
                "decision": decision,
            },
        )
        assert accepted.status_code == 201, accepted.text
        revision = accepted.json()
