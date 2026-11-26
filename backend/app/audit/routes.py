import csv
import hashlib
from datetime import datetime
from io import StringIO
from typing import Annotated, Any, cast
from uuid import uuid4

from fastapi import APIRouter, Depends, Request, Response
from fastapi.security import APIKeyCookie
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.audit.filters import (
    history_conditions,
    history_filters,
)
from app.audit.presentation import projected_rows
from app.audit.vocabulary import ACTION_LABELS, visible_actions
from app.auth.dto import ErrorResponse
from app.auth.models import Audit
from app.auth.routes import Auth, evidence
from app.auth.service import AuthError
from app.core.pagination import list_args
from app.planning.core.service import (
    principal,
)
from app.query.audit_filter_options import visible_audit_condition
from app.query.audit_history import history_page
from app.serializers.audit_history import ActivityAuditList, ExportInput

router = APIRouter(
    prefix="/api/v1",
    tags=["Audit history"],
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
        status: {"model": ErrorResponse} for status in (401, 403, 422, 429, 503)
    },
)


def csv_cell(value: object) -> str:
    result = "" if value is None else str(value)
    if result.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + result
    return result


def export_csv(
    rows: list[dict[str, Any]],
    export_id: str,
    snapshot_at: str,
    generated_at: str,
    actor_email: str,
) -> bytes:
    output = StringIO(newline="")
    writer = csv.writer(output, delimiter=";", lineterminator="\r\n")
    metadata = (
        ("Identifiant export", export_id),
        ("Généré par", actor_email),
        ("Date de génération UTC", generated_at),
        ("Données capturées UTC", snapshot_at),
        ("Périmètre", "Historique global MJL autorisé"),
    )
    writer.writerows((csv_cell(key), csv_cell(value)) for key, value in metadata)
    writer.writerow(())
    writer.writerow(
        (
            "Identifiant événement",
            "Date et heure UTC",
            "Action",
            "Résultat",
            "Identifiant acteur",
            "Courriel acteur",
            "Référence activité",
            "Nom activité",
            "Modifications (avant → après)",
            "Élément concerné",
            "Motif",
            "Informations",
        )
    )
    for row in rows:
        actor = row["actor"] or {}
        activity = row["activity"] or {}
        writer.writerow(
            tuple(
                csv_cell(value)
                for value in (
                    row["id"],
                    row["occurred_at"],
                    row["label"],
                    row["outcome"],
                    actor.get("id"),
                    actor.get("email"),
                    activity.get("reference"),
                    activity.get("name"),
                    " ; ".join(
                        f"{change['field']} : {change['before'] or '—'}"
                        f" → {change['after'] or '—'}"
                        for change in row["changes"]
                    ),
                    row["subject"],
                    row["reason"],
                    " ; ".join(
                        f"{fact['field']} : {fact['after']}" for fact in row["facts"]
                    ),
                )
            )
        )
    return ("\ufeff" + output.getvalue()).encode("utf-8")


@router.get("/activities/{identifier}/history", response_model=ActivityAuditList)
def activity_history(
    identifier: str,
    request: Request,
    auth: Auth,
    pagination: Annotated[tuple[int, str | None], Depends(list_args)],
) -> dict[str, Any]:
    return history_page(
        auth,
        evidence(request, auth)[0],
        pagination,
        {"activity": identifier},
        activity_id=identifier,
    )


@router.post(
    "/reports/audit/exports",
    response_class=Response,
    responses={
        200: {
            "description": "Export CSV audité de l’historique global.",
            "content": {"text/csv": {"schema": {"type": "string", "format": "binary"}}},
        }
    },
)
def audit_export(
    body: ExportInput,
    request: Request,
    auth: Auth,
    filters: Annotated[dict[str, str], Depends(history_filters)],
) -> Response:
    with Session(auth.engine) as db, db.begin():
        db.execute(text("SELECT pg_advisory_xact_lock_shared(1843201)"))
        secret, csrf = evidence(request, auth)
        actor = principal(
            db,
            auth,
            secret,
            csrf,
            roles={"VALIDATEUR_DEFINITIF", "ADMIN_PLATEFORME"},
            mutation=True,
        )
        export_conditions = history_conditions(
            filters, ACTION_LABELS, visible_actions(actor.role)
        )
        if actor.role == "VALIDATEUR_DEFINITIF":
            export_conditions.append(visible_audit_condition(actor))
        selected = (
            select(Audit.id)
            .where(*export_conditions)
            .order_by(Audit.id)
            .limit(10001)
            .subquery()
        )
        raw_snapshot, raw_event_ids = db.execute(
            select(
                func.statement_timestamp(), func.array_agg(selected.c.id)
            ).prefix_with("/* audit_export_snapshot */")
        ).one()
        snapshot = cast(datetime, raw_snapshot)
        event_ids = cast(list[int], raw_event_ids or [])
        # The IDs and advertised time come from one statement. Audit rows are
        # append-only; the shared lifecycle lock keeps their User/Activity
        # projections stable while they are materialized below.
        rows = (
            list(
                db.scalars(
                    select(Audit)
                    .where(Audit.id.in_(event_ids))
                    .order_by(Audit.occurred_at.desc(), Audit.id.desc())
                )
            )
            if event_ids
            else []
        )
        if len(rows) > 10_000:
            raise AuthError(422, "selection_too_large")
        snapshot_at = snapshot.isoformat()
        export_id = str(uuid4())
        generated_at = auth.now(db).isoformat()
        artifact = export_csv(
            projected_rows(db, rows),
            export_id,
            snapshot_at,
            generated_at,
            actor.email,
        )
        digest = hashlib.sha256(artifact).hexdigest()
        auth.audit(
            db,
            "audit.export",
            actor.id,
            export_id,
            details={
                "format": body.format,
                "row_count": len(rows),
                "byte_size": len(artifact),
                "sha256": digest,
                "as_of": snapshot_at,
            },
        )
        filename = f"historique-audit-{export_id}.csv"
        return Response(
            artifact,
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Content-Length": str(len(artifact)),
            },
        )
