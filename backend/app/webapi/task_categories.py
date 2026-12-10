from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyCookie

from app.controllers.task_categories import create_task_category
from app.core.pagination import list_args
from app.query.task_categories import list_task_categories
from app.serializers.authentication import ErrorResponse
from app.serializers.task_categories import (
    TaskCategoryList,
    TaskCategoryRead,
    TaskCategoryWrite,
)
from app.webapi.authentication import Auth, evidence
from app.webapi.contracts import MUTATION_HEADERS

router = APIRouter(
    prefix="/api/v1/task-categories",
    tags=["Task categories"],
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


@router.get("/", response_model=TaskCategoryList)
def listing(
    request: Request,
    auth: Auth,
    args: Annotated[tuple[int, str | None], Depends(list_args)],
) -> dict[str, object]:
    return list_task_categories(auth, evidence(request, auth)[0], *args)


@router.post(
    "/",
    status_code=201,
    response_model=TaskCategoryRead,
    openapi_extra=MUTATION_HEADERS,
)
def create(body: TaskCategoryWrite, request: Request, auth: Auth) -> JSONResponse:
    payload = create_task_category(auth, evidence(request, auth), body)
    response = JSONResponse(payload, status_code=201)
    response.headers["Location"] = (
        f"{auth.policy.origin}/api/v1/task-categories/{payload['id']}/"
    )
    return response
