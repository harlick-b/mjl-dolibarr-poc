from __future__ import annotations

import hashlib
import re
from datetime import datetime
from typing import Annotated, Any, Literal
from urllib.parse import quote, urlencode
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Request, Response
from fastapi.security import APIKeyCookie
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select, tuple_
from sqlalchemy.orm import Session

from app.auth.dto import ErrorResponse
from app.auth.routes import Auth, evidence
from app.auth.service import AuthError
from app.core.pagination import list_args
from app.partner_portal.access import partner_principal
from app.partner_portal.export import artifact as partner_csv
from app.partner_portal.fiche import render_partner_fiche
from app.partner_portal.presentation import activity_detail_data
from app.partner_portal.visibility import visible_activity, visible_pta
from app.planning.core.models import (
    ActivityDocument,
    ActivityDocumentWithdrawal,
    ActivityRevision,
    ActivityRevisionDecision,
    AnnualPTA,
    DisbursementDecision,
    DisbursementRequest,
    FundingRequest,
    Operation,
    Project,
    VirementRequest,
    ZeroSpendingDecision,
)
from app.planning.core.presentation import annual_metrics_data
from app.planning.core.service import (
    CONTEXT,
    Cursor,
    cutoff_value,
    locked_read,
)
from app.planning.reports import annual_export as annual_csv
from app.planning.routes import MUTATION_HEADERS

router = APIRouter(
    prefix="/api/v1/partner-portal",
    tags=["Partner portal"],
    dependencies=[
        Depends(
            APIKeyCookie(name="mjl_local", scheme_name="LocalSession", auto_error=False)
        ),
        Depends(
            APIKeyCookie(
                name="__Host-mjl", scheme_name="SecureSession", auto_error=False
            )
        ),
    ],
    responses={
        status: {"model": ErrorResponse}
        for status in (401, 403, 404, 409, 422, 429, 503)
    },
)


class PDFResponse(Response):
    media_type = "application/pdf"


class Output(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ListOutput[Item](Output):
    object: Literal["list"]
    count: int
    data: list[Item]
    next: str | None
    previous: str | None


@router.get("/activities/{activity_id}/fiche.pdf", response_class=PDFResponse)
def activity_fiche(activity_id: str, request: Request, auth: Auth) -> Response:
    with Session(auth.engine) as db, db.begin():
        locked_read(db)
        actor, partner = partner_principal(db, auth, evidence(request, auth)[0])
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
                .where(*shared_document_conditions(activity.id))
                .order_by(ActivityDocument.uploaded_at)
            )
        ]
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
            else "Terminée — validation attendue"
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
    return PDFResponse(
        content=document,
        headers={
            "Content-Disposition": (
                f'attachment; filename="fiche-partenaire-{reference}.pdf"'
            ),
            "Content-Length": str(len(document)),
        },
    )


class SharedDocument(Output):
    id: str
    name: str
    media_type: str
    size: int


def shared_document_conditions(activity_id: str) -> tuple[Any, ...]:
    return (
        ActivityDocument.context_id == CONTEXT,
        ActivityDocument.activity_id == activity_id,
        ActivityDocument.partner_shared.is_(True),
        ~select(ActivityDocumentWithdrawal.document_id)
        .where(ActivityDocumentWithdrawal.document_id == ActivityDocument.id)
        .exists(),
    )


@router.get(
    "/activities/{activity_id}/documents", response_model=ListOutput[SharedDocument]
)
def shared_documents(
    activity_id: str,
    request: Request,
    auth: Auth,
    args: Annotated[tuple[int, str | None], Depends(list_args)],
) -> dict[str, Any]:
    with Session(auth.engine) as db, db.begin():
        locked_read(db)
        actor, partner = partner_principal(db, auth, evidence(request, auth)[0])
        visible_activity(db, partner, activity_id)
        limit, token = args
        cursor = Cursor(auth, "partner_documents", f"{actor.id}:{activity_id}", limit)
        marker, direction = cursor.decode(token)
        conditions = shared_document_conditions(activity_id)
        page_conditions = list(conditions)
        if marker:
            try:
                marker_time_raw, marker_id_raw = marker.split("|", 1)
                marker_time = datetime.fromisoformat(marker_time_raw)
                marker_id = str(UUID(marker_id_raw))
            except (ValueError, TypeError):
                raise AuthError(422, "cursor_invalid") from None
            page_conditions.append(
                tuple_(ActivityDocument.uploaded_at, ActivityDocument.id)
                < tuple_(marker_time, marker_id)
                if direction == "next"
                else tuple_(ActivityDocument.uploaded_at, ActivityDocument.id)
                > tuple_(marker_time, marker_id)
            )
        ordering = (
            (ActivityDocument.uploaded_at.desc(), ActivityDocument.id.desc())
            if direction == "next"
            else (ActivityDocument.uploaded_at.asc(), ActivityDocument.id.asc())
        )
        rows = list(
            db.execute(
                select(
                    ActivityDocument.id,
                    ActivityDocument.display_name.label("name"),
                    ActivityDocument.media_type,
                    ActivityDocument.byte_size.label("size"),
                    ActivityDocument.uploaded_at,
                )
                .where(*page_conditions)
                .order_by(*ordering)
                .limit(limit + 1)
            )
        )
        total = (
            db.scalar(
                select(func.count()).select_from(ActivityDocument).where(*conditions)
            )
            or 0
        )
        more = len(rows) > limit
        rows = rows[:limit]
        if direction == "previous":
            rows.reverse()

        def link(row: Any, move: str) -> str:
            mark = f"{row.uploaded_at.isoformat()}|{row.id}"
            query = urlencode({"limit": limit, "cursor": cursor.encode(mark, move)})
            return (
                f"{auth.policy.origin}/api/v1/partner-portal/activities/"
                f"{activity_id}/documents?{query}"
            )

        return {
            "object": "list",
            "count": total,
            "data": [
                {
                    "id": row.id,
                    "name": row.name,
                    "media_type": row.media_type,
                    "size": row.size,
                }
                for row in rows
            ],
            "next": link(rows[-1], "next")
            if rows and ((direction == "next" and more) or direction == "previous")
            else None,
            "previous": link(rows[0], "previous")
            if rows
            and ((direction == "previous" and more) or (direction == "next" and marker))
            else None,
        }


def shared_document_bytes(
    activity_id: str,
    document_id: str,
    request: Request,
    auth: Auth,
    *,
    inline: bool,
) -> Response:
    with Session(auth.engine) as db, db.begin():
        locked_read(db)
        actor, partner = partner_principal(db, auth, evidence(request, auth)[0])
        visible_activity(db, partner, activity_id)
        item = db.scalar(
            select(ActivityDocument).where(
                *shared_document_conditions(activity_id),
                ActivityDocument.id == document_id,
            )
        )
        if not item:
            raise AuthError(404, "portal_resource_not_found")
        if inline and item.media_type not in {"image/jpeg", "image/png"}:
            raise AuthError(422, "document_preview_unsupported")
        auth.audit(
            db,
            "document.preview" if inline else "document.download",
            actor.id,
            item.id,
            details={"activity_id": activity_id, "role": actor.role},
        )
        content, media_type, name = item.content, item.media_type, item.display_name
    fallback = re.sub(r"[^A-Za-z0-9._-]", "_", name) or "document"
    disposition = "inline" if inline else "attachment"
    return Response(
        content=content,
        media_type=media_type,
        headers={
            "Content-Disposition": (
                f'{disposition}; filename="{fallback}"; '
                f"filename*=UTF-8''{quote(name)}"
            ),
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'; sandbox",
            "Cross-Origin-Resource-Policy": "same-origin",
        },
    )


@router.get(
    "/activities/{activity_id}/documents/{document_id}/download",
    response_class=Response,
    responses={200: {"content": {"application/octet-stream": {}}}},
)
def shared_document_download(
    activity_id: str, document_id: str, request: Request, auth: Auth
) -> Response:
    return shared_document_bytes(activity_id, document_id, request, auth, inline=False)


@router.get(
    "/activities/{activity_id}/documents/{document_id}/preview",
    response_class=Response,
    responses={200: {"content": {"image/png": {}, "image/jpeg": {}}}},
)
def shared_document_preview(
    activity_id: str, document_id: str, request: Request, auth: Auth
) -> Response:
    return shared_document_bytes(activity_id, document_id, request, auth, inline=True)


class PartnerExportInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    format: Literal["csv"]


@router.post(
    "/ptas/{pta_id}/exports",
    response_class=Response,
    openapi_extra=MUTATION_HEADERS,
    responses={
        200: {
            "content": {"text/csv": {"schema": {"type": "string", "format": "binary"}}}
        }
    },
)
def export_pta(
    pta_id: str, body: PartnerExportInput, request: Request, auth: Auth
) -> Response:
    with Session(auth.engine) as db, db.begin():
        locked_read(db)
        auth.guard(db, *evidence(request, auth))
        actor, partner = partner_principal(db, auth, evidence(request, auth)[0])
        pta = db.get(AnnualPTA, pta_id)
        project = db.get(Project, pta.project_id) if pta else None
        if (
            not pta
            or pta.context_id != CONTEXT
            or not project
            or project.context_id != CONTEXT
            or project.partner_id != partner.id
            or not db.scalar(select(visible_pta(pta.id)))
        ):
            raise AuthError(404, "portal_resource_not_found")
        rows = annual_csv.current_rows(db, pta)
        metrics = annual_metrics_data(db, pta, cutoff_value(db, None))
        export_id = str(uuid4())
        content = partner_csv(
            export_id=export_id,
            partner_name=partner.name,
            project_reference=project.reference,
            project_name=project.name,
            year=pta.year,
            metrics=metrics,
            rows=rows,
        )
        auth.audit(
            db,
            "pta.export",
            actor.id,
            export_id,
            details={
                "format": body.format,
                "role": actor.role,
                "pta_id": pta.id,
                "row_count": len(rows),
                "byte_size": len(content),
                "sha256": hashlib.sha256(content).hexdigest(),
                "as_of": metrics["as_of"],
            },
        )
        filename = f"pta-partenaire-{pta.year}-{export_id}.csv"
    return Response(
        content,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Length": str(len(content)),
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )
