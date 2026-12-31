"""SSO transactions; the verified ministry claim adapter remains an explicit input."""

import hashlib
import json
import secrets
from base64 import urlsafe_b64encode
from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import delete, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.keycloak_contract import APP_ROLES, KeycloakContractError
from app.auth.keycloak_oidc import KeycloakOIDC, KeycloakProtocolError, TokenResult
from app.auth.keycloak_settings import KeycloakSettings
from app.auth.models import Context, PermissionException, User
from app.auth.policy import normalize_email, normalize_full_name
from app.auth.sso_models import SSOIdentityBinding, SSORequest, SSOSession
from app.controllers.authentication import AuthError, AuthService, digest


@dataclass(frozen=True)
class SSOIdentity:
    issuer: str
    subject: str
    email: str
    role: str | None
    full_name: str | None


class KeycloakLogin:
    def __init__(
        self,
        auth: AuthService,
        settings: KeycloakSettings,
        *,
        resolve_identity: Callable[[TokenResult], SSOIdentity] | None = None,
        client_factory: Callable[[], AbstractContextManager[KeycloakOIDC]]
        | None = None,
    ) -> None:
        self.auth = auth
        self.settings = settings
        # The composition root supplies the ministry claim adapter explicitly.
        self.resolve_identity = resolve_identity
        self.client_factory = client_factory or (lambda: KeycloakOIDC(settings))
        key = hashlib.sha256(
            b"SIGRE SSO credentials v1\0" + auth.policy.key.encode()
        ).digest()
        self.cipher = Fernet(urlsafe_b64encode(key))

    @property
    def available(self) -> bool:
        return self.resolve_identity is not None and self.settings.redirect_uri in {
            self.auth.policy.origin + "/auth/callback",
            self.auth.policy.origin + "/api/v1/auth/keycloak/callback",
        }

    def seal(self, values: dict[str, str]) -> str:
        return self.cipher.encrypt(json.dumps(values).encode()).decode()

    def open(self, value: str) -> dict[str, str]:
        try:
            data = json.loads(self.cipher.decrypt(value.encode()))
            if not isinstance(data, dict) or not all(
                isinstance(k, str) and isinstance(v, str) for k, v in data.items()
            ):
                raise ValueError
            return data
        except (InvalidToken, ValueError, TypeError):
            raise AuthError(401, "session_expired") from None

    def identity(self, token: TokenResult) -> SSOIdentity:
        if self.resolve_identity is None:
            raise AuthError(503, "sso_unavailable")
        try:
            value = self.resolve_identity(token)
            if (
                value.issuer != token.identity["iss"]
                or value.subject != token.identity["sub"]
                or not 0 < len(value.subject) <= 255
                or len(value.issuer) > 512
                or not isinstance(value.email, str)
                or (
                    value.full_name is not None and not isinstance(value.full_name, str)
                )
                or (value.role is not None and value.role not in APP_ROLES)
            ):
                raise ValueError
            return SSOIdentity(
                value.issuer,
                value.subject,
                normalize_email(value.email),
                value.role,
                normalize_full_name(value.full_name)
                if value.full_name is not None
                else None,
            )
        except KeycloakContractError as error:
            safe_reasons = {
                "application_access_missing",
                "business_role_missing",
                "issuer_invalid",
                "multiple_business_roles",
                "partner_role_forbidden",
                "role_claims_invalid",
                "role_unsupported",
                "roles_invalid",
                "roles_missing",
                "subject_missing",
            }
            reason = (
                error.args[0]
                if error.args and error.args[0] in safe_reasons
                else "identity_invalid"
            )
            raise AuthError(403, f"sso_{reason}") from None
        except (ValueError, KeyError, TypeError):
            raise AuthError(403, "sso_identity_invalid") from None

    def start(self, secret: str | None, csrf: str | None) -> str:
        if not self.available:
            raise AuthError(503, "sso_unavailable")
        with Session(self.auth.engine) as db, db.begin():
            context = self.auth.guard(db, secret, csrf)
            if context.state != "anonymous":
                raise AuthError(409, "logout_required")
        state, nonce, verifier = (secrets.token_urlsafe(48) for _ in range(3))
        try:
            with self.client_factory() as client:
                url = client.authorization_url(
                    client.discover(), state=state, nonce=nonce, code_verifier=verifier
                )
        except KeycloakProtocolError:
            raise AuthError(503, "sso_unavailable") from None
        with Session(self.auth.engine) as db, db.begin():
            context = self.auth.guard(db, secret, csrf)
            if context.state != "anonymous":
                raise AuthError(409, "logout_required")
            db.execute(delete(SSORequest).where(SSORequest.context_id == context.id))
            db.add(
                SSORequest(
                    context_id=context.id,
                    state_hash=digest(state),
                    credentials=self.seal({"nonce": nonce, "verifier": verifier}),
                    expires_at=self.auth.now(db) + timedelta(minutes=5),
                )
            )
            self.auth.audit(db, "sso_start", "anonymous", context.id)
        return url

    def callback(self, secret: str | None, state: str, code: str, error: str) -> str:
        if not self.available:
            raise AuthError(503, "sso_unavailable")
        with Session(self.auth.engine) as db, db.begin():
            try:
                context = self.auth.context(db, secret)
            except AuthError as context_error:
                if context_error.code == "session_expired":
                    raise AuthError(400, "sso_session_invalid") from None
                raise
            flow = db.get(SSORequest, context.id, with_for_update=True)
            if context.state != "anonymous":
                raise AuthError(400, "sso_session_not_anonymous")
            if not flow:
                raise AuthError(400, "sso_flow_missing")
            if not secrets.compare_digest(flow.state_hash, digest(state)):
                raise AuthError(400, "sso_state_mismatch")
            if flow.expires_at <= self.auth.now(db):
                raise AuthError(400, "sso_request_expired")
            credentials = self.open(flow.credentials)
            db.delete(flow)
            context.state = "revoked"
            self.auth.audit(db, "sso_callback", "anonymous", context.id)
        if error or not code:
            raise AuthError(
                400,
                "sso_cancelled"
                if error == "access_denied"
                else "sso_provider_rejected"
                if error
                else "sso_request_invalid",
            )
        try:
            with self.client_factory() as client:
                discovery = client.discover()
                token = client.exchange(
                    discovery,
                    code=code,
                    code_verifier=credentials["verifier"],
                    nonce=credentials["nonce"],
                )
                logout_url = client.logout_url(discovery)
            identity = self.identity(token)
            with Session(self.auth.engine) as db, db.begin():
                # Same ordering as local invitations: serialize shared-email enrollment.
                db.execute(text("SELECT pg_advisory_xact_lock(1843201)"))
                self.auth.environment_verified(db)
                binding = db.scalar(
                    select(SSOIdentityBinding).where(
                        SSOIdentityBinding.issuer == identity.issuer,
                        SSOIdentityBinding.subject == identity.subject,
                    )
                )
                user = (
                    db.get(User, binding.user_id, with_for_update=True)
                    if binding
                    else None
                )
                if user is None:
                    user = User(
                        email=identity.email,
                        full_name=identity.full_name,
                        role=identity.role,
                        state="active",
                        identity_source="keycloak",
                    )
                    db.add(user)
                    db.flush()
                    db.add(
                        SSOIdentityBinding(
                            user_id=user.id,
                            issuer=identity.issuer,
                            subject=identity.subject,
                        )
                    )
                    self.auth.audit(db, "sso_enroll", user.id, user.id)
                else:
                    self.update_identity(db, user, identity)
                context, cookie = self.auth.new_context(db, user)
                db.flush()
                db.add(
                    SSOSession(
                        context_id=context.id,
                        credentials=self.seal(
                            {
                                "refresh": token.refresh_token,
                                "nonce": credentials["nonce"],
                                "logout_url": logout_url,
                            }
                        ),
                        valid_until=datetime.fromtimestamp(token.expires_at, UTC),
                    )
                )
                self.auth.audit(db, "sso_login", user.id, context.id)
            return cookie
        except IntegrityError:
            raise AuthError(409, "sso_email_conflict") from None
        except KeycloakProtocolError:
            raise AuthError(503, "sso_unavailable") from None

    def update_identity(self, db: Session, user: User, identity: SSOIdentity) -> None:
        if user.identity_source != "keycloak":
            raise AuthError(403, "sso_account_auth_type_mismatch")
        if user.state != "active":
            raise AuthError(403, "sso_account_inactive")
        if (user.email, user.role, user.full_name) != (
            identity.email,
            identity.role,
            identity.full_name,
        ):
            before = user.role
            if before != identity.role:
                from app.controllers.roles import record_role_audit

                cleared = dict(
                    db.execute(
                        select(
                            PermissionException.permission, PermissionException.effect
                        ).where(PermissionException.user_id == user.id)
                    ).all()
                )
                db.execute(
                    delete(PermissionException).where(
                        PermissionException.user_id == user.id
                    )
                )
                user.permissions_version += 1
                record_role_audit(
                    db,
                    "account_role_change",
                    user.id,
                    user.id,
                    details={
                        "before_role_id": before,
                        "role_id": identity.role,
                        "identity_source": "keycloak",
                        "cleared_exceptions": cleared,
                    },
                )
            user.email, user.role = identity.email, identity.role
            user.full_name = identity.full_name
            user.first_name = user.last_name = None
            user.version += 1
            self.auth.audit(
                db,
                "sso_identity_change",
                user.id,
                user.id,
                details={
                    "before_role": before or "",
                    "role": user.role or "",
                    "user_version": user.version,
                },
            )
        # Ministry identity fields are provider-owned; binding remains issuer/subject.

    def renew(self, secret: str | None) -> None:
        if not secret:
            return
        identifier = digest(secret)
        with Session(self.auth.engine) as db, db.begin():
            context = db.get(Context, identifier, with_for_update=True)
            session = db.get(SSOSession, identifier, with_for_update=True)
            if not session or not context or context.state != "verified":
                return
            now = self.auth.now(db)
            user = db.get(User, context.user_id, with_for_update=True)
            if (
                not user
                or user.state != "active"
                or context.expires_at <= now
                or context.last_activity + timedelta(days=1) <= now
                or context.proof != self.auth.user_proof(user)
                or not self.available
            ):
                raise AuthError(401, "session_expired")
            if session.valid_until > now:
                return
            if session.renewal_until and session.renewal_until > now:
                raise AuthError(503, "sso_renewing", retry_after=1)
            # A crashed/uncertain refresh may have rotated the token; do not retry it.
            if session.renewal_id:
                raise AuthError(401, "session_expired")
            binding = db.get(SSOIdentityBinding, user.id)
            if not binding:
                raise AuthError(401, "session_expired")
            subject, proof = binding.subject, context.proof
            credentials = self.open(session.credentials)
            renewal_id = str(uuid4())
            session.renewal_id = renewal_id
            session.renewal_until = now + timedelta(seconds=45)
        try:
            with self.client_factory() as client:
                token = client.refresh(
                    client.discover(),
                    refresh_token=credentials["refresh"],
                    nonce=credentials["nonce"],
                    subject=subject,
                )
            identity = self.identity(token)
            with Session(self.auth.engine) as db, db.begin():
                context = db.get(Context, identifier, with_for_update=True)
                session = db.get(SSOSession, identifier, with_for_update=True)
                user = (
                    db.get(User, context.user_id, with_for_update=True)
                    if context
                    else None
                )
                if (
                    not context
                    or not session
                    or not user
                    or context.state != "verified"
                    or session.renewal_id != renewal_id
                    or context.proof != proof
                    or self.auth.user_proof(user) != proof
                    or context.expires_at <= self.auth.now(db)
                ):
                    raise AuthError(401, "session_expired")
                self.update_identity(db, user, identity)
                # Commit the new identity, but keep every old session invalid.
                # A 401 makes the browser discard its old role and protected cache.
                identity_changed = context.proof != self.auth.user_proof(user)
                session.credentials = self.seal(
                    {
                        "refresh": token.refresh_token,
                        "nonce": credentials["nonce"],
                        "logout_url": credentials.get("logout_url", ""),
                    }
                )
                session.valid_until = datetime.fromtimestamp(token.expires_at, UTC)
                session.renewal_id = session.renewal_until = None
                self.auth.audit(db, "sso_renew", user.id, context.id)
            if identity_changed:
                raise AuthError(401, "session_expired")
        except (AuthError, KeycloakProtocolError, IntegrityError):
            with Session(self.auth.engine) as db, db.begin():
                context = db.get(Context, identifier, with_for_update=True)
                if context:
                    context.state = "revoked"
                db.execute(
                    delete(SSOSession).where(SSOSession.context_id == identifier)
                )
                self.auth.audit(
                    db,
                    "sso_renew",
                    (context.user_id or "anonymous") if context else "anonymous",
                    identifier,
                    outcome="session_expired",
                )
            raise AuthError(401, "session_expired") from None
