from fastapi import APIRouter, Depends, Request
from fastapi.security import APIKeyCookie
from starlette.responses import Response

from app.controllers.annual_pta_export import build_annual_pta_export
from app.core.api_contracts import MUTATION_HEADERS
from app.planning.reports.annual_report import XLSX_MEDIA_TYPE
from app.serializers.annual_pta_export import AnnualPTAExport
from app.serializers.authentication import ErrorResponse
from app.webapi.authentication import Auth, evidence

router = APIRouter(
    prefix="/api/v1/ptas/{identifier}/exports",
    tags=["PTA annual export"],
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


@router.post(
    "/",
    response_class=Response,
    openapi_extra=MUTATION_HEADERS,
    responses={
        200: {
            "description": "Export CSV ou rapport de travail Excel/PDF du PTA courant.",
            "content": {
                "text/csv": {"schema": {"type": "string", "format": "binary"}},
                XLSX_MEDIA_TYPE: {"schema": {"type": "string", "format": "binary"}},
                "application/pdf": {"schema": {"type": "string", "format": "binary"}},
            },
        }
    },
)
def export(
    identifier: str, body: AnnualPTAExport, request: Request, auth: Auth
) -> Response:
    artifact = build_annual_pta_export(auth, evidence(request, auth), identifier, body)
    return Response(
        artifact.content,
        media_type=artifact.media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{artifact.filename}"',
            "Content-Length": str(len(artifact.content)),
        },
    )
