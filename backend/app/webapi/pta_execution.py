from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from fastapi.security import APIKeyCookie

from app.core.pagination import list_args
from app.query.pta_execution import list_pta_execution, list_pta_execution_agents
from app.serializers.authentication import ErrorResponse
from app.serializers.pta_execution import PTAExecutionAgentList, PTAExecutionList
from app.webapi.authentication import Auth, evidence

router = APIRouter(
    prefix="/api/v1/ptas/{identifier}/execution",
    tags=["PTA execution"],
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


@router.get("/", response_model=PTAExecutionList)
def listing(
    identifier: str,
    request: Request,
    auth: Auth,
    args: Annotated[tuple[int, str | None], Depends(list_args)],
    q: Annotated[str, Query(max_length=200)] = "",
    state: Literal[
        "", "ongoing", "physical", "review", "transfer", "reversal", "ready", "closed"
    ] = "",
    agent: UUID | None = None,
    period_from: Annotated[date | None, Query(alias="from")] = None,
    period_to: Annotated[date | None, Query(alias="to")] = None,
) -> dict[str, object]:
    return list_pta_execution(
        auth,
        evidence(request, auth)[0],
        identifier,
        *args,
        q,
        state,
        agent,
        period_from,
        period_to,
    )


@router.get("/agents/", response_model=PTAExecutionAgentList)
def agents(
    identifier: str,
    request: Request,
    auth: Auth,
    args: Annotated[tuple[int, str | None], Depends(list_args)],
    q: Annotated[str, Query(max_length=200)] = "",
    selected: UUID | None = None,
) -> dict[str, object]:
    return list_pta_execution_agents(
        auth, evidence(request, auth)[0], identifier, *args, q, selected
    )
