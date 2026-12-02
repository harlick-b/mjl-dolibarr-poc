from fastapi import APIRouter, Depends, Request
from fastapi.security import APIKeyCookie
from starlette.responses import Response

from app.controllers.activity_fiche import build_activity_fiche
from app.core.branding import APP_SLUG
from app.serializers.authentication import ErrorResponse
from app.webapi.authentication import Auth, evidence

router = APIRouter(
    prefix="/api/v1/activities/{identifier}",
    tags=["PTA Activity Fiche"],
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
        status: {"model": ErrorResponse} for status in (401, 403, 404, 409, 429, 503)
    },
)


class PDFResponse(Response):
    media_type = "application/pdf"


@router.get("/fiche.pdf", response_class=PDFResponse)
def activity_fiche(identifier: str, request: Request, auth: Auth) -> Response:
    fiche = build_activity_fiche(auth, evidence(request, auth)[0], identifier)
    return PDFResponse(
        content=fiche.content,
        headers={
            "Content-Disposition": (
                f'attachment; filename="{APP_SLUG}-fiche-{fiche.reference}.pdf"'
            ),
            "Content-Length": str(len(fiche.content)),
        },
    )
