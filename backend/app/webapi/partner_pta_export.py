from fastapi import APIRouter, Depends, Request, Response
from fastapi.security import APIKeyCookie

from app.controllers.partner_pta_export import create_partner_pta_export
from app.serializers.authentication import ErrorResponse
from app.serializers.partner_pta_export import PartnerPTAExportInput
from app.webapi.authentication import Auth, evidence
from app.webapi.contracts import MUTATION_HEADERS

router = APIRouter(
    prefix="/api/v1/partner-portal/ptas/{pta_id}/exports",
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


@router.post(
    "/",
    response_class=Response,
    openapi_extra=MUTATION_HEADERS,
    responses={
        200: {
            "content": {"text/csv": {"schema": {"type": "string", "format": "binary"}}}
        }
    },
)
def export(
    pta_id: str, body: PartnerPTAExportInput, request: Request, auth: Auth
) -> Response:
    artifact = create_partner_pta_export(auth, evidence(request, auth), pta_id, body)
    return Response(
        artifact.content,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{artifact.filename}"',
            "Content-Length": str(len(artifact.content)),
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )
