from typing import Annotated
from urllib.parse import urlsplit

from fastapi import APIRouter, BackgroundTasks, Depends, Request, Response
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.auth.client_address import client_address
from app.controllers.authentication import (
    AuthError,
    AuthService,
    request_id,
)
from app.serializers.authentication import (
    Acceptance,
    Anonymous,
    ChallengeSent,
    Code,
    ErrorResponse,
    Input,
    InvitationInput,
    Invited,
    Login,
    PasswordReset,
    PasswordSet,
    Pending,
    RecoveryCompletion,
    RecoveryProof,
    RecoveryRequest,
    RecoveryRequested,
    Verified,
)

router = APIRouter(
    prefix="/api/v1/auth",
    tags=["authentication"],
    responses={
        status: {"model": ErrorResponse}
        for status in (400, 401, 403, 409, 422, 429, 503)
    },
)


def service(request: Request) -> AuthService:
    auth: AuthService | None = request.app.state.auth
    if auth is None:
        raise AuthError(503, "authentication_unavailable")
    origin = urlsplit(auth.policy.origin)
    if request.headers.get("host") != origin.netloc:
        raise AuthError(403, "host_invalid")
    if request.method != "GET" and request.headers.get("origin") != auth.policy.origin:
        raise AuthError(403, "origin_invalid")
    return auth


Auth = Annotated[AuthService, Depends(service)]

SSO_FAILURES = {
    # public status: (private structured log outcome, user-facing message key)
    "sso_access_missing": ("sso_application_access_missing", "access_missing"),
    "sso_application_access_missing": (
        "sso_application_access_missing",
        "access_missing",
    ),
    "sso_business_role_missing": ("sso_business_role_missing", "role_incompatible"),
    "sso_cancelled": ("sso_cancelled", "cancelled"),
    "sso_denied": ("sso_identity_denied", "identity_unverified"),
    "sso_email_conflict": ("sso_email_conflict", "email_conflict"),
    "sso_identity_invalid": ("sso_identity_invalid", "identity_unverified"),
    "sso_issuer_invalid": ("sso_issuer_invalid", "identity_unverified"),
    "sso_multiple_business_roles": (
        "sso_multiple_business_roles",
        "role_incompatible",
    ),
    "sso_partner_role_forbidden": (
        "sso_partner_role_forbidden",
        "role_incompatible",
    ),
    "sso_provider_rejected": ("sso_provider_rejected", "provider_rejected"),
    "sso_request_expired": ("sso_flow_expired", "request_expired"),
    "sso_request_invalid": ("sso_request_invalid", "request_expired"),
    "sso_flow_missing": ("sso_flow_missing", "request_expired"),
    "sso_state_mismatch": ("sso_state_mismatch", "request_expired"),
    "sso_session_invalid": ("sso_session_invalid", "request_expired"),
    "sso_session_not_anonymous": ("sso_session_not_anonymous", "request_expired"),
    "sso_role_claims_invalid": ("sso_role_claims_invalid", "identity_unverified"),
    "sso_role_unsupported": ("sso_role_unsupported", "role_incompatible"),
    "sso_roles_invalid": ("sso_roles_invalid", "identity_unverified"),
    "sso_roles_missing": ("sso_roles_missing", "identity_unverified"),
    "sso_subject_missing": ("sso_subject_missing", "identity_unverified"),
    "sso_account_inactive": ("sso_account_inactive", "account_inactive"),
    "sso_account_auth_type_mismatch": (
        "sso_account_auth_type_mismatch",
        "account_login_method_mismatch",
    ),
    "sso_unavailable": ("sso_provider_failure", "provider_failure"),
    "eligibility_unverified": (
        "sso_application_unavailable",
        "application_unavailable",
    ),
    "session_expired": ("sso_session_invalid", "request_expired"),
    "sso_invalid": ("sso_request_invalid", "request_expired"),
}


def record_sso_failure(auth: AuthService, code: str, stage: str) -> str:
    outcome, reason = SSO_FAILURES.get(
        code, ("sso_application_unavailable", "application_unavailable")
    )
    if outcome == "sso_provider_failure":
        outcome = f"sso_{stage}_provider_failure"
    auth.security_log.emit(
        "authentication_failure", "anonymous", outcome, request_id.get()
    )
    return reason


def standard_auth(auth: Auth) -> AuthService:
    if not auth.policy.standard_login_enabled:
        raise AuthError(403, "authentication_method_disabled")
    return auth


StandardAuth = Annotated[AuthService, Depends(standard_auth)]


@router.post("/keycloak/start")
def start_keycloak(body: Input, request: Request, auth: Auth) -> dict[str, str]:
    try:
        if auth.sso is None:
            raise AuthError(503, "sso_unavailable")
        return {"authorization_url": auth.sso.start(*evidence(request, auth))}
    except AuthError as exc:
        if exc.code in SSO_FAILURES:
            record_sso_failure(auth, exc.code, "start")
        raise


@router.get("/keycloak/callback", response_model=None)
def keycloak_callback(request: Request, auth: Auth) -> RedirectResponse:
    try:
        if auth.sso is None:
            raise AuthError(503, "sso_unavailable")
        params = request.query_params
        if any(len(params.getlist(k)) > 1 for k in ("code", "state", "error")):
            raise AuthError(400, "sso_request_invalid")
        code, state, error = (params.get(k, "") for k in ("code", "state", "error"))
        if len(code) > 4096 or len(state) > 128 or len(error) > 128:
            raise AuthError(400, "sso_request_invalid")
        cookie = auth.sso.callback(evidence(request, auth)[0], state, code, error)
    except AuthError as exc:
        reason = record_sso_failure(auth, exc.code, "callback")
        reference = request_id.get()
        location = f"/login?sso={reason}"
        if reference:
            location += f"&sso_ref={reference}"
        response = RedirectResponse(location, status_code=303)
        # A consumed flow revokes its anonymous context. Keep a valid session
        # intact when an old callback is replayed in an already signed-in browser.
        try:
            with Session(auth.engine) as db:
                auth.context(db, evidence(request, auth)[0])
        except AuthError as expired:
            if expired.code == "session_expired":
                response.delete_cookie(
                    auth.policy.cookie_name,
                    httponly=True,
                    secure=auth.policy.secure,
                    samesite="lax",
                    path="/",
                )
        return response
    response = RedirectResponse("/", status_code=303)
    set_cookie(response, auth, cookie)
    return response


def evidence(request: Request, auth: AuthService) -> tuple[str | None, str | None]:
    return request.cookies.get(auth.policy.cookie_name), request.headers.get(
        "x-csrf-token"
    )


def set_cookie(response: Response, auth: AuthService, secret: str | None) -> None:
    if secret:
        response.set_cookie(
            auth.policy.cookie_name,
            secret,
            httponly=True,
            secure=auth.policy.secure,
            samesite="lax",
            path="/",
        )


@router.get("/session", response_model=Anonymous | Pending | Verified)
def session(request: Request, response: Response, auth: Auth) -> dict[str, object]:
    result, secret = auth.session(evidence(request, auth)[0])
    set_cookie(response, auth, secret)
    return result


@router.post("/invitations/inspect", response_model=Invited)
def inspect(
    body: InvitationInput, request: Request, auth: StandardAuth
) -> dict[str, str]:
    with Session(auth.engine) as db, db.begin():
        auth.guard(db, *evidence(request, auth))
    return {"email": auth.invitation(body.selector, body.verifier)}


@router.post("/invitations/accept", response_model=PasswordSet)
def accept(body: Acceptance, request: Request, auth: StandardAuth) -> dict[str, str]:
    with Session(auth.engine) as db, db.begin():
        auth.guard(db, *evidence(request, auth))
    auth.invitation(body.selector, body.verifier, body.password, body.confirmation)
    return {"state": "password_set"}


@router.post(
    "/password-reset/requests", status_code=202, response_model=RecoveryRequested
)
def request_password_reset(
    body: RecoveryRequest,
    request: Request,
    background: BackgroundTasks,
    auth: StandardAuth,
) -> dict[str, str]:
    with Session(auth.engine) as db, db.begin():
        auth.guard(db, *evidence(request, auth))
    normalized, allowed = auth.recovery_request_allowed(
        body.email,
        client_address(request, auth.policy.fixture, auth.policy.trusted_proxy_address),
        endpoint_allowed=not getattr(request.state, "endpoint_limited", False),
    )
    if allowed:
        background.add_task(
            auth.request_recovery, normalized, request_id.get() or "unavailable"
        )
    return {"state": "request_received"}


@router.post("/password-reset/inspect", response_model=Invited)
def inspect_password_reset(
    body: RecoveryProof, request: Request, auth: StandardAuth
) -> dict[str, str]:
    with Session(auth.engine) as db, db.begin():
        auth.guard(db, *evidence(request, auth))
    return {"email": auth.recovery(body.selector, body.verifier)}


@router.post("/password-reset/complete", response_model=PasswordReset)
def complete_password_reset(
    body: RecoveryCompletion,
    request: Request,
    background: BackgroundTasks,
    auth: StandardAuth,
) -> dict[str, str]:
    with Session(auth.engine) as db, db.begin():
        auth.guard(db, *evidence(request, auth))
    user_id, email = auth.complete_recovery(
        body.selector, body.verifier, body.password, body.confirmation
    )
    background.add_task(auth.notify_recovery, user_id, email)
    return {"state": "password_reset"}


@router.post("/login", status_code=202, response_model=ChallengeSent)
def login(body: Login, request: Request, auth: StandardAuth) -> dict[str, object]:
    return auth.login(
        *evidence(request, auth),
        body.email,
        body.password,
        client_address(request, auth.policy.fixture, auth.policy.trusted_proxy_address),
    )


@router.post("/otp/verify", response_model=Verified)
def verify(
    body: Code, request: Request, response: Response, auth: StandardAuth
) -> dict[str, object]:
    result, secret = auth.otp(*evidence(request, auth), body.code)
    set_cookie(response, auth, secret)
    return result


@router.post("/otp/resend", status_code=202, response_model=ChallengeSent)
def resend(body: Input, request: Request, auth: StandardAuth) -> dict[str, object]:
    return auth.otp(*evidence(request, auth))[0]


@router.post("/logout", status_code=204)
def logout(body: Input, request: Request, auth: Auth) -> Response:
    logout_url = auth.logout(*evidence(request, auth))
    response = Response(status_code=204)
    if logout_url:
        response.headers["X-MJL-Logout-URL"] = logout_url
    response.delete_cookie(
        auth.policy.cookie_name,
        httponly=True,
        secure=auth.policy.secure,
        samesite="lax",
        path="/",
    )
    return response
