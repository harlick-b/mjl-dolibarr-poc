from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyCookie

from app.controllers.ptas import create_pta, update_pta
from app.core.pagination import list_args
from app.query.ptas import (
    list_pta_activity_agents,
    list_ptas,
    retrieve_pta_context,
    retrieve_pta_dashboard,
    retrieve_pta_metrics,
)
from app.serializers.authentication import ErrorResponse
from app.serializers.ptas import (
    AnnualMetricsOutput,
    DashboardOutput,
    PTAActivityAgentList,
    PTAContextRead,
    PTACreate,
    PTAList,
    PTARead,
    PTAUpdate,
)
from app.webapi.authentication import Auth, evidence
from app.webapi.contracts import MUTATION_HEADERS

router = APIRouter(
    prefix="/api/v1",
    tags=["PTAs"],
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


@router.get("/ptas/", response_model=PTAList)
def listing(
    request: Request,
    auth: Auth,
    args: Annotated[tuple[int, str | None], Depends(list_args)],
) -> dict[str, object]:
    return list_ptas(auth, evidence(request, auth)[0], *args)


@router.get("/projects/{identifier}/ptas/", response_model=PTAList)
def project_listing(
    identifier: str,
    request: Request,
    auth: Auth,
    args: Annotated[tuple[int, str | None], Depends(list_args)],
) -> dict[str, object]:
    return list_ptas(auth, evidence(request, auth)[0], *args, project_id=identifier)


@router.post(
    "/projects/{identifier}/ptas/",
    status_code=201,
    response_model=PTARead,
    openapi_extra=MUTATION_HEADERS,
)
def create(
    identifier: str, body: PTACreate, request: Request, auth: Auth
) -> JSONResponse:
    payload = create_pta(auth, evidence(request, auth), identifier, body)
    response = JSONResponse(payload, status_code=201)
    response.headers["Location"] = (
        f"{auth.policy.origin}/api/v1/projects/{identifier}/ptas/{body.year}/"
    )
    return response


@router.put(
    "/ptas/{identifier}/",
    response_model=PTARead,
    openapi_extra=MUTATION_HEADERS,
)
def update(
    identifier: str, body: PTAUpdate, request: Request, auth: Auth
) -> dict[str, object]:
    return update_pta(auth, evidence(request, auth), identifier, body)


@router.get("/projects/{identifier}/ptas/{year}/", response_model=PTAContextRead)
def retrieve_context(
    identifier: str,
    year: int,
    request: Request,
    auth: Auth,
    as_of: Annotated[str | None, Query()] = None,
) -> dict[str, object]:
    return retrieve_pta_context(
        auth, evidence(request, auth)[0], identifier, year, as_of
    )


@router.get("/ptas/{identifier}/metrics/", response_model=AnnualMetricsOutput)
def retrieve_metrics(
    identifier: str, request: Request, auth: Auth
) -> dict[str, object]:
    return retrieve_pta_metrics(auth, evidence(request, auth)[0], identifier)


@router.get("/ptas/{identifier}/dashboard/", response_model=DashboardOutput)
def retrieve_dashboard(
    identifier: str, request: Request, auth: Auth
) -> dict[str, object]:
    return retrieve_pta_dashboard(auth, evidence(request, auth)[0], identifier)


@router.get("/ptas/{identifier}/activity-agents/", response_model=PTAActivityAgentList)
def activity_agents(
    identifier: str,
    request: Request,
    auth: Auth,
    args: Annotated[tuple[int, str | None], Depends(list_args)],
    q: Annotated[str, Query(max_length=200)] = "",
    selected: UUID | None = None,
) -> dict[str, object]:
    return list_pta_activity_agents(
        auth, evidence(request, auth)[0], identifier, *args, q, selected
    )
