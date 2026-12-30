from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, load_only

from app.auth.authorization import permissions_for
from app.controllers.authentication import AuthError, AuthService
from app.core.branding import APP_SLUG
from app.partner_portal.access import partner_principal
from app.partner_portal.fiche import render_partner_fiche
from app.partner_portal.presentation import activity_detail_data
from app.partner_portal.visibility import shared_document_conditions, visible_activity
from app.planning.core.models import (
    ActivityDocument,
    ActivityRevision,
    ActivityRevisionDecision,
    DisbursementDecision,
    DisbursementRequest,
    FundingRequest,
    Operation,
    VirementRequest,
    ZeroSpendingDecision,
)
from app.planning.core.service import locked_read


@dataclass(frozen=True)
class PartnerActivityFicheArtifact:
    content: bytes
    filename: str


def create_partner_activity_fiche(
    auth: AuthService, secret: str | None, activity_id: str
) -> PartnerActivityFicheArtifact:
    with Session(auth.engine) as db, db.begin():
        locked_read(db)
        actor, partner = partner_principal(
            db, auth, secret, permission="activity.export"
        )
        rights = permissions_for(db, actor)
        if not all(
            rights.allows(key)
            for key in ("execution.read", "expense.read", "finance.read")
        ):
            raise AuthError(403, "business_forbidden")
        activity, pta, project = visible_activity(db, partner, activity_id)
        generated_at = auth.now(db)
        detail = activity_detail_data(db, partner, activity, pta, project)
        first_approved = db.scalar(
            select(ActivityRevision)
            .join(
                ActivityRevisionDecision,
                ActivityRevisionDecision.revision_id == ActivityRevision.id,
            )
            .where(
                ActivityRevision.activity_id == activity.id,
                ActivityRevisionDecision.stage == "validator",
                ActivityRevisionDecision.outcome == "approved",
            )
            .order_by(ActivityRevisionDecision.decided_at)
            .limit(1)
        )
        if first_approved:
            detail["initial_allocation"] = str(
                first_approved.snapshot.get("allocation") or detail["allocation"]
            )
        realization_date = db.scalar(
            select(DisbursementDecision.decided_at)
            .where(
                DisbursementDecision.activity_id == activity.id,
                DisbursementDecision.stage == "validator",
                DisbursementDecision.outcome == "approved",
            )
            .order_by(DisbursementDecision.decided_at.desc())
            .limit(1)
        )
        if realization_date is None:
            realization_date = db.scalar(
                select(ZeroSpendingDecision.decided_at)
                .where(
                    ZeroSpendingDecision.activity_id == activity.id,
                    ZeroSpendingDecision.stage == "validator",
                    ZeroSpendingDecision.outcome == "approved",
                )
                .order_by(ZeroSpendingDecision.decided_at.desc())
                .limit(1)
            )
        detail["fiche_realization_date"] = (
            realization_date.isoformat() if realization_date else None
        )
        detail["fiche_documents"] = [
            {
                "name": row.display_name,
                "detail": (
                    f"{row.media_type} · {row.uploaded_at.strftime('%d/%m/%Y')}"
                ),
            }
            for row in db.scalars(
                select(ActivityDocument)
                .options(
                    load_only(
                        ActivityDocument.display_name,
                        ActivityDocument.media_type,
                        ActivityDocument.uploaded_at,
                        raiseload=True,
                    )
                )
                .where(*shared_document_conditions(activity.id))
                .order_by(ActivityDocument.uploaded_at)
            )
        ]
        if not permissions_for(db, actor).allows("document.read"):
            detail["fiche_documents"] = []
        approved_revision = db.get(ActivityRevision, activity.approved_revision_id)
        raw_approved_operations = (
            approved_revision.snapshot.get("operations") if approved_revision else None
        )
        approved_operation_rows = (
            raw_approved_operations if isinstance(raw_approved_operations, list) else []
        )
        approved_operation_ids = {
            str(row.get("id"))
            for row in approved_operation_rows
            if isinstance(row, dict) and row.get("id")
        }
        realization_rows = list(
            db.scalars(
                select(Operation).where(
                    Operation.activity_id == activity.id,
                    Operation.id.in_(approved_operation_ids),
                )
            )
        )
        detail["fiche_realization"] = (
            "Validée"
            if detail["finance"] is not None
            else "Terminée - validation attendue"
            if realization_rows
            and all(row.execution_completed for row in realization_rows)
            else "En cours"
            if any(row.execution_started_at for row in realization_rows)
            else "Non commencée"
        )
        detail["fiche_requests"] = []
        if activity.state == "closed":
            states = {
                "approved": "Autorisée",
                "submitted": "À examiner",
                "prevalidated": "Décision attendue",
                "returned": "À corriger",
                "cancelled": "Annulée",
            }
            requests: list[dict[str, Any]] = []
            disbursements = list(
                db.scalars(
                    select(DisbursementRequest)
                    .where(DisbursementRequest.activity_id == activity.id)
                    .order_by(DisbursementRequest.submitted_at)
                )
            )
            for funding_row in db.scalars(
                select(FundingRequest)
                .where(
                    FundingRequest.activity_id == activity.id,
                    FundingRequest.state == "approved",
                )
                .order_by(FundingRequest.submitted_at)
            ):
                requests.append(
                    {
                        "date": funding_row.submitted_at,
                        "label": (
                            "Financement complémentaire de "
                            f"{funding_row.amount:,} F CFA"
                        ).replace(",", " "),
                        "state": states.get(funding_row.state, funding_row.state),
                    }
                )
            for disbursement_row in disbursements:
                if disbursement_row.state != "approved":
                    continue
                requests.append(
                    {
                        "date": disbursement_row.submitted_at,
                        "label": (
                            f"Décaissement de {disbursement_row.amount:,} F CFA"
                        ).replace(",", " "),
                        "state": states.get(
                            disbursement_row.state, disbursement_row.state
                        ),
                    }
                )
            for virement_row in db.scalars(
                select(VirementRequest)
                .where(
                    VirementRequest.activity_id == activity.id,
                    VirementRequest.state == "approved",
                )
                .order_by(VirementRequest.submitted_at)
            ):
                label = f"Virement de {virement_row.amount:,} F CFA".replace(",", " ")
                requests.append(
                    {
                        "date": virement_row.submitted_at,
                        "label": label,
                        "state": states.get(virement_row.state, virement_row.state),
                    }
                )
            requests.sort(key=lambda row: row["date"])
            detail["fiche_requests"] = requests
        document = render_partner_fiche(detail, generated_at.isoformat())
        auth.audit(
            db,
            "activity.fiche_generated",
            actor.id,
            activity.id,
            details={"role": actor.role, "version": activity.version},
        )
        reference = activity.reference
    return PartnerActivityFicheArtifact(
        content=document,
        filename=f"{APP_SLUG}-fiche-partenaire-{reference}.pdf",
    )
