from fastapi import APIRouter, Depends, Request
from fastapi.security import APIKeyCookie

from app.query.partner_profile import retrieve_partner_profile
from app.serializers.authentication import ErrorResponse
from app.serializers.partner_profile import PartnerProfileRead
from app.webapi.authentication import Auth, evidence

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
