import json
import os
import smtplib
import ssl
from dataclasses import dataclass
from email.message import EmailMessage
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx
from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape
from pydantic import NameEmail, TypeAdapter

from app.auth.policy import normalize_email
from app.core.branding import APP_NAME

TEMPLATE_DIRECTORY = Path(__file__).resolve().parents[1] / "auth" / "templates"

MAILS = {
    "invitation": ("invitation", "Invitation à activer votre compte"),
    "otp": ("login-code", "Code de vérification"),
    "password_recovery": (
        "password-recovery",
        "Réinitialisation du mot de passe",
    ),
    "password_reset_notice": ("password-change-notice", "Mot de passe modifié"),
    "activity_reminder": ("activity-reminder", "Rappel d’échéance"),
    "activity_assignment": ("activity-assignment", "Nouvelle activité assignée"),
    "activity_review_supervisor": (
        "activity-review-supervisor",
        "Activité à examiner",
    ),
    "activity_review_validator": (
        "activity-review-validator",
        "Activité à approuver",
    ),
    "activity_correction": (
        "activity-correction",
        "Activité retournée pour correction",
    ),
    "financial_review_supervisor": (
        "financial-review-supervisor",
        "Demande à examiner",
    ),
    "financial_review_validator": (
        "financial-review-validator",
        "Demande à approuver",
    ),
    "financial_correction": (
        "financial-correction",
        "Demande retournée pour correction",
    ),
    "reviewer_summary": ("reviewer-summary", "Résumé des demandes à traiter"),
}


@dataclass(frozen=True)
class RenderedEmail:
    subject: str
    html: str | None
    text: str
    legacy_value: str


class MailDeliveryUncertain(OSError):
    """The provider may have accepted the message, so it must not be retried."""


class MailRenderer:
    def __init__(self, directory: Path = TEMPLATE_DIRECTORY) -> None:
        self.environment = Environment(
            loader=FileSystemLoader(directory),
            autoescape=select_autoescape(enabled_extensions=("html",)),
            undefined=StrictUndefined,
            keep_trailing_newline=True,
        )

    def render(self, kind: str, **context: Any) -> RenderedEmail:
        try:
            template, title = MAILS[kind]
        except KeyError:
            raise ValueError("Unknown system email") from None
        values = {
            "app_name": APP_NAME,
            "email_title": title,
            "action_label": {
                "invitation": "Activer mon compte",
                "password_recovery": "Réinitialiser mon mot de passe",
            }.get(kind),
            **context,
        }
        html = self.environment.get_template(f"{template}.html").render(values)
        text = self.environment.get_template(f"{template}.txt").render(values)
        legacy_value = str(
            values.get("action_url")
            or values.get("otp_code")
            or values.get("activity_reference")
            or text
        )
        return RenderedEmail(f"{APP_NAME} - {title}", html, text, legacy_value)


class TestMailbox:
    """Private synthetic capture with the same interface as the real transport."""

    def __init__(self, directory: Path):
        self.directory = directory

    def send(self, recipient: str, kind: str, message: RenderedEmail) -> str:
        normalize_email(recipient)
        self.directory.mkdir(mode=0o700, parents=False, exist_ok=True)
        if self.directory.is_symlink() or self.directory.stat().st_mode & 0o077:
            raise OSError("Unsafe test mailbox")
        identifier = str(uuid4())
        path = self.directory / f"{identifier}.json"
        with open(path, "x", opener=lambda p, f: os.open(p, f, 0o600)) as stream:
            json.dump(
                {
                    "recipient": recipient,
                    "kind": kind,
                    "value": message.legacy_value,
                    "subject": message.subject,
                    "html": message.html,
                    "text": message.text,
                    "provider_id": identifier,
                },
                stream,
            )
        return identifier


class ResendMailer:
    def __init__(
        self,
        api_key: str,
        sender: str,
        reply_to: str | None,
        client: httpx.Client | None = None,
    ) -> None:
        if not api_key or not sender:
            raise ValueError("Resend configuration is incomplete")
        self.api_key = api_key
        self.sender = sender
        self.reply_to = reply_to
        self.client = client or httpx.Client(timeout=10.0)

    def send(self, recipient: str, kind: str, message: RenderedEmail) -> str:
        del kind
        normalized = normalize_email(recipient)
        payload: dict[str, Any] = {
            "from": self.sender,
            "to": [normalized],
            "subject": message.subject,
            "text": message.text,
        }
        if message.html is not None:
            payload["html"] = message.html
        if self.reply_to:
            payload["reply_to"] = self.reply_to
        try:
            response = self.client.post(
                "https://api.resend.com/emails",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )
            response.raise_for_status()
            body = response.json()
            if not isinstance(body, dict):
                raise ValueError
            identifier = body.get("id")
            if (
                not isinstance(identifier, str)
                or not identifier
                or len(identifier) > 64
            ):
                raise ValueError
            return identifier
        except httpx.HTTPStatusError:
            raise OSError("Email provider rejected the message") from None
        except (httpx.RequestError, ValueError, TypeError):
            raise MailDeliveryUncertain("Email delivery outcome is uncertain") from None


class SMTPMailer:
    """SMTP transport with the same delivery semantics as the other mailers."""

    def __init__(
        self,
        host: str,
        port: int,
        sender: str,
        reply_to: str | None,
        *,
        security: str = "starttls",
        username: str | None = None,
        password: str | None = None,
        timeout: float = 10.0,
    ) -> None:
        if not host or not 1 <= port <= 65535 or not sender:
            raise ValueError("SMTP configuration is incomplete")
        if security not in {"starttls", "ssl"}:
            raise ValueError("SMTP security must be starttls or ssl")
        if bool(username) != bool(password):
            raise ValueError("SMTP username and password must be provided together")
        self.host = host
        self.port = port
        self.sender = str(TypeAdapter(NameEmail).validate_python(sender))
        self.reply_to = normalize_email(reply_to) if reply_to else None
        self.security = security
        self.username = username
        self.password = password
        self.timeout = timeout

    def send(self, recipient: str, kind: str, message: RenderedEmail) -> str:
        del kind
        normalized = normalize_email(recipient)
        email = EmailMessage()
        email["From"] = self.sender
        email["To"] = normalized
        email["Subject"] = message.subject
        if self.reply_to:
            email["Reply-To"] = self.reply_to
        email.set_content(message.text)
        if message.html is not None:
            email.add_alternative(message.html, subtype="html")

        smtp: smtplib.SMTP | smtplib.SMTP_SSL
        try:
            if self.security == "ssl":
                smtp = smtplib.SMTP_SSL(
                    self.host,
                    self.port,
                    timeout=self.timeout,
                    context=ssl.create_default_context(),
                )
            else:
                smtp = smtplib.SMTP(self.host, self.port, timeout=self.timeout)
                smtp.starttls(context=ssl.create_default_context())
            with smtp:
                if self.username and self.password:
                    smtp.login(self.username, self.password)
                smtp.send_message(email)
        except smtplib.SMTPRecipientsRefused:
            raise OSError("Email provider rejected the recipient") from None
        except (OSError, smtplib.SMTPException):
            raise MailDeliveryUncertain("Email delivery outcome is uncertain") from None
        return uuid4().hex
