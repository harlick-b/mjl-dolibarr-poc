import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool
from starlette.middleware.base import RequestResponseEndpoint

from app.auth.client_address import client_address
from app.auth.models import Context
from app.auth.policy import load_policy
from app.controllers.authentication import AuthError, AuthService, digest, request_id
from app.core.branding import APP_NAME
from app.core.database import make_engine
from app.core.frontend import FrontendFiles
from app.core.health import router
from app.core.security_headers import security_headers
from app.webapi import router as webapi_router
from AppMain.settings import database_url as read_database_url


def validation_fields(
    errors: list[dict[str, object]],
) -> list[dict[str, object]] | None:
    fields: list[dict[str, object]] = []
    for issue in errors:
        location = list(issue.get("loc", ()))
        if location and location[0] == "body":
            location = location[1:]
        if not location:
            continue
        issue_type = str(issue.get("type", ""))
        message = {
            "missing": "Ce champ est obligatoire.",
            "string_too_long": "La valeur est trop longue.",
            "string_too_short": "La valeur est trop courte.",
            "greater_than_equal": "La valeur est trop petite.",
            "less_than_equal": "La valeur est trop grande.",
            "date_from_datetime_parsing": "Saisissez une date valide.",
            "date_parsing": "Saisissez une date valide.",
        }.get(issue_type, "Vérifiez cette valeur.")
        constraints = {
            "string_too_long": ("max_length", "Saisissez au maximum {} caractères."),
            "string_too_short": ("min_length", "Saisissez au moins {} caractères."),
            "greater_than_equal": ("ge", "Saisissez un nombre supérieur ou égal à {}."),
            "less_than_equal": ("le", "Saisissez un nombre inférieur ou égal à {}."),
            "greater_than": ("gt", "Saisissez un nombre supérieur à {}."),
            "less_than": ("lt", "Saisissez un nombre inférieur à {}."),
        }
        if issue_type in constraints:
            key, template = constraints[issue_type]
            limit = (issue.get("ctx") or {}).get(key)
            if isinstance(limit, (int, float)) and not isinstance(limit, bool):
                message = template.format(limit)
        fields.append(
            {
                "path": location,
                "code": issue_type or "input_invalid",
                "message": message,
            }
        )
    return fields or None


def public_form_fields(
    request: Request, fields: list[dict[str, object]] | None
) -> list[dict[str, object]] | None:
    if request.url.path.startswith("/api/v1/auth/") and not request.url.path.startswith(
        "/api/v1/auth/profile/"
    ):
        return None
    return fields


def create_app(
    database_url: str | None = None, frontend_directory: Path | None = None
) -> FastAPI:
    url = read_database_url(database_url)
    policy = load_policy(url)
    configured_frontend = os.environ.get("MJL_FRONTEND_DIRECTORY")
    frontend_directory = frontend_directory or (
        Path(configured_frontend) if configured_frontend else None
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.engine = make_engine(url)
        try:
            app.state.auth = AuthService(app.state.engine, policy) if policy else None
            yield
        finally:
            app.state.engine.dispose()

    app = FastAPI(
        title=APP_NAME,
        version="0.1.0",
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
    )
    app.include_router(router)
    app.include_router(webapi_router)
    if frontend_directory is not None:
        app.mount(
            "/",
            FrontendFiles(frontend_directory, secure=bool(policy and policy.secure)),
            name="frontend",
        )

    def log_database_failure(error: SQLAlchemyError) -> None:
        # Do not log exception text, SQL, parameters, cookies or connection URLs.
        logging.getLogger(__name__).warning(
            "Database request failed: type=%s sqlstate=%s relation=%s request_id=%s",
            type(error).__name__,
            getattr(getattr(error, "orig", None), "sqlstate", None),
            next(
                (
                    name
                    for name in ("auth_context", "auth_abuse", "auth_user")
                    if name in (getattr(error, "statement", None) or "")
                ),
                "other",
            ),
            request_id.get(),
        )

    def failure(
        request: Request,
        status: int,
        code: str,
        message: str | None = None,
        fields: list[dict[str, object]] | None = None,
    ) -> JSONResponse:
        payload: dict[str, object] = {
            "code": code,
            "message": message
            or (
                "Service indisponible."
                if status == 503
                else "Vérification refusée. Vérifiez votre demande et réessayez."
            ),
        }
        if fields:
            payload["fields"] = fields
        response = JSONResponse(
            payload,
            status_code=status,
        )
        if code == "session_expired" and policy:
            response.delete_cookie(
                policy.cookie_name,
                httponly=True,
                secure=policy.secure,
                samesite="lax",
                path="/",
            )
        return response

    def endpoint_limit(request: Request) -> bool:
        auth: AuthService | None = request.app.state.auth
        if not auth:
            return True
        ip = client_address(request, auth.policy.fixture)
        with Session(auth.engine) as db, db.begin():
            return (
                auth.limit(
                    db, "endpoint:" + ip, policy.ip_window_seconds, policy.ip_limit
                )
                if policy
                else False
            )

    @app.middleware("http")
    async def sensitive_headers(
        request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        token = request_id.set(str(uuid4()))
        try:
            sensitive = request.url.path.startswith(
                (
                    "/api/v1/auth",
                    "/api/v1/access",
                    "/api/v1/partners",
                    "/api/v1/task-categories",
                    "/api/v1/projects",
                    "/api/v1/ptas",
                    "/api/v1/dashboard",
                    "/api/v1/activities",
                    "/api/v1/assignment-agents",
                    "/api/v1/notifications",
                    "/api/v1/audit-events",
                    "/api/v1/reports",
                    "/api/v1/partner-portal",
                )
            )
            if sensitive:
                try:
                    allowed = await run_in_threadpool(endpoint_limit, request)
                    recovery_request = (
                        request.url.path == "/api/v1/auth/password-reset/requests"
                        and request.method == "POST"
                    )
                    if recovery_request and not allowed:
                        request.state.endpoint_limited = True
                    response = (
                        await call_next(request)
                        if allowed or recovery_request
                        else failure(request, 429, "endpoint_limited")
                    )
                except SQLAlchemyError as error:
                    log_database_failure(error)
                    response = failure(request, 503, "service_unavailable")
                response.headers["Cache-Control"] = "no-store"
            else:
                response = await call_next(request)
            response.headers.update(
                security_headers(secure=bool(policy and policy.secure))
            )
            return response
        finally:
            request_id.reset(token)

    @app.exception_handler(AuthError)
    def auth_error(request: Request, error: AuthError) -> JSONResponse:
        auth: AuthService | None = request.app.state.auth
        if auth and error.code in {
            "session_expired",
            "csrf_invalid",
            "origin_invalid",
            "host_invalid",
            "otp_required",
            "admin_required",
            "admin_target_forbidden",
            "account_exists",
            "account_stale",
            "account_ineligible",
            "eligibility_unverified",
            "business_forbidden",
            "invitation_stale",
            "invitation_terminal",
            "delivery_superseded",
        }:
            try:
                with Session(auth.engine) as db, db.begin():
                    context = db.get(
                        Context,
                        digest(request.cookies.get(auth.policy.cookie_name, "")),
                    )
                    auth.audit(
                        db,
                        "access_denied",
                        context.user_id if context and context.user_id else "anonymous",
                        context.id if context else None,
                        error.code,
                    )
            except SQLAlchemyError as database_error:
                log_database_failure(database_error)
                return failure(request, 503, "service_unavailable")
        return failure(
            request,
            error.status,
            error.code,
            error.message,
            public_form_fields(request, error.fields),
        )

    @app.exception_handler(RequestValidationError)
    def invalid_input(request: Request, error: RequestValidationError) -> JSONResponse:
        return failure(
            request,
            422,
            "input_invalid",
            fields=public_form_fields(request, validation_fields(error.errors())),
        )

    @app.exception_handler(SQLAlchemyError)
    def database_failure(request: Request, error: SQLAlchemyError) -> JSONResponse:
        log_database_failure(error)
        return failure(request, 503, "service_unavailable")

    return app
