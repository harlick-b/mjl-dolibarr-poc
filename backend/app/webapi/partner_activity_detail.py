from typing import Any

from fastapi import APIRouter, Depends, Request
from fastapi.security import APIKeyCookie

from app.query.partner_activity_detail import retrieve_partner_activity
from app.serializers.authentication import ErrorResponse
from app.serializers.partner_activity_detail import PartnerActivityDetail
from app.webapi.authentication import Auth, evidence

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
        status: {"model": ErrorResponse} for status in (401, 403, 404, 409, 429, 503)
    },
)


@router.get("/", response_model=PartnerActivityDetail)
def retrieve(activity_id: str, request: Request, auth: Auth) -> dict[str, Any]:
    return retrieve_partner_activity(auth, evidence(request, auth)[0], activity_id)
