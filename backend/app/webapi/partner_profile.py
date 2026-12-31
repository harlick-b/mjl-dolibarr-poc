from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import Response
from fastapi.security import APIKeyCookie

from app.controllers.partner_logo import read_own_partner_logo
from app.planning.operations.document_storage import PostgresPartnerLogoStore
from app.query.partner_profile import retrieve_partner_profile
from app.serializers.authentication import ErrorResponse
from app.serializers.partner_profile import PartnerProfileRead
from app.webapi.authentication import Auth, evidence

LogoStore = Annotated[PostgresPartnerLogoStore, Depends(PostgresPartnerLogoStore)]

router = APIRouter(
    prefix="/api/v1/partner-portal/profile",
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
    responses={status: {"model": ErrorResponse} for status in (401, 403, 429, 503)},
)


@router.get("/", response_model=PartnerProfileRead)
def retrieve(request: Request, auth: Auth) -> dict[str, str]:
    return retrieve_partner_profile(auth, evidence(request, auth)[0])


@router.get("/logo/", response_class=Response)
def logo(request: Request, auth: Auth, storage: LogoStore) -> Response:
    body, media_type = read_own_partner_logo(
        auth, evidence(request, auth)[0], storage=storage
    )
    return Response(
        body,
        media_type=media_type,
        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )
