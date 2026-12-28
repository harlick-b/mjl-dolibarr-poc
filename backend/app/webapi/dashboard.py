from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Request
from fastapi.security import APIKeyCookie

from app.query.dashboard import attention, options, report
from app.serializers.authentication import ErrorResponse
from app.serializers.dashboard import (
    AttentionFilters,
    AttentionPage,
    ContributionPage,
    DashboardContributions,
    DashboardFilters,
    DashboardOptions,
    DashboardReport,
    OptionPage,
)
from app.webapi.authentication import Auth, evidence

router = APIRouter(
    prefix="/api/v1/dashboard",
    tags=["Dashboard"],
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


@router.get("/", response_model=DashboardReport, response_model_exclude_unset=True)
def retrieve(
    request: Request, auth: Auth, filters: Annotated[DashboardFilters, Query()]
) -> dict[str, Any]:
    return report(auth, evidence(request, auth)[0], filters)


@router.get("/options/", response_model=OptionPage)
def retrieve_options(
    request: Request, auth: Auth, filters: Annotated[DashboardOptions, Query()]
) -> dict[str, Any]:
    return options(auth, evidence(request, auth)[0], filters)


@router.get(
    "/contributions/",
    response_model=ContributionPage,
    response_model_exclude_unset=True,
)
def retrieve_contributions(
    request: Request, auth: Auth, filters: Annotated[DashboardContributions, Query()]
) -> dict[str, Any]:
    return report(auth, evidence(request, auth)[0], filters)


@router.get("/attention/", response_model=AttentionPage)
def retrieve_attention(
    request: Request, auth: Auth, filters: Annotated[AttentionFilters, Query()]
) -> dict[str, Any]:
    return attention(auth, evidence(request, auth)[0], filters)
