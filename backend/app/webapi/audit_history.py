from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request
from fastapi.security import APIKeyCookie

from app.audit.filters import history_filters
from app.core.pagination import list_args
from app.query.audit_history import history_page
from app.serializers.audit_history import AuditList
from app.serializers.authentication import ErrorResponse
from app.webapi.authentication import Auth, evidence

router = APIRouter(
    prefix="/api/v1/audit-events",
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


@router.get("/", response_model=AuditList)
def listing(
    request: Request,
    auth: Auth,
    pagination: Annotated[tuple[int, str | None], Depends(list_args)],
    filters: Annotated[dict[str, str], Depends(history_filters)],
) -> dict[str, Any]:
    return history_page(auth, evidence(request, auth)[0], pagination, filters)
