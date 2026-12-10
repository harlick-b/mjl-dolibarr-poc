from fastapi import APIRouter, Depends, Request, Response
from fastapi.security import APIKeyCookie

from app.controllers.partner_activity_fiche import create_partner_activity_fiche
from app.serializers.authentication import ErrorResponse
from app.webapi.authentication import Auth, evidence


class PDFResponse(Response):
    media_type = "application/pdf"


router = APIRouter(
    prefix="/api/v1/partner-portal/activities/{activity_id}",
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


@router.get("/fiche.pdf", response_class=PDFResponse)
def retrieve(activity_id: str, request: Request, auth: Auth) -> Response:
    artifact = create_partner_activity_fiche(
        auth, evidence(request, auth)[0], activity_id
    )
    return PDFResponse(
        content=artifact.content,
        headers={
            "Content-Disposition": f'attachment; filename="{artifact.filename}"',
            "Content-Length": str(len(artifact.content)),
        },
    )
