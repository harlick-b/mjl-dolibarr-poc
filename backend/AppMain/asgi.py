import asyncio
import logging
import os
from collections.abc import AsyncIterator, Mapping, Sequence
from contextlib import asynccontextmanager
from pathlib import Path
from typing import cast
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.auth.client_address import client_address
from app.auth.models import Context
from app.auth.policy import Policy, load_policy
from app.controllers.authentication import AuthError, AuthService, digest, request_id
from app.core.branding import APP_NAME
from app.core.database import make_engine
from app.core.frontend import FrontendFiles
from app.core.health import router
from app.core.security_headers import security_headers
from app.core.vm_settings import ObjectStorageSettings, VMSettings
from app.planning.finance.attachment_storage import (
    MinioRequestAttachmentStore,
    PostgresRequestAttachmentStore,
)
from app.planning.operations.document_storage import (
    DocumentStorageError,
    MinioActivityDocumentStore,
    MinioObjectStore,
    MinioPartnerLogoStore,
    PostgresActivityDocumentStore,
    PostgresPartnerLogoStore,
)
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
    "/api/v1/audit-groups",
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

        auth = getattr(request.app.state, "auth", None)
        if (
            sensitive
            and auth
            and auth.sso
            and request.url.path != "/api/v1/auth/logout"
        ):
            try:
                await asyncio.to_thread(
                    auth.sso.renew, request.cookies.get(auth.policy.cookie_name)
                )
            except AuthError as error:
                await self.error(
                    scope,
                    receive,
                    send,
                    error.status,
                    error.code,
                    retry_after=error.retry_after,
                )
                request_id.reset(token)
                return
            except SQLAlchemyError:
                await self.error(scope, receive, send, 503, "service_unavailable")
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
        if request_id.get():
            response.headers["X-Request-ID"] = request_id.get()
        if str(scope.get("path", "")).startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        if retry_after is not None:
            response.headers["Retry-After"] = str(retry_after)
        auth = getattr(scope["app"].state, "auth", None)
        if code == "session_expired" and auth:
            response.delete_cookie(
                auth.policy.cookie_name,
                httponly=True,
                secure=auth.policy.secure,
                samesite="lax",
                path="/",
            )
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


def validation_fields(
    errors: Sequence[Mapping[str, object]],
) -> list[dict[str, object]] | None:
    fields: list[dict[str, object]] = []
    for issue in errors:
        location = list(cast(Sequence[str | int], issue.get("loc", ())))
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
            limit = cast(dict[str, object], issue.get("ctx") or {}).get(key)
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
    database_url: str | None = None,
    frontend_directory: Path | None = None,
    storage_settings: ObjectStorageSettings | None = None,
    *,
    vm_settings: VMSettings | None = None,
) -> FastAPI:
    if vm_settings is not None:
        if any(value is not None for value in (database_url, storage_settings)):
            raise ValueError("VM settings cannot be combined with legacy settings")
        if vm_settings.storage.backend != "minio":
            raise ValueError("VM settings require MinIO storage")
        url = read_database_url(vm_settings.database_url.get_secret_value())
        policy: Policy | None = vm_settings.auth_policy()
        storage_settings = vm_settings.storage
    else:
        url = read_database_url(database_url)
        policy = load_policy(url)
        configured_frontend = os.environ.get("MJL_FRONTEND_DIRECTORY")
        frontend_directory = frontend_directory or (
            Path(configured_frontend) if configured_frontend else None
        )

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.engine = make_engine(url)
        app.state.keycloak = vm_settings.keycloak if vm_settings is not None else None
        storage_overrides: list[type[object]] = []
        try:
            if storage_settings and storage_settings.backend == "minio":
                minio_settings = storage_settings.minio_settings()
                assert minio_settings is not None
                objects = MinioObjectStore(minio_settings)
                app.dependency_overrides[PostgresActivityDocumentStore] = lambda: (
                    MinioActivityDocumentStore(objects)
                )
                app.dependency_overrides[PostgresPartnerLogoStore] = lambda: (
                    MinioPartnerLogoStore(objects)
                )
                app.dependency_overrides[PostgresRequestAttachmentStore] = lambda: (
                    MinioRequestAttachmentStore(objects)
                )
                storage_overrides.extend(
                    [
                        PostgresActivityDocumentStore,
                        PostgresPartnerLogoStore,
                        PostgresRequestAttachmentStore,
                    ]
                )
            app.state.auth = AuthService(app.state.engine, policy) if policy else None
            if app.state.auth and vm_settings:
                from functools import partial

                from app.auth.ministry_identity import ministry_identity
                from app.controllers.keycloak_login import KeycloakLogin

                app.state.auth.sso = KeycloakLogin(
                    app.state.auth,
                    vm_settings.keycloak,
                    resolve_identity=partial(
                        ministry_identity, client_id=vm_settings.keycloak.client_id
                    ),
                )
            yield
        finally:
            for dependency in storage_overrides:
                app.dependency_overrides.pop(dependency, None)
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
        *,
        retry_after: int | None = None,
    ) -> JSONResponse:
        payload: dict[str, object] = {
            "code": code,
            "message": message
            or (
                "Service indisponible."
                if status >= 500
                else "Vérification refusée. Vérifiez votre demande et réessayez."
            ),
        }
        if fields:
            payload["fields"] = fields
        response = JSONResponse(
            payload,
            status_code=status,
        )
        if request_id.get():
            response.headers["X-Request-ID"] = request_id.get()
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
            error.message,
            public_form_fields(request, error.fields),
            retry_after=error.retry_after,
        )

    @app.exception_handler(RequestValidationError)
    def invalid_input(request: Request, error: RequestValidationError) -> JSONResponse:
        return failure(
            request,
            422,
            "input_invalid",
            fields=public_form_fields(
                request,
                validation_fields(error.errors()),
            ),
        )

    @app.exception_handler(SQLAlchemyError)
    def database_failure(request: Request, error: SQLAlchemyError) -> JSONResponse:
        log_database_failure(error)
        return failure(request, 503, "service_unavailable")

    @app.exception_handler(DocumentStorageError)
    def document_storage_failure(
        request: Request, error: DocumentStorageError
    ) -> JSONResponse:
        return failure(
            request,
            503,
            "document_storage_unavailable",
            "Le stockage des documents est temporairement indisponible. "
            "Réessayez plus tard.",
        )

    app.add_middleware(SecurityHeadersMiddleware, secure=bool(policy and policy.secure))

    return app
