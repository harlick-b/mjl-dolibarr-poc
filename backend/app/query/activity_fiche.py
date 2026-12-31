from __future__ import annotations

from datetime import date, datetime
from html import escape
from typing import Any, cast

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session, load_only

from app.auth.models import Audit, RoleDefinition, User
from app.controllers.authentication import AuthError
from app.planning.core.models import (
    Activity,
    ActivityAssignment,
    ActivityContributor,
    ActivityDocument,
    ActivityDocumentWithdrawal,
    ActivityRevision,
    ActivityRevisionDecision,
    AnnualPTA,
    DisbursementDecision,
    DisbursementRequest,
    FundingDecision,
    FundingRequest,
    Operation,
    OperationType,
    Partner,
    Project,
    ReversementDeclaration,
    Subtask,
    VirementConfirmation,
    VirementDecision,
    VirementRequest,
    ZeroSpendingDecision,
    ZeroSpendingDeclaration,
)
from app.planning.core.task_hierarchy import (
    activity_progress,
    format_percentage,
    manual_task_progress,
    percentage,
)
from app.planning.reports.activity_fiche_pdf import (
    render_activity_fiche,
    task_fiche_label,
)

ROLE_LABELS = {
    "AGENT_SAISIE": "Agent de saisie",
    "AGENT_VERIFICATEUR": "Agent superviseur et prévalidateur",
    "VALIDATEUR_DEFINITIF": "Validateur définitif",
}
STATE_LABELS = {
    "draft": "Brouillon",
    "amendment_draft": "Modification en préparation",
    "submitted": "Soumise pour prévalidation",
    "prevalidated": "Validation définitive attendue",
    "returned_supervisor": "Retournée par le superviseur",
    "returned_validator": "Retournée par le validateur",
    "returned": "Retournée",
    "approved": "Approuvée",
    "withdrawn": "Retirée",
    "closed": "Clôturée",
    "cancelled": "Annulée",
}
OUTCOME_LABELS = {
    "prevalidated": "Prévalidé",
    "approved": "Approuvé",
    "returned": "Retourné",
}
EXECUTION_ACTION_LABELS = {
    "operation.execution_started": "Exécution commencée",
    "operation.execution_recorded": "Réalisation enregistrée",
    "operation.execution_corrected": "Réalisation corrigée",
    "subtask.execution_recorded": "Réalisation de sous-tâche enregistrée",
    "subtask.execution_corrected": "Réalisation de sous-tâche corrigée",
}
ACTIVITY_ACTION_LABELS = {
    "activity.create": "Activité créée",
    "activity.replace": "Brouillon modifié",
    "activity.assign_agents": "Agents assignés",
    "activity.submit": "Activité soumise pour examen",
    "activity.prevalidate": "Activité transmise pour approbation",
    "activity.return_supervisor": "Correction demandée par le Superviseur",
    "activity.approve": "Activité approuvée",
    "activity.return_validator": "Correction demandée par le Validateur",
    "activity.amendment_open": "Ouverture de modification",
    "activity.amendment_cancel": "Annulation de modification",
    "activity.withdrawal_submit": "Demande de retrait soumise",
    "activity.withdrawal_prevalidate": "Retrait prévalidé",
    "activity.withdrawal_return_supervisor": "Retrait retourné par le superviseur",
    "activity.withdrawal_approve": "Retrait approuvé",
    "activity.withdrawal_return_validator": "Retrait retourné par le validateur",
    "activity.withdrawal_cancel": "Annulation du retrait",
    "activity.transfer_submit": "Demande de transfert soumise",
    "activity.transfer_prevalidate": "Transfert prévalidé",
    "activity.transfer_return_supervisor": "Transfert retourné par le superviseur",
    "activity.transfer_approve": "Transfert approuvé",
    "activity.transfer_return_validator": "Transfert retourné par le validateur",
    "activity.transfer_cancel": "Annulation du transfert",
    "activity.closed": "Activité clôturée",
}
AUDIT_ACTION_LABELS = {
    **ACTIVITY_ACTION_LABELS,
    **EXECUTION_ACTION_LABELS,
    "zero_spending.submit": "Déclaration sans dépense soumise",
    "zero_spending.prevalidated": "Dépense nulle prévalidée",
    "zero_spending.returned": "Déclaration sans dépense retournée",
    "zero_spending.approved": "Dépense nulle validée",
    "zero_spending.cancel": "Déclaration sans dépense annulée",
    "funding.submit": "Demande de financement complémentaire soumise",
    "funding.prevalidated": "Financement complémentaire prévalidé",
    "funding.returned": "Financement complémentaire retourné",
    "funding.approved": "Financement complémentaire autorisé",
    "funding.cancel": "Demande de financement complémentaire annulée",
    "reversement.submit": "Demande de reversement soumise",
    "reversement.prevalidated": "Demande de reversement prévalidée",
    "reversement.returned": "Demande de reversement retournée",
    "reversement.approved": "Demande de reversement autorisée",
    "reversement.cancel": "Demande de reversement annulée",
    "disbursement.submit": "Demande de décaissement soumise",
    "disbursement.prevalidated": "Décaissement prévalidé",
    "disbursement.returned": "Décaissement retourné",
    "disbursement.approved": "Décaissement autorisé",
    "disbursement.cancel": "Demande de décaissement annulée",
    "virement.submit": "Demande de virement soumise",
    "virement.prevalidated": "Virement prévalidé",
    "virement.returned": "Virement retourné",
    "virement.approved": "Virement autorisé",
    "virement.cancel": "Demande de virement annulée",
    "virement_confirmation.declared": "Virement externe confirmé",
    "virement_confirmation.corrected": "Confirmation de virement corrigée",
    "reversement.declared": "Reversement déclaré",
    "reversement.corrected": "Déclaration de reversement corrigée",
}


def text(value: object | None) -> str:
    if value is None or value == "":
        return "-"
    return escape(str(value)).replace("\n", "<br/>")


def day(value: date | datetime | object | None) -> str:
    if isinstance(value, datetime):
        return value.strftime("%d/%m/%Y à %H:%M")
    if isinstance(value, date):
        return value.strftime("%d/%m/%Y")
    if isinstance(value, str):
        try:
            return date.fromisoformat(value[:10]).strftime("%d/%m/%Y")
        except ValueError:
            pass
    return text(value)


def xof(value: object | None) -> str:
    if value is None:
        return "-"
    try:
        amount = int(str(value))
    except ValueError:
        return text(value)
    return f"{amount:,}".replace(",", " ") + " F CFA"


def physical_progress(value: object | None) -> str:
    if value is None:
        return "-"
    rendered = str(value)
    if rendered.endswith(".00"):
        rendered = rendered[:-3]
    return f"{rendered} %"


def rows(db: Session, model: type[Any], activity_id: str, order: Any) -> list[Any]:
    return list(
        db.scalars(
            select(model).where(model.activity_id == activity_id).order_by(order)
        )
    )


def projection(
    db: Session,
    activity: Activity,
    generated_at: datetime,
    *,
    submitted_only: bool = False,
    include_documents: bool = True,
) -> dict[str, Any]:
    revision = db.get(ActivityRevision, activity.approved_revision_id)
    if not revision or revision.activity_id != activity.id:
        raise AuthError(409, "fiche_unavailable")
    pta = db.get(AnnualPTA, activity.pta_id)
    project = db.get(Project, pta.project_id) if pta else None
    partner = db.get(Partner, project.partner_id) if project else None
    if not pta or not project or not partner:
        raise AuthError(409, "fiche_unavailable")

    revisions = rows(
        db, ActivityRevision, activity.id, ActivityRevision.revision_number
    )
    decisions = rows(
        db, ActivityRevisionDecision, activity.id, ActivityRevisionDecision.decided_at
    )
    operations = rows(db, Operation, activity.id, Operation.position)
    subtasks = rows(db, Subtask, activity.id, Subtask.position)
    operation_type_ids = {item.type_id for item in operations}
    snapshot_operations = revision.snapshot.get("operations", [])
    if isinstance(snapshot_operations, list):
        operation_type_ids.update(
            str(item["type_id"])
            for item in snapshot_operations
            if isinstance(item, dict) and item.get("type_id")
        )
    operation_types = {
        item.id: item.label
        for item in db.scalars(
            select(OperationType).where(OperationType.id.in_(operation_type_ids))
        )
    }
    disbursements = rows(
        db, DisbursementRequest, activity.id, DisbursementRequest.submitted_at
    )
    disbursement_ids = {item.id for item in disbursements}
    disbursement_decisions = list(
        db.scalars(
            select(DisbursementDecision)
            .where(DisbursementDecision.request_id.in_(disbursement_ids))
            .order_by(DisbursementDecision.decided_at)
        )
    )
    funding_requests = rows(
        db, FundingRequest, activity.id, FundingRequest.submitted_at
    )
    funding_ids = {item.id for item in funding_requests}
    funding_decisions = list(
        db.scalars(
            select(FundingDecision)
            .where(FundingDecision.request_id.in_(funding_ids))
            .order_by(FundingDecision.decided_at)
        )
    )
    virements = rows(db, VirementRequest, activity.id, VirementRequest.submitted_at)
    virement_ids = {item.id for item in virements}
    virement_decisions = list(
        db.scalars(
            select(VirementDecision)
            .where(VirementDecision.request_id.in_(virement_ids))
            .order_by(VirementDecision.decided_at)
        )
    )
    confirmations = rows(
        db, VirementConfirmation, activity.id, VirementConfirmation.recorded_at
    )
    reversements = rows(
        db, ReversementDeclaration, activity.id, ReversementDeclaration.recorded_at
    )
    zero_declarations = rows(
        db,
        ZeroSpendingDeclaration,
        activity.id,
        ZeroSpendingDeclaration.submitted_at,
    )
    zero_ids = {item.id for item in zero_declarations}
    zero_decisions = list(
        db.scalars(
            select(ZeroSpendingDecision)
            .where(ZeroSpendingDecision.declaration_id.in_(zero_ids))
            .order_by(ZeroSpendingDecision.decided_at)
        )
    )
    from app.planning.operations.document_visibility import published_document_condition

    documents = list(
        db.scalars(
            select(ActivityDocument)
            .options(
                load_only(
                    ActivityDocument.id,
                    ActivityDocument.display_name,
                    ActivityDocument.media_type,
                    ActivityDocument.uploaded_by_id,
                    ActivityDocument.uploaded_at,
                    raiseload=True,
                )
            )
            .where(
                ActivityDocument.activity_id == activity.id,
                *([published_document_condition()] if submitted_only else []),
            )
            .order_by(ActivityDocument.uploaded_at)
        )
    )
    if not include_documents:
        documents = []
    if activity.state == "closed" and activity.closed_at is not None:
        assignment_condition = ActivityAssignment.ended_at == activity.closed_at
    elif activity.state == "withdrawn":
        last_assignment_end = (
            select(func.max(ActivityAssignment.ended_at))
            .where(ActivityAssignment.activity_id == activity.id)
            .scalar_subquery()
        )
        assignment_condition = ActivityAssignment.ended_at == last_assignment_end
    else:
        assignment_condition = ActivityAssignment.ended_at.is_(None)
    assignments = list(
        db.scalars(
            select(ActivityAssignment)
            .where(
                ActivityAssignment.activity_id == activity.id,
                assignment_condition,
            )
            .order_by(ActivityAssignment.assigned_at, ActivityAssignment.id)
        )
    )
    contributors = list(
        db.scalars(
            select(ActivityContributor)
            .where(ActivityContributor.activity_id == activity.id)
            .order_by(ActivityContributor.contributed_at, ActivityContributor.id)
        )
    )
    document_ids = {item.id for item in documents}
    withdrawals = {
        item.document_id: item
        for item in db.scalars(
            select(ActivityDocumentWithdrawal).where(
                ActivityDocumentWithdrawal.document_id.in_(document_ids)
            )
        )
    }
    activity_linked_actions = {
        *EXECUTION_ACTION_LABELS,
        "zero_spending.submit",
        "zero_spending.cancel",
        "activity.amendment_open",
        "activity.amendment_cancel",
        *(
            action
            for action in ACTIVITY_ACTION_LABELS
            if action.startswith("activity.withdrawal_")
        ),
        *(
            action
            for action in ACTIVITY_ACTION_LABELS
            if action.startswith("activity.transfer_")
        ),
        "zero_spending.prevalidated",
        "zero_spending.returned",
        "zero_spending.approved",
        *(
            action
            for action in AUDIT_ACTION_LABELS
            if action.startswith(
                (
                    "funding.",
                    "disbursement.",
                    "virement.",
                    "virement_confirmation.",
                    "reversement.",
                )
            )
        ),
    }
    audits = list(
        db.scalars(
            select(Audit)
            .where(
                or_(
                    Audit.target == activity.id,
                    and_(
                        Audit.action.in_(activity_linked_actions),
                        Audit.business["activity_id"].as_string() == activity.id,
                    ),
                ),
                Audit.action != "activity.fiche_generated",
            )
            .order_by(Audit.occurred_at)
        )
    )
    actor_ids = {
        value
        for value in [
            activity.creator_id,
            activity.closed_by_id,
            *(item.submitter_id for item in revisions),
            *(item.actor_id for item in decisions),
            *(item.submitter_id for item in funding_requests),
            *(item.cancelled_by_id for item in funding_requests),
            *(item.actor_id for item in funding_decisions),
            *(item.submitter_id for item in disbursements),
            *(item.cancelled_by_id for item in disbursements),
            *(item.actor_id for item in disbursement_decisions),
            *(item.submitter_id for item in virements),
            *(item.cancelled_by_id for item in virements),
            *(item.actor_id for item in virement_decisions),
            *(item.actor_id for item in confirmations),
            *(item.actor_id for item in reversements),
            *(item.submitter_id for item in zero_declarations),
            *(item.actor_id for item in zero_decisions),
            *(item.uploaded_by_id for item in documents),
            *(item.agent_id for item in assignments),
            *(item.user_id for item in contributors),
            *(item.withdrawn_by_id for item in withdrawals.values()),
            *(item.actor for item in audits),
        ]
        if value
    }
    actor_rows = list(db.scalars(select(User).where(User.id.in_(actor_ids))))
    actor_facts = {
        item.id: {"name": item.full_name, "role": item.role} for item in actor_rows
    }
    actors = {item.id: item.full_name or item.email for item in actor_rows}

    return {
        "activity": activity,
        "revision": revision,
        "snapshot": revision.snapshot,
        "pta": pta,
        "project": project,
        "partner": partner,
        "revisions": revisions,
        "decisions": decisions,
        "operations": {item.id: item for item in operations},
        "subtasks": {item.id: item for item in subtasks},
        "operation_types": operation_types,
        "funding_requests": funding_requests,
        "funding_decisions": funding_decisions,
        "disbursements": disbursements,
        "disbursement_decisions": disbursement_decisions,
        "virements": virements,
        "virement_decisions": virement_decisions,
        "confirmations": confirmations,
        "reversements": reversements,
        "zero_declarations": zero_declarations,
        "zero_decisions": zero_decisions,
        "documents": documents,
        "assignments": assignments,
        "contributors": contributors,
        "document_withdrawals": withdrawals,
        "audits": [
            row
            for row in audits
            if row.action
            not in {
                "activity.replace",
                "activity.amendment_open",
                "activity.amendment_cancel",
            }
        ]
        if submitted_only
        else audits,
        "submitted_only": submitted_only,
        "role_labels": dict(
            db.execute(select(RoleDefinition.id, RoleDefinition.name)).all()
        ),
        "actors": actors,
        "actor_facts": actor_facts,
        "generated_at": generated_at,
    }


def template_projection(data: dict[str, Any]) -> dict[str, Any]:
    activity: Activity = data["activity"]
    snapshot: dict[str, Any] = data["snapshot"]
    actors: dict[str, str] = data["actors"]
    role_labels = data.get("role_labels", ROLE_LABELS)
    actor_facts = data.get("actor_facts", {})
    current_subtasks: dict[str, Subtask] = data["subtasks"]
    approved_rows = []
    for raw_task in snapshot.get("operations", []):
        if not isinstance(raw_task, dict):
            continue
        task = dict(raw_task)
        children = []
        child_weighted: list[tuple[int, int]] = []
        for raw_child in raw_task.get("subtasks", []):
            if not isinstance(raw_child, dict):
                continue
            child = dict(raw_child)
            current_child = current_subtasks.get(str(child.get("id")))
            child_progress = manual_task_progress(
                current_child.manual_progress_basis_points if current_child else None,
                completed=bool(current_child and current_child.execution_completed),
                weighted=True,
            )
            assert child_progress is not None
            child["progress"] = format_percentage(child_progress)
            child["final_spending"] = (
                str(current_child.actual_spent)
                if current_child and current_child.actual_spent is not None
                else None
            )
            child_weight = percentage(child.get("weight"), required=True)
            assert child_weight is not None
            child_weighted.append((child_weight, child_progress))
            children.append(child)
        current_task = data["operations"].get(str(task.get("id")))
        task_progress = (
            activity_progress(child_weighted)
            if child_weighted
            else current_task.manual_progress_basis_points
            if current_task
            else None
        )
        if (
            not child_weighted
            and task.get("weight") is not None
            and task_progress is None
        ):
            task_progress = 0
        task["progress"] = format_percentage(task_progress)
        task["subtasks"] = children
        approved_rows.append(task)
    current: dict[str, Operation] = data["operations"]
    operation_rows = [current.get(str(row.get("id"))) for row in approved_rows]
    spending_known = bool(operation_rows) and all(
        row is not None and row.actual_spent is not None for row in operation_rows
    )
    spent = (
        sum(row.actual_spent or 0 for row in operation_rows if row)
        if spending_known
        else None
    )
    authorized = int(str(snapshot.get("allocation", "0")))
    approved_zero = (
        any(row.state == "approved" for row in data["zero_declarations"])
        or activity.effective_spending_amount == 0
    )
    approved_disbursements = {
        row.id: row
        for row in data["disbursements"]
        if row.state == "approved"
        and (
            row.approved_revision_id == activity.approved_revision_id
            or activity.effective_spending_amount is not None
        )
    }
    disbursement_validated = (
        spending_known
        and spent is not None
        and spent > 0
        and (
            min(sum(row.amount for row in approved_disbursements.values()), spent)
            if activity.effective_spending_amount is not None
            else sum(row.amount for row in approved_disbursements.values())
        )
        == spent
    )
    all_completed = bool(operation_rows) and all(
        row is not None and row.execution_completed for row in operation_rows
    )
    any_started = any(
        row is not None and row.execution_started_at for row in operation_rows
    )
    first_approved_id = next(
        (
            row.revision_id
            for row in data["decisions"]
            if row.stage == "validator" and row.outcome == "approved"
        ),
        data["revision"].id,
    )
    first_approved = next(
        (row for row in data["revisions"] if row.id == first_approved_id),
        data["revision"],
    )
    first_approved_number = first_approved.revision_number
    approved_revision_decisions = [
        row for row in data["decisions"] if row.revision_id == data["revision"].id
    ]
    creator_contribution = next(
        (
            row
            for row in data["contributors"]
            if row.user_id == activity.creator_id and row.kind == "content"
        ),
        None,
    )
    creator_was_agent = creator_contribution is not None and not any(
        row.user_id == activity.creator_id
        and row.kind in {"supervisor_creation", "validator_creation", "brief_creation"}
        for row in data["contributors"]
    )
    submitter_snapshot = snapshot.get("submitter")
    submitter_was_agent = isinstance(submitter_snapshot, dict) and any(
        row.user_id == submitter_snapshot.get("id") and row.kind == "content"
        for row in data["contributors"]
    )
    submitter_id = (
        submitter_snapshot.get("id") if isinstance(submitter_snapshot, dict) else None
    )
    agent_id = (
        activity.creator_id
        if creator_was_agent
        else next(
            (
                row.submitter_id
                for row in data["revisions"]
                if row.id == data["revision"].id
                and actors.get(row.submitter_id)
                and row.submitter_id == submitter_id
                and submitter_was_agent
            ),
            None,
        )
    )
    supervisor = next(
        (
            row.actor_id
            for row in approved_revision_decisions
            if row.stage == "supervisor" and row.outcome == "prevalidated"
        ),
        None,
    )
    validator = next(
        (
            row.actor_id
            for row in approved_revision_decisions
            if row.stage == "validator" and row.outcome == "approved"
        ),
        None,
    )
    state_labels = {
        "approved": "Autorisée",
        "submitted": "À examiner",
        "prevalidated": "Décision attendue",
        "returned": "À corriger",
        "cancelled": "Annulée",
    }
    requests: list[dict[str, Any]] = []
    for row in data["funding_requests"]:
        requests.append(
            {
                "id": row.id,
                "date": row.submitted_at,
                "label": f"Financement complémentaire de {xof(row.amount)}",
                "state": state_labels.get(row.state, row.state),
            }
        )
    for row in data["disbursements"]:
        requests.append(
            {
                "id": row.id,
                "date": row.submitted_at,
                "label": f"Décaissement de {xof(row.amount)}",
                "state": state_labels.get(row.state, row.state),
            }
        )
    for row in data["virements"]:
        requests.append(
            {
                "id": row.id,
                "date": row.submitted_at,
                "label": f"Virement de {xof(row.amount)}",
                "state": state_labels.get(row.state, row.state),
            }
        )
    requests.sort(key=lambda row: row["date"])

    events: list[dict[str, Any]] = []
    decisions_by_revision: dict[str, list[ActivityRevisionDecision]] = {}
    revisions_by_id = {row.id: row for row in data["revisions"]}
    for decision in data["decisions"]:
        decisions_by_revision.setdefault(decision.revision_id, []).append(decision)
    for revision in data["revisions"]:
        initial_cycle = revision.revision_number <= first_approved_number
        events.append(
            {
                "id": revision.id,
                "date": revision.submitted_at,
                "title": (
                    "Programmation soumise"
                    if revision.revision_number == 1
                    else "Programmation corrigée et soumise"
                    if initial_cycle
                    else "Révision de programmation soumise"
                ),
                "detail": actors.get(revision.submitter_id, "Utilisateur indisponible"),
            }
        )
        for decision in decisions_by_revision.get(revision.id, []):
            if decision.outcome == "returned":
                title = "Révision retournée pour correction"
            elif decision.stage == "supervisor":
                title = (
                    "Prévalidation accordée" if initial_cycle else "Révision prévalidée"
                )
            else:
                title = (
                    "Programmation approuvée" if initial_cycle else "Révision approuvée"
                )
            detail = (
                f"{actors.get(decision.actor_id, 'Utilisateur indisponible')} · "
                f"{role_labels.get(decision.actor_role, 'Rôle indisponible')}"
            )
            decided_revision = revisions_by_id[decision.revision_id]
            detail += (
                f" · Révision {decided_revision.revision_number}"
                " · Montant autorisé : "
                f"{xof(decided_revision.snapshot.get('allocation'))}"
            )
            if decision.reason:
                detail += f" · Motif : {decision.reason}"
            correction = decided_revision.snapshot.get("expense_correction")
            if isinstance(correction, dict):
                detail += (
                    f" · Dépenses corrigées : {xof(correction['old_amount'])}"
                    f" → {xof(correction['new_amount'])}"
                )
                for change in correction["items"]:
                    detail += (
                        f" · {change['name']} : {xof(change['old_amount'])}"
                        f" → {xof(change['new_amount'])}"
                    )
            if decision.requested_amount is not None:
                detail += f" · Montant demandé : {xof(decision.requested_amount)}"
            events.append(
                {
                    "id": decision.id,
                    "date": decision.decided_at,
                    "title": title,
                    "detail": detail,
                }
            )
    disbursement_amounts = {row.id: row.amount for row in data["disbursements"]}
    financial_decision_groups = (
        (
            "Financement complémentaire",
            data["funding_decisions"],
            {row.id: row.amount for row in data["funding_requests"]},
            "request_id",
        ),
        (
            "Décaissement",
            data["disbursement_decisions"],
            disbursement_amounts,
            "request_id",
        ),
        (
            "Virement",
            data["virement_decisions"],
            {row.id: row.amount for row in data["virements"]},
            "request_id",
        ),
        (
            "Dépense nulle",
            data["zero_decisions"],
            {row.id: 0 for row in data["zero_declarations"]},
            "declaration_id",
        ),
    )
    outcome_titles = {
        "prevalidated": "Prévalidé",
        "approved": "Approuvé",
        "returned": "Retourné",
    }
    for category, decisions, amounts, source_attribute in financial_decision_groups:
        for decision in decisions:
            detail = (
                f"{actors.get(decision.actor_id, 'Utilisateur indisponible')} · "
                f"{role_labels.get(decision.actor_role, 'Rôle indisponible')}"
            )
            if decision.reason:
                detail += f" · Motif : {decision.reason}"
            source_id = getattr(decision, source_attribute)
            detail += f" · Montant : {xof(amounts.get(source_id))}"
            events.append(
                {
                    "id": decision.id,
                    "date": decision.decided_at,
                    "title": (
                        f"{category} "
                        f"{outcome_titles.get(decision.outcome, decision.outcome)}"
                    ),
                    "detail": detail,
                }
            )
    audit_actions = {
        *EXECUTION_ACTION_LABELS,
        "funding.submit",
        "funding.cancel",
        "disbursement.submit",
        "disbursement.cancel",
        "virement.submit",
        "virement.cancel",
        "zero_spending.submit",
        "zero_spending.cancel",
        "virement_confirmation.declared",
        "virement_confirmation.corrected",
        "reversement.declared",
        "reversement.corrected",
        "activity.amendment_open",
        "activity.amendment_cancel",
        *(
            action
            for action in ACTIVITY_ACTION_LABELS
            if action.startswith("activity.withdrawal_")
        ),
        *(
            action
            for action in ACTIVITY_ACTION_LABELS
            if action.startswith("activity.transfer_")
        ),
    }
    for audit in data["audits"]:
        if audit.action not in audit_actions:
            continue
        facts = audit.business if isinstance(audit.business, dict) else {}
        detail = actors.get(audit.actor, "Utilisateur indisponible")
        raw_before = facts.get("before")
        raw_after = facts.get("after")
        before: dict[str, Any] = (
            cast(dict[str, Any], raw_before) if isinstance(raw_before, dict) else {}
        )
        after: dict[str, Any] = (
            cast(dict[str, Any], raw_after) if isinstance(raw_after, dict) else {}
        )
        if audit.action.startswith(("operation.execution_", "subtask.execution_")):
            if audit.action.startswith("subtask.execution_"):
                audit_child = current_subtasks.get(str(facts.get("subtask_id")))
                child_name = (
                    next(
                        (
                            child["name"]
                            for task in snapshot["operations"]
                            for child in task.get("subtasks", [])
                            if child["id"] == str(facts.get("subtask_id"))
                        ),
                        "indisponible",
                    )
                    if data.get("submitted_only")
                    else audit_child.name
                    if audit_child
                    else "indisponible"
                )
                detail += f" · Sous-tâche : {child_name}"
            else:
                operation = current.get(str(facts.get("operation_id")))
                operation_name = (
                    next(
                        (
                            task["name"]
                            for task in snapshot["operations"]
                            if operation and task["id"] == operation.id
                        ),
                        "indisponible",
                    )
                    if data.get("submitted_only")
                    else operation.name
                    if operation
                    else "indisponible"
                )
                detail += f" · Tâche : {operation_name}"
            if before.get("actual_spent") != after.get("actual_spent"):
                detail += (
                    f" · Dépense finale : {xof(before.get('actual_spent'))}"
                    f" → {xof(after.get('actual_spent'))}"
                    if before.get("actual_spent") is not None
                    else f" · Dépense finale : {xof(after.get('actual_spent'))}"
                )
            if ("progress" in before or "progress" in after) and before.get(
                "progress"
            ) != after.get("progress"):
                detail += (
                    " · Avancement physique : "
                    f"{physical_progress(before.get('progress'))}"
                    f" → {physical_progress(after.get('progress'))}"
                )
            if before.get("execution_completed") != after.get("execution_completed"):
                detail += (
                    " · Réalisation physique : "
                    f"{'terminée' if after.get('execution_completed') else 'rouverte'}"
                )
            if before.get("execution_observation") != after.get(
                "execution_observation"
            ):
                before_observation = before.get("execution_observation")
                after_observation = after.get("execution_observation")
                if before_observation and after_observation:
                    observation_change = f"{before_observation} → {after_observation}"
                    detail += f" · Observation : {observation_change}"
                elif after_observation:
                    detail += f" · Observation : {after_observation}"
                elif before_observation:
                    detail += f" · Observation supprimée : {before_observation}"
        elif audit.action.startswith(("virement_confirmation.", "reversement.")):
            reversement_action = audit.action.startswith("reversement.")
            amount_key = "returned_amount" if reversement_action else "amount"
            date_key = "return_date" if reversement_action else "transfer_date"
            date_label = (
                "Date du reversement" if reversement_action else "Date effective"
            )
            for label_value, key, formatter in (
                ("Montant", amount_key, xof),
                (date_label, date_key, day),
                ("Note", "note", text),
            ):
                if before.get(key) == after.get(key):
                    continue
                if before.get(key) is None:
                    detail += f" · {label_value} : {formatter(after.get(key))}"
                elif after.get(key) is None:
                    before_rendered = formatter(before.get(key))
                    detail += f" · {label_value} supprimée : {before_rendered}"
                else:
                    detail += (
                        f" · {label_value} : {formatter(before.get(key))}"
                        f" → {formatter(after.get(key))}"
                    )
        reasons = [facts.get("correction_reason") or facts.get("reason")]
        for nested_key in ("amendment", "revision", "decision", "cancellation"):
            nested = facts.get(nested_key)
            if isinstance(nested, dict):
                reasons.append(nested.get("reason"))
        for reason in dict.fromkeys(reason for reason in reasons if reason):
            detail += f" · Motif : {reason}"
        events.append(
            {
                "id": audit.id,
                "date": audit.occurred_at,
                "title": AUDIT_ACTION_LABELS[audit.action],
                "detail": detail,
            }
        )
    validation = next(
        (row for row in data["zero_decisions"] if row.outcome == "approved"),
        None,
    )
    if validation is None and disbursement_validated:
        approved_total = 0
        for decision in data["disbursement_decisions"]:
            request = approved_disbursements.get(decision.request_id)
            if decision.outcome != "approved" or request is None:
                continue
            approved_total += request.amount
            if approved_total >= spent:
                validation = decision
                break
    if activity.effective_spending_amount is not None and (
        approved_zero or disbursement_validated
    ):
        corrected_validation = next(
            (
                row
                for row in data["decisions"]
                if row.revision_id == activity.approved_revision_id
                and row.outcome == "approved"
            ),
            None,
        )
        if corrected_validation and (
            validation is None
            or corrected_validation.decided_at > validation.decided_at
        ):
            validation = corrected_validation
    if validation:
        events.append(
            {
                "id": validation.id,
                "date": validation.decided_at,
                "title": "Réalisation validée",
                "detail": actors.get(validation.actor_id, "Utilisateur indisponible"),
            }
        )
    current_return = data["reversements"][-1] if data["reversements"] else None
    if current_return:
        events.append(
            {
                "id": current_return.id,
                "date": current_return.recorded_at,
                "title": "Reversement enregistré",
                "detail": xof(current_return.amount),
            }
        )
    if activity.closed_at:
        events.append(
            {
                "id": next(
                    (
                        audit.id
                        for audit in data["audits"]
                        if audit.action == "activity.closed"
                    ),
                    activity.id,
                ),
                "date": activity.closed_at,
                "title": "Activité clôturée",
                "detail": "Clôture administrative",
            }
        )
    events.sort(key=lambda row: row["date"])
    document_names = {row.id: row.display_name for row in data["documents"]}
    documents = []
    for row in data["documents"]:
        withdrawal = data["document_withdrawals"].get(row.id)
        if withdrawal is None:
            detail = f"Pièce actuelle · {row.media_type} · {day(row.uploaded_at)}"
        else:
            detail = (
                f"Pièce retirée · {row.media_type} · {day(row.uploaded_at)} · "
                f"{withdrawal.reason}"
            )
            replacement_name = document_names.get(withdrawal.replacement_document_id)
            if replacement_name:
                detail += f" · Remplacée par {replacement_name}"

        documents.append({"name": row.display_name, "detail": detail})

    return {
        "reference": activity.reference,
        "name": str(snapshot.get("name") or ""),
        "subtitle": (
            f"Projet {data['project'].name} / PTA {data['pta'].year} / "
            f"Partenaire : {data['partner'].name}"
        ),
        "version": "interne",
        "programming": "Approuvée",
        "realization": (
            "Validée"
            if approved_zero or disbursement_validated
            else "Terminée - validation attendue"
            if all_completed
            else "En cours"
            if any_started
            else "Non commencée"
        ),
        "period_start": snapshot.get("planned_start"),
        "period_end": snapshot.get("planned_end"),
        "budget": first_approved.snapshot.get("allocation"),
        "authorized": str(authorized),
        "spent": str(spent) if spent is not None else None,
        "balance": str(authorized - spent) if spent is not None else None,
        "returned": str(current_return.amount) if current_return else None,
        "operations": [
            {
                "name": f"Tâche {index} - " + task_fiche_label({**row, "subtasks": []}),
                "subtasks": [
                    {
                        **child,
                        "name": f"Tâche {index} / Sous-tâche - "
                        + task_fiche_label(child)
                        + (
                            f" · Poids : {child['weight']} %"
                            if child.get("weight") is not None
                            else ""
                        ),
                    }
                    for child in row.get("subtasks", [])
                ],
                "authorized": row.get("allocation") or "0",
                "spent": str(current[str(row.get("id"))].actual_spent)
                if current.get(str(row.get("id"))) is not None
                and current[str(row.get("id"))].actual_spent is not None
                else None,
            }
            for index, row in enumerate(approved_rows, start=1)
        ],
        "requests": requests,
        "events": events,
        "documents": documents,
        "signatories": {
            "Agent de saisie": actor_facts.get(agent_id, {}).get("name")
            if agent_id
            else None,
            "Superviseur": actor_facts.get(supervisor, {}).get("name")
            if supervisor
            else None,
            "Validateur": actor_facts.get(validator, {}).get("name")
            if validator
            else None,
        },
        "signatory_ids": [
            value for value in (agent_id, supervisor, validator) if value
        ],
        "generated_at": data["generated_at"],
    }


def _template_projection(data: dict[str, Any]) -> dict[str, Any]:
    """Compatibility seam for existing report tests and callers."""
    return template_projection(data)


def render_fiche(data: dict[str, Any]) -> bytes:
    return render_activity_fiche(template_projection(data))
