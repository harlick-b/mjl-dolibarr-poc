from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Path, Query, Request
from fastapi.security import APIKeyCookie

from app.audit.filters import history_filters
from app.core.pagination import list_args
from app.query.audit_groups import (
    group_events_page,
    group_filter_options,
    group_history_page,
)
from app.serializers.audit_filter_options import FilterOptions
from app.serializers.audit_history import AuditGroupEventList, AuditGroupList
from app.serializers.authentication import ErrorResponse
from app.webapi.authentication import Auth, evidence

router = APIRouter(
    prefix="/api/v1/audit-groups",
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
        status: {"model": ErrorResponse} for status in (401, 403, 404, 422, 429, 503)
    },
)


@router.get("/", response_model=AuditGroupList)
def listing(
    request: Request,
    auth: Auth,
    pagination: Annotated[tuple[int, str | None], Depends(list_args)],
    filters: Annotated[dict[str, str], Depends(history_filters)],
    record_type: Annotated[str | None, Query(max_length=40)] = None,
) -> dict[str, Any]:
    filters = {
        **filters,
        **({"record_type": record_type} if record_type else {}),
        **(
            {"status": request.query_params["status"]}
            if "status" in request.query_params
            else {}
        ),
    }
    return group_history_page(
        auth,
        evidence(request, auth)[0],
        pagination,
        filters,
        record_type=record_type,
    )


@router.get("/{record_type}/{record_id}/events/", response_model=AuditGroupEventList)
def events(
    request: Request,
    auth: Auth,
    record_type: Annotated[str, Path(max_length=40)],
    record_id: Annotated[str, Path(min_length=1, max_length=80)],
    pagination: Annotated[tuple[int, str | None], Depends(list_args)],
) -> dict[str, Any]:
    return group_events_page(
        auth,
        evidence(request, auth)[0],
        record_type,
        record_id,
        pagination,
    )


@router.get("/filter-options/", response_model=FilterOptions)
def options(
    request: Request,
    auth: Auth,
    pagination: Annotated[tuple[int, str | None], Depends(list_args)],
    kind: Literal["record_type"],
    record_type: Annotated[str | None, Query(max_length=40)] = None,
) -> dict[str, Any]:
    return group_filter_options(
        auth, evidence(request, auth)[0], pagination, kind, record_type
    )
