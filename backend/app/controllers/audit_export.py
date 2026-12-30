import csv
import hashlib
from dataclasses import dataclass
from datetime import datetime
from io import StringIO
from typing import Any, cast
from uuid import uuid4

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.audit.filters import (
    history_conditions,
    significant_history_condition,
)
from app.audit.presentation import projected_rows
from app.audit.vocabulary import ACTION_LABELS
from app.auth.authorization import permissions_for
from app.auth.models import Audit
from app.controllers.authentication import AuthError, AuthService
from app.core.branding import APP_NAME, APP_SLUG
from app.planning.core.service import (
    principal,
)
from app.query.audit_filter_options import (
    authorized_history_actions,
    visible_audit_condition,
)
from app.serializers.audit_export import AuditExportInput


@dataclass(frozen=True)
class AuditExportArtifact:
    content: bytes
    filename: str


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
        ("Périmètre", f"Historique global {APP_NAME} autorisé"),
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
                        f"{change['field']} : {change['before'] or '-'}"
                        f" → {change['after'] or '-'}"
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


def create_audit_export(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    filters: dict[str, str],
    body: AuditExportInput,
) -> AuditExportArtifact:
    with Session(auth.engine) as db, db.begin():
        db.execute(text("SELECT pg_advisory_xact_lock_shared(1843201)"))
        actor = principal(
            db,
            auth,
            *credentials,
            roles={
                "ADMIN_PLATEFORME",
                "GARDE_DES_SCEAUX",
                "OBSERVATEUR",
                "AGENT_SAISIE",
                "AGENT_VERIFICATEUR",
                "VALIDATEUR_DEFINITIF",
            },
            mutation=True,
        )
        actions = authorized_history_actions(db, actor, export=True)
        if not actions:
            raise AuthError(403, "business_forbidden")
        export_conditions = history_conditions(
            filters,
            ACTION_LABELS,
            actions,
            submitted_only=actor.role_profile in {"GARDE_DES_SCEAUX", "OBSERVATEUR"},
        )
        export_conditions.append(significant_history_condition())
        if actor.role != "ADMIN_PLATEFORME":
            export_conditions.append(visible_audit_condition(db, actor))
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
            projected_rows(
                db,
                rows,
                human_details=True,
                can_read_expenses=actor.role == "ADMIN_PLATEFORME"
                or permissions_for(db, actor).allows("expense.read"),
                submitted_only=actor.role_profile
                in {"GARDE_DES_SCEAUX", "OBSERVATEUR"},
            ),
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
        filename = f"{APP_SLUG}-historique-audit-{export_id}.csv"
        return AuditExportArtifact(content=artifact, filename=filename)
