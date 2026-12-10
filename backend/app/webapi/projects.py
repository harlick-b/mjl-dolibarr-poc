from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyCookie

from app.controllers.projects import create_project, update_project
from app.controllers.reviewer_settings import reviewer_options, update_reviewer_settings
from app.core.pagination import list_args
from app.query.projects import list_projects, retrieve_project
from app.serializers.authentication import ErrorResponse
from app.serializers.projects import (
    ProjectClose,
    ProjectCreate,
    ProjectEdit,
    ProjectList,
    ProjectRead,
    ReviewerOptions,
    ReviewerSettings,
)
from app.webapi.authentication import Auth, evidence
from app.webapi.contracts import MUTATION_HEADERS

router = APIRouter(
    prefix="/api/v1/projects",
    tags=["Projects"],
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


@router.get("/", response_model=ProjectList)
def listing(
    request: Request,
    auth: Auth,
    args: Annotated[tuple[int, str | None], Depends(list_args)],
    state: Annotated[Literal["active", "closed"] | None, Query()] = None,
) -> dict[str, object]:
    return list_projects(auth, evidence(request, auth)[0], *args, state)


@router.post(
    "/", status_code=201, response_model=ProjectRead, openapi_extra=MUTATION_HEADERS
)
def create(body: ProjectCreate, request: Request, auth: Auth) -> JSONResponse:
    payload = create_project(auth, evidence(request, auth), body)
    response = JSONResponse(payload, status_code=201)
    response.headers["Location"] = (
        f"{auth.policy.origin}/api/v1/projects/{payload['id']}/"
    )
    return response


@router.get("/reviewer-options/", response_model=ReviewerOptions)
def reviewer_options_route(request: Request, auth: Auth) -> dict[str, object]:
    return reviewer_options(auth, evidence(request, auth))


@router.put(
    "/{identifier}/reviewer-settings/",
    response_model=dict,
    openapi_extra=MUTATION_HEADERS,
)
def reviewer_settings_route(
    identifier: str, body: ReviewerSettings, request: Request, auth: Auth
) -> dict[str, object]:
    return update_reviewer_settings(auth, evidence(request, auth), identifier, body)


@router.get("/{identifier}/", response_model=ProjectRead)
def retrieve(identifier: str, request: Request, auth: Auth) -> dict[str, object]:
    return retrieve_project(auth, evidence(request, auth)[0], identifier)


@router.put(
    "/{identifier}/", response_model=ProjectRead, openapi_extra=MUTATION_HEADERS
)
def update(
    identifier: str,
    body: ProjectEdit | ProjectClose,
    request: Request,
    auth: Auth,
) -> dict[str, object]:
    return update_project(auth, evidence(request, auth), identifier, body)
