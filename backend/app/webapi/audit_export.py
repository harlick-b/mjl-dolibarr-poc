from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response
from fastapi.security import APIKeyCookie

from app.audit.filters import history_filters
from app.controllers.audit_export import create_audit_export
from app.serializers.audit_export import AuditExportInput
from app.serializers.authentication import ErrorResponse
from app.webapi.authentication import Auth, evidence

router = APIRouter(
    prefix="/api/v1/reports/audit/exports",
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


@router.post(
    "/",
    response_class=Response,
    responses={
        200: {
            "description": "Export CSV audité de l’historique global.",
            "content": {"text/csv": {"schema": {"type": "string", "format": "binary"}}},
        }
    },
)
def export(
    body: AuditExportInput,
    request: Request,
    auth: Auth,
    filters: Annotated[dict[str, str], Depends(history_filters)],
) -> Response:
    artifact = create_audit_export(auth, evidence(request, auth), filters, body)
    return Response(
        artifact.content,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{artifact.filename}"',
            "Content-Length": str(len(artifact.content)),
        },
    )
