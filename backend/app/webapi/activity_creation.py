from fastapi import APIRouter, BackgroundTasks, Depends, Request
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyCookie

from app.controllers.activity_creation import create_activity
from app.planning.notifications.assignment_notifications import (
    deliver_assignment_notification,
)
from app.serializers.activity_creation import ActivityBriefCreate, ActivityCreate
from app.serializers.activity_detail import ActivityOutput
from app.serializers.authentication import ErrorResponse
from app.webapi.authentication import Auth, evidence
from app.webapi.contracts import MUTATION_HEADERS

router = APIRouter(
    prefix="/api/v1/projects/{identifier}/ptas/{year}/activities",
    tags=["Activities"],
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


@router.post(
    "/",
    status_code=201,
    response_model=ActivityOutput,
    responses={200: {"model": ActivityOutput, "description": "Idempotent replay"}},
    openapi_extra=MUTATION_HEADERS,
)
def create(
    identifier: str,
    year: int,
    body: ActivityCreate | ActivityBriefCreate,
    request: Request,
    auth: Auth,
    background_tasks: BackgroundTasks,
) -> JSONResponse:
    result = create_activity(auth, evidence(request, auth), identifier, year, body)
    for notification_id in result.notification_ids:
        background_tasks.add_task(
            deliver_assignment_notification, auth, notification_id
        )
    payload = ActivityOutput.model_validate(result.payload).model_dump()
    response = JSONResponse(payload, status_code=result.status)
    if result.status == 201:
        response.headers["Location"] = (
            f"{auth.policy.origin}/api/v1/activities/{result.identifier}/"
        )
    return response
