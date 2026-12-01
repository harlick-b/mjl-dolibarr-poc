from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from fastapi.security import APIKeyCookie

from app.core.pagination import list_args
from app.query.pta_activities import list_pta_activities
from app.serializers.authentication import ErrorResponse
from app.serializers.pta_activities import PTAActivityList
from app.webapi.authentication import Auth, evidence

router = APIRouter(
    prefix="/api/v1/ptas/{identifier}/activities",
    tags=["PTA activities"],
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


@router.get("/", response_model=PTAActivityList)
def listing(
    identifier: str,
    request: Request,
    auth: Auth,
    args: Annotated[tuple[int, str | None], Depends(list_args)],
    q: Annotated[str, Query(max_length=200)] = "",
    state: Literal[
        "",
        "draft",
        "amendment_draft",
        "submitted",
        "prevalidated",
        "returned_supervisor",
        "returned_validator",
        "approved",
        "withdrawn",
        "closed",
        "returned",
    ] = "",
    review: Literal["", "mine"] = "",
    agent: UUID | None = None,
    period_from: Annotated[date | None, Query(alias="from")] = None,
    period_to: Annotated[date | None, Query(alias="to")] = None,
) -> dict[str, object]:
    return list_pta_activities(
        auth,
        evidence(request, auth)[0],
        identifier,
        *args,
        q,
        state,
        review,
        agent,
        period_from,
        period_to,
    )
