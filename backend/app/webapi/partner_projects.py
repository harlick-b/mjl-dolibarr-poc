from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.security import APIKeyCookie

from app.core.pagination import list_args
from app.query.partner_projects import list_partner_projects
from app.serializers.authentication import ErrorResponse
from app.serializers.partner_projects import PartnerProjectList
from app.webapi.authentication import Auth, evidence

router = APIRouter(
    prefix="/api/v1/partner-portal/projects",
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
        status: {"model": ErrorResponse} for status in (401, 403, 422, 429, 503)
    },
)


@router.get("/", response_model=PartnerProjectList)
def listing(
    request: Request,
    auth: Auth,
    args: Annotated[tuple[int, str | None], Depends(list_args)],
) -> dict[str, object]:
    return list_partner_projects(auth, evidence(request, auth)[0], *args)
