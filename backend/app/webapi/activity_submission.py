from fastapi import APIRouter, BackgroundTasks, Depends, Request
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyCookie

from app.controllers.activity_review import submit_activity
from app.planning.notifications.workflow_notifications import (
    deliver_workflow_notification,
)
from app.serializers.activity_revision import RevisionOutput, SubmissionInput
from app.serializers.authentication import ErrorResponse
from app.webapi.authentication import Auth, evidence
from app.webapi.contracts import MUTATION_HEADERS

router = APIRouter(
    prefix="/api/v1/activities/{identifier}/submissions",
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
    response_model=RevisionOutput,
    openapi_extra=MUTATION_HEADERS,
)
def create(
    identifier: str,
    body: SubmissionInput,
    request: Request,
    background_tasks: BackgroundTasks,
    auth: Auth,
) -> JSONResponse:
    result = submit_activity(
        auth,
        *evidence(request, auth),
        identifier,
        body.expected_version,
    )
    for notification_id in result.notification_ids:
        background_tasks.add_task(deliver_workflow_notification, auth, notification_id)
    response = JSONResponse(result.payload, status_code=201)
    response.headers["Location"] = f"{auth.policy.origin}{result.location}"
    return response
