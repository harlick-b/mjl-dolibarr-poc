from fastapi import APIRouter, BackgroundTasks, Depends, Request
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyCookie

from app.controllers.activity_review import decide_activity
from app.planning.notifications.workflow_notifications import (
    deliver_workflow_notification,
)
from app.serializers.activity_revision import DecisionInput, DecisionOutput
from app.serializers.authentication import ErrorResponse
from app.webapi.authentication import Auth, evidence
from app.webapi.contracts import MUTATION_HEADERS

router = APIRouter(
    prefix="/api/v1/activities/{identifier}/revisions/{revision_id}/decisions",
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
    response_model=DecisionOutput,
    openapi_extra=MUTATION_HEADERS,
)
def create(
    identifier: str,
    revision_id: str,
    body: DecisionInput,
    request: Request,
    background_tasks: BackgroundTasks,
    auth: Auth,
) -> JSONResponse:
    result = decide_activity(
        auth,
        *evidence(request, auth),
        identifier,
        revision_id,
        body.expected_version,
        body.decision,
        body.reason,
        body.requested_amount,
    )
    if result.deliver_notifications:
        for notification_id in result.notification_ids:
            background_tasks.add_task(
                deliver_workflow_notification, auth, notification_id
            )
    # The controller payload contains audit identity for internal follow-up;
    # apply the public response contract before it crosses the HTTP boundary.
    payload = DecisionOutput.model_validate(result.payload).model_dump()
    response = JSONResponse(payload, status_code=201)
    response.headers["Location"] = f"{auth.policy.origin}{result.location}"
    return response
