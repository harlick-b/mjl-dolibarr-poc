from __future__ import annotations

import hashlib
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, Request, Response
from fastapi.security import APIKeyCookie
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.dto import ErrorResponse
from app.auth.routes import Auth, evidence
from app.auth.service import AuthError
from app.partner_portal.access import partner_principal
from app.partner_portal.export import artifact as partner_csv
from app.partner_portal.visibility import visible_pta
from app.planning.core.models import AnnualPTA, Project
from app.planning.core.presentation import annual_metrics_data
from app.planning.core.service import (
    CONTEXT,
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
