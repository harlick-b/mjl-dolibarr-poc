from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request
from fastapi.security import APIKeyCookie

from app.core.pagination import list_args
from app.query.audit_history import history_page
from app.serializers.audit_history import ActivityAuditList
from app.serializers.authentication import ErrorResponse
from app.webapi.authentication import Auth, evidence

router = APIRouter(
    prefix="/api/v1/activities",
    tags=["Activity history"],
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
        status: {"model": ErrorResponse} for status in (401, 403, 404, 422, 429, 503)
    },
)


@router.get("/{identifier}/history/", response_model=ActivityAuditList)
def listing(
    identifier: str,
    request: Request,
    auth: Auth,
    pagination: Annotated[tuple[int, str | None], Depends(list_args)],
) -> dict[str, Any]:
    return history_page(
        auth,
        evidence(request, auth)[0],
        pagination,
        {"activity": identifier},
        activity_id=identifier,
    )
