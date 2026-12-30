import hashlib
from dataclasses import dataclass
from uuid import uuid4

from sqlalchemy.orm import Session

from app.auth.authorization import permissions_for
from app.controllers.authentication import AuthError, AuthService
from app.core.branding import APP_SLUG
from app.planning.core.service import (
    locked_read,
    principal,
)
from app.planning.reports import annual_export
from app.planning.reports.annual_pdf import pdf_artifact
from app.planning.reports.annual_report import XLSX_MEDIA_TYPE, workbook_artifact
from app.query.annual_pta_export import annual_pta_export_data
from app.serializers.annual_pta_export import AnnualPTAExport


@dataclass(frozen=True)
class AnnualPTAExportArtifact:
    content: bytes
    media_type: str
    filename: str


def build_annual_pta_export(
    auth: AuthService,
    credentials: tuple[str | None, str | None],
    identifier: str,
    body: AnnualPTAExport,
) -> AnnualPTAExportArtifact:
    with Session(auth.engine) as db, db.begin():
        locked_read(db)
        actor = principal(
            db, auth, *credentials, permission="pta.export", mutation=True
        )
        rights = permissions_for(db, actor)
        if not all(
            rights.allows(key)
            for key in ("execution.read", "expense.read", "finance.read")
        ):
            raise AuthError(403, "business_forbidden")
        data = annual_pta_export_data(
            db,
            identifier,
            submitted_only=actor.role_profile in {"GARDE_DES_SCEAUX", "OBSERVATEUR"},
        )
        pta = data.pta
        rows = data.rows
        export_id = str(uuid4())
        metadata = annual_export.export_metadata(
            export_id=export_id,
            generated_at=auth.now(db).isoformat(),
            actor_email=actor.email,
            partner=data.partner,
            project=data.project,
            pta=pta,
            metrics=data.metrics,
            rows=rows,
        )
        if body.format == "csv":
            content = annual_export.artifact(metadata, rows)
            media_type = "text/csv; charset=utf-8"
        elif body.format == "xlsx":
            content = workbook_artifact(metadata, rows)
            media_type = XLSX_MEDIA_TYPE
        else:
            content = pdf_artifact(metadata, rows)
            media_type = "application/pdf"
        auth.audit(
            db,
            "pta.export",
            actor.id,
            export_id,
            details={
                "format": body.format,
                "pta_id": pta.id,
                "row_count": len(rows),
                "byte_size": len(content),
                "sha256": hashlib.sha256(content).hexdigest(),
                "as_of": data.metrics["as_of"],
            },
        )
        return AnnualPTAExportArtifact(
            content,
            media_type,
            f"{APP_SLUG}-pta-{pta.year}-{export_id}.{body.format}",
        )
