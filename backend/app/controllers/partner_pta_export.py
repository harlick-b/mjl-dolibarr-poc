import hashlib
from dataclasses import dataclass
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.authorization import permissions_for
from app.controllers.authentication import AuthError, AuthService
from app.core.branding import APP_SLUG
from app.partner_portal.access import partner_principal
from app.partner_portal.export import artifact as partner_csv
from app.partner_portal.visibility import visible_pta
from app.planning.core.models import AnnualPTA, Project
from app.planning.core.presentation import annual_metrics_data
from app.planning.core.service import CONTEXT, cutoff_value, locked_read
from app.query.annual_pta_export import current_rows
from app.serializers.partner_pta_export import PartnerPTAExportInput


@dataclass(frozen=True)
class PartnerPTAExportArtifact:
    content: bytes
    filename: str


def create_partner_pta_export(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    pta_id: str,
    body: PartnerPTAExportInput,
) -> PartnerPTAExportArtifact:
    with Session(auth.engine) as db, db.begin():
        locked_read(db)
        auth.guard(db, *credentials)
        actor, partner = partner_principal(
            db, auth, credentials[0], permission="pta.export"
        )
        rights = permissions_for(db, actor)
        if not all(
            rights.allows(key)
            for key in ("execution.read", "expense.read", "finance.read")
        ):
            raise AuthError(403, "business_forbidden")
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
        rows = current_rows(db, pta)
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
        return PartnerPTAExportArtifact(
            content=content,
            filename=f"{APP_SLUG}-pta-partenaire-{pta.year}-{export_id}.csv",
        )
