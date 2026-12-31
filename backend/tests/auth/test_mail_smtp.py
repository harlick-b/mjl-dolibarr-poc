from email import policy as email_policy
from email.parser import BytesParser

import pytest

from app.xlib.mail import MailDeliveryUncertain, RenderedEmail, SMTPMailer


class FakeSMTP:
    instances: list["FakeSMTP"] = []

    def __init__(self, host, port, *, timeout, context=None):
        self.host = host
        self.port = port
        self.timeout = timeout
        self.context = context
        self.logged_in = None
        self.message = None
        self.started_tls = False
        self.__class__.instances.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def starttls(self, *, context):
        self.started_tls = context is not None

    def login(self, username, password):
        self.logged_in = (username, password)

    def send_message(self, message):
        self.message = message


def rendered() -> RenderedEmail:
    return RenderedEmail("Subject", "<p>Hello</p>", "Hello", "Hello")


def test_smtp_starttls_sends_authenticated_multipart_message(monkeypatch):
    FakeSMTP.instances.clear()
    monkeypatch.setattr("app.xlib.mail.smtplib.SMTP", FakeSMTP)
    mailer = SMTPMailer(
        "smtp.example.com",
        587,
        "SIGRE <noreply@example.com>",
        "reply@example.com",
        username="mailer",
        password="secret",
    )

    identifier = mailer.send("user@example.com", "invitation", rendered())

    smtp = FakeSMTP.instances[0]
    assert len(identifier) == 32
    assert smtp.started_tls is True
    assert smtp.logged_in == ("mailer", "secret")
    parsed = BytesParser(policy=email_policy.default).parsebytes(
        smtp.message.as_bytes()
    )
    assert parsed["From"] == "SIGRE <noreply@example.com>"
    assert parsed["To"] == "user@example.com"
    assert parsed["Reply-To"] == "reply@example.com"
    assert parsed.get_body(preferencelist=("plain",)).get_content() == "Hello\n"


def test_smtp_provider_failure_is_uncertain(monkeypatch):
    class FailingSMTP(FakeSMTP):
        def send_message(self, message):
            raise OSError("connection lost")

    monkeypatch.setattr("app.xlib.mail.smtplib.SMTP", FailingSMTP)
    mailer = SMTPMailer("smtp.example.com", 587, "noreply@example.com", None)

    with pytest.raises(MailDeliveryUncertain):
        mailer.send("user@example.test", "otp", rendered())


@pytest.mark.parametrize(
    "kwargs",
    [
        {"host": "", "port": 587},
        {"host": "smtp.example.com", "port": 0},
        {"host": "smtp.example.com", "port": 587, "security": "plain"},
        {
            "host": "smtp.example.com",
            "port": 587,
            "username": "mailer",
        },
    ],
)
def test_smtp_configuration_is_validated(kwargs):
    values = {
        "host": "smtp.example.com",
        "port": 587,
        "sender": "noreply@example.test",
        "reply_to": None,
    }
    values.update(kwargs)
    with pytest.raises(ValueError):
        SMTPMailer(**values)
