import asyncio
import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.auth.access import router as access_router
from app.auth.client_address import client_address
from app.auth.models import Context
from app.auth.policy import load_policy
from app.auth.routes import router as auth_router
from app.auth.service import AuthError, AuthService, digest, request_id
from app.core.database import make_engine
from app.core.frontend import FrontendFiles
from app.core.health import router
from app.core.security_headers import security_headers
from app.planning.finance.zero_spending import router as zero_spending_router
from app.planning.operations.documents import router as documents_router
from app.planning.operations.fiche import router as fiche_router
from app.planning.reports.annual_export import router as annual_export_router
from app.webapi import router as webapi_router
from AppMain.settings import database_url as read_database_url

SENSITIVE_PREFIXES = (
    "/api/v1/auth",
    "/api/v1/access",
    "/api/v1/partners",
    "/api/v1/task-categories",
    "/api/v1/projects",
    "/api/v1/ptas",
    "/api/v1/activities",
    "/api/v1/assignment-agents",
    "/api/v1/notifications",
    "/api/v1/audit-events",
    "/api/v1/reports",
    "/api/v1/partner-portal",
)


class SecurityHeadersMiddleware:
    """Apply request limits and security headers without buffering responses."""

    def __init__(self, app: ASGIApp, *, secure: bool) -> None:
        self.app = app
        self.secure = secure

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        token = request_id.set(str(uuid4()))
        request = Request(scope, receive=receive)
        sensitive = request.url.path.startswith(SENSITIVE_PREFIXES)
        recovery_request = (
            request.url.path == "/api/v1/auth/password-reset/requests"
            and request.method == "POST"
        )
        if sensitive:
            try:
                allowed, retry_after = await asyncio.to_thread(endpoint_limit, request)
            except SQLAlchemyError as error:
                logging.getLogger(__name__).warning(
                    "Database request failed: type=%s sqlstate=%s request_id=%s",
                    type(error).__name__,
                    getattr(getattr(error, "orig", None), "sqlstate", None),
                    request_id.get(),
                )
                await self.error(scope, receive, send, 503, "service_unavailable")
                request_id.reset(token)
                return
            if recovery_request and not allowed:
                request.state.endpoint_limited = True
            elif not allowed:
                await self.error(
                    scope,
                    receive,
                    send,
                    429,
                    "endpoint_limited",
                    retry_after=retry_after,
                )
                request_id.reset(token)
                return

        started = False

        async def tracked_send(message: Message) -> None:
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
                headers = MutableHeaders(scope=message)
                if sensitive:
                    headers["Cache-Control"] = "no-store"
                for name, value in security_headers(secure=self.secure).items():
                    headers[name] = value
            await send(message)

        try:
            await self.app(scope, receive, tracked_send)
        except Exception as error:
            if started:
                raise
            logging.getLogger(__name__).error(
                "Unhandled request failure: type=%s request_id=%s",
                type(error).__name__,
                request_id.get(),
            )
            await self.error(scope, receive, send, 500, "service_unavailable")
        finally:
            request_id.reset(token)

    async def error(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
        status: int,
        code: str,
        *,
        retry_after: int | None = None,
    ) -> None:
        response = JSONResponse(
            {
                "code": code,
                "message": "Service indisponible."
                if status >= 500
                else "Vérification refusée. Vérifiez votre demande et réessayez.",
            },
            status_code=status,
            headers=security_headers(secure=self.secure),
        )
        if str(scope.get("path", "")).startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        if retry_after is not None:
            response.headers["Retry-After"] = str(retry_after)
        await response(scope, receive, send)


def endpoint_limit(request: Request) -> tuple[bool, int | None]:
    auth: AuthService | None = request.app.state.auth
    if not auth:
        return True, None
    address = client_address(
        request, auth.policy.fixture, auth.policy.vm_gateway_address
    )
    with Session(auth.engine) as db, db.begin():
        key = "endpoint:" + address
        allowed = auth.limit(
            db,
            key,
            auth.policy.ip_window_seconds,
            auth.policy.ip_limit,
        )
        return (
            allowed,
            None
            if allowed
            else auth.limit_retry_after(db, key, auth.policy.ip_window_seconds),
        )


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
        title="MJL Foundation",
        version="0.1.0",
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
    )
    app.include_router(router)
    app.include_router(auth_router)
    app.include_router(access_router)
    app.include_router(webapi_router)
    app.include_router(fiche_router)
    app.include_router(documents_router)
    app.include_router(zero_spending_router)
    app.include_router(annual_export_router)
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
        *,
        retry_after: int | None = None,
    ) -> JSONResponse:
        response = JSONResponse(
            {
                "code": code,
                "message": "Service indisponible."
                if status >= 500
                else "Vérification refusée. Vérifiez votre demande et réessayez.",
            },
            status_code=status,
        )
        if retry_after is not None:
            response.headers["Retry-After"] = str(retry_after)
        if code == "session_expired" and policy:
            response.delete_cookie(
                policy.cookie_name,
                httponly=True,
                secure=policy.secure,
                samesite="lax",
                path="/",
            )
        return response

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
            retry_after=error.retry_after,
        )

    @app.exception_handler(RequestValidationError)
    def invalid_input(request: Request, error: RequestValidationError) -> JSONResponse:
        return failure(request, 422, "input_invalid")

    @app.exception_handler(SQLAlchemyError)
    def database_failure(request: Request, error: SQLAlchemyError) -> JSONResponse:
        log_database_failure(error)
        return failure(request, 503, "service_unavailable")

    app.add_middleware(SecurityHeadersMiddleware, secure=bool(policy and policy.secure))

    return app
