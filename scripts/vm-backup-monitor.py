#!/usr/bin/python3
"""Report VM PostgreSQL backup health and send bounded SMTP alerts."""

from __future__ import annotations

import argparse
import configparser
import json
import os
import re
import shutil
import smtplib
import ssl
import stat
import subprocess
import sys
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from email.errors import HeaderParseError
from email.headerregistry import Address
from email.message import EmailMessage
from pathlib import Path
from typing import NamedTuple

BACKUP_NAME = re.compile(
    r"^mjl-(vm-(?:rehearsal|preprod|production))-(\d{8}T\d{6}Z)\.dump$"
)


class DiskUsage(NamedTuple):
    total: int
    used: int
    free: int


@dataclass(frozen=True)
class MailConfig:
    host: str
    port: int
    security: str
    username: str | None
    password: str | None
    sender: str
    recipient: str
    ca_file: Path | None


@dataclass(frozen=True)
class MonitorConfig:
    environment: str
    backup_dir: Path
    backup_service: str
    max_age_hours: int
    minimum_free_percent: int
    mail: MailConfig | None


@dataclass(frozen=True)
class HealthIssue:
    code: str
    message: str
    action: str


@dataclass(frozen=True)
class HealthReport:
    environment: str
    issues: tuple[HealthIssue, ...]
    latest_backup_name: str | None
    latest_backup_age_hours: int | None
    free_percent: int
    service_result: str


class InvalidMonitorState(ValueError):
    """The private alert-suppression state cannot be read safely."""


def _private_caller_owned(path: Path, label: str) -> None:
    path_stat = path.stat()
    if path_stat.st_uid != os.geteuid() or stat.S_IMODE(path_stat.st_mode) & 0o077:
        raise ValueError(f"{label} must be owned by the caller and private")


def _caller_owned_not_writable(path: Path, label: str) -> None:
    path_stat = path.stat()
    if path_stat.st_uid != os.geteuid() or stat.S_IMODE(path_stat.st_mode) & 0o022:
        raise ValueError(
            f"{label} must be owned by the caller and not writable by other users"
        )


def _canonical_existing(path: Path, label: str, *, directory: bool) -> Path:
    if not path.is_absolute():
        raise ValueError(f"{label} must be an absolute path")
    try:
        resolved = path.resolve(strict=True)
    except OSError as error:
        raise ValueError(f"{label} must already exist") from error
    if resolved != path or path.is_symlink():
        raise ValueError(f"{label} must be canonical and must not traverse symlinks")
    if directory and not path.is_dir():
        raise ValueError(f"{label} must be a directory")
    if not directory and not path.is_file():
        raise ValueError(f"{label} must be a regular file")
    return resolved


def _mail_config(section: configparser.SectionProxy) -> MailConfig | None:
    values = {
        name: section.get(name, "").strip() for name in ("host", "sender", "recipient")
    }
    if not any(values.values()):
        return None
    if not all(values.values()):
        raise ValueError("Mail host, sender and recipient must all be configured")
    security = section.get("security", "starttls").strip().lower()
    if security not in {"starttls", "tls"}:
        raise ValueError("Mail security must be starttls or tls")
    try:
        port = section.getint("port", fallback=None)
    except (ValueError, configparser.Error) as error:
        raise ValueError("Mail port must be a number from 1 to 65535") from error
    if port is None or not 1 <= port <= 65535:
        raise ValueError("Mail port must be a number from 1 to 65535")
    username = section.get("username", "").strip() or None
    password = section.get("password", "") or None
    if (username is None) != (password is None):
        raise ValueError("Mail username and password must be configured together")
    for label, value in (*values.items(), ("username", username or "")):
        if any(character in value for character in "\r\n\x00"):
            raise ValueError(f"Mail {label} contains a forbidden control character")
    if any(character.isspace() for character in values["host"]):
        raise ValueError("Mail host must not contain whitespace")
    for label in ("sender", "recipient"):
        try:
            Address(addr_spec=values[label])
        except (HeaderParseError, IndexError, TypeError, ValueError) as error:
            raise ValueError(f"Mail {label} must be one valid email address") from error
    ca_value = section.get("ca_file", "").strip()
    ca_file = None
    if ca_value:
        ca_file = _canonical_existing(Path(ca_value), "Mail CA file", directory=False)
        _caller_owned_not_writable(ca_file, "Mail CA file")
    return MailConfig(
        host=values["host"],
        port=port,
        security=security,
        username=username,
        password=password,
        sender=values["sender"],
        recipient=values["recipient"],
        ca_file=ca_file,
    )


def load_config(path: Path) -> MonitorConfig:
    config_path = _canonical_existing(path, "Monitor configuration", directory=False)
    _private_caller_owned(config_path, "Monitor configuration")
    parser = configparser.ConfigParser(interpolation=None)
    try:
        with config_path.open(encoding="utf-8") as config_stream:
            parser.read_file(config_stream)
        backup = parser["backup"]
        mail = parser["mail"]
    except (OSError, KeyError, configparser.Error) as error:
        raise ValueError(
            "Monitor configuration must contain backup and mail sections"
        ) from error

    environment = backup.get("environment", "").strip()
    if re.fullmatch(r"vm-(rehearsal|preprod|production)", environment) is None:
        raise ValueError("Backup environment is invalid")
    backup_dir = _canonical_existing(
        Path(backup.get("directory", "")), "Backup directory", directory=True
    )
    if backup_dir.parent == Path("/"):
        raise ValueError("Backup directory must not be rooted directly under /")
    _private_caller_owned(backup_dir, "Backup directory")
    service = backup.get("service", "").strip()
    if re.fullmatch(r"[A-Za-z0-9_.@-]+\.service", service) is None:
        raise ValueError("Backup service name is invalid")
    try:
        max_age_hours = backup.getint("max_age_hours")
        minimum_free_percent = backup.getint("minimum_free_percent")
    except (ValueError, configparser.Error) as error:
        raise ValueError("Backup thresholds must be whole numbers") from error
    if max_age_hours != 24:
        raise ValueError("Backup max_age_hours must be 24")
    if not 1 <= minimum_free_percent <= 50:
        raise ValueError("minimum_free_percent must be from 1 to 50")
    return MonitorConfig(
        environment=environment,
        backup_dir=backup_dir,
        backup_service=service,
        max_age_hours=max_age_hours,
        minimum_free_percent=minimum_free_percent,
        mail=_mail_config(mail),
    )


def format_status(config: MonitorConfig, report: HealthReport) -> str:
    lines = [
        f"Environment: {report.environment}",
        f"Backup health: {'healthy' if not report.issues else 'attention required'}",
        f"Backup service result: {report.service_result}",
        f"Backup storage free: {report.free_percent}%",
    ]
    if report.latest_backup_age_hours is None:
        lines.append("Latest complete backup: none")
    else:
        lines.append(
            f"Latest complete backup: {report.latest_backup_age_hours} hours old"
        )
    lines.append(
        "Email alerts: configured" if config.mail else "Email alerts: not configured"
    )
    for issue in report.issues:
        lines.append(f"Issue [{issue.code}]: {issue.message}")
    return "\n".join(lines)


def _state_parent(state_file: Path) -> Path:
    if not state_file.is_absolute():
        raise ValueError("Monitor state file must use an absolute path")
    parent = _canonical_existing(
        state_file.parent, "Monitor state directory", directory=True
    )
    if parent.parent == Path("/"):
        raise ValueError("Monitor state directory must not be rooted directly under /")
    _private_caller_owned(parent, "Monitor state directory")
    return parent


def _load_state(state_file: Path) -> tuple[tuple[str, ...], datetime | None]:
    _state_parent(state_file)
    if state_file.is_symlink():
        raise ValueError("Monitor state file must not be a symlink")
    if not state_file.exists():
        return (), None
    state_path = _canonical_existing(state_file, "Monitor state file", directory=False)
    _private_caller_owned(state_path, "Monitor state file")
    try:
        state = json.loads(state_path.read_text(encoding="utf-8"))
        active = tuple(sorted(str(code) for code in state["active_issues"]))
        sent_at = datetime.fromisoformat(state["last_sent_at"])
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
        raise InvalidMonitorState("Monitor state file is invalid") from error
    if sent_at.tzinfo is None:
        raise InvalidMonitorState("Monitor state timestamp must include a timezone")
    return active, sent_at.astimezone(UTC)


def _save_state(
    state_file: Path, active_issues: tuple[str, ...], sent_at: datetime
) -> None:
    parent = _state_parent(state_file)
    file_descriptor, temporary_name = tempfile.mkstemp(
        prefix=".monitor-state.", dir=parent
    )
    temporary_path = Path(temporary_name)
    try:
        os.fchmod(file_descriptor, 0o600)
        with os.fdopen(file_descriptor, "w", encoding="utf-8") as state_stream:
            json.dump(
                {
                    "active_issues": list(active_issues),
                    "last_sent_at": sent_at.astimezone(UTC).isoformat(),
                },
                state_stream,
                sort_keys=True,
            )
            state_stream.write("\n")
            state_stream.flush()
            os.fsync(state_stream.fileno())
        os.replace(temporary_path, state_file)
    finally:
        temporary_path.unlink(missing_ok=True)


def _alert_message(report: HealthReport, *, event: str) -> tuple[str, str]:
    if event == "recovery":
        subject = f"[MJL][{report.environment}] Backup recovered"
        body = (
            f"Environment: {report.environment}\n"
            "Status: RECOVERED\n\n"
            "The backup checks are healthy again. Confirm the latest recovery point "
            "and close the incident according to the operator procedure.\n"
        )
        return subject, body
    label = "Backup reminder" if event == "reminder" else "Backup alert"
    subject = f"[MJL][{report.environment}] {label}"
    issue_lines = "\n".join(
        f"- [{issue.code}] {issue.message}" for issue in report.issues
    )
    action_lines = "\n".join(f"- {issue.action}" for issue in report.issues)
    body = (
        f"Environment: {report.environment}\n"
        "Status: ACTION REQUIRED\n\n"
        f"Detected problems:\n{issue_lines}\n\n"
        f"Operator actions:\n{action_lines}\n\n"
        "This operational alert contains no application records or uploaded files.\n"
    )
    return subject, body


def process_report(
    config: MonitorConfig,
    report: HealthReport,
    *,
    state_file: Path,
    now: datetime,
    deliver: Callable[[MailConfig, str, str], None],
) -> str:
    if config.mail is None:
        raise ValueError("Email alerts are not configured")
    try:
        active_before, last_sent_at = _load_state(state_file)
    except InvalidMonitorState as error:
        print(f"Warning: invalid state ignored: {error}", file=sys.stderr)
        active_before, last_sent_at = (), None
    active_now = tuple(sorted(issue.code for issue in report.issues))
    event: str | None = None
    if active_now and active_now != active_before:
        event = "alert"
    elif active_now and last_sent_at is not None:
        if last_sent_at > now or (now - last_sent_at).total_seconds() >= 24 * 60 * 60:
            event = "reminder"
    elif not active_now and active_before:
        event = "recovery"

    if event is None:
        return "alert suppressed" if active_now else "healthy"
    subject, body = _alert_message(report, event=event)
    deliver(config.mail, subject, body)
    _save_state(state_file, active_now, now)
    return {
        "alert": "alert sent",
        "reminder": "reminder sent",
        "recovery": "recovery sent",
    }[event]


def send_email(mail: MailConfig, subject: str, body: str) -> None:
    message = EmailMessage()
    message["From"] = mail.sender
    message["To"] = mail.recipient
    message["Subject"] = subject
    message.set_content(body)
    tls_context = ssl.create_default_context(
        cafile=str(mail.ca_file) if mail.ca_file else None
    )
    if mail.security == "tls":
        client_context = smtplib.SMTP_SSL(
            mail.host, mail.port, timeout=30, context=tls_context
        )
    else:
        client_context = smtplib.SMTP(mail.host, mail.port, timeout=30)
    with client_context as client:
        if mail.security == "starttls":
            client.ehlo()
            client.starttls(context=tls_context)
            client.ehlo()
        if mail.username is not None and mail.password is not None:
            client.login(mail.username, mail.password)
        client.send_message(message)


def read_service_result(service: str) -> str:
    try:
        result = subprocess.run(
            [
                "/usr/bin/systemctl",
                "show",
                "--property=Result",
                "--value",
                service,
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired):
        return "unavailable"
    if result.returncode != 0:
        return "unavailable"
    return result.stdout.strip() or "unknown"


def main(
    argv: list[str] | None = None,
    *,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
    service_result: Callable[[str], str] = read_service_result,
    disk_usage: Callable[[Path], DiskUsage] = shutil.disk_usage,
    deliver: Callable[[MailConfig, str, str], None] = send_email,
) -> int:
    argument_parser = argparse.ArgumentParser(
        description="Check VM PostgreSQL backup health and send bounded alerts."
    )
    argument_parser.add_argument("--config", required=True, type=Path)
    argument_parser.add_argument("--status", action="store_true")
    argument_parser.add_argument(
        "--state-file",
        type=Path,
        default=Path("/var/lib/mjl-backup-monitor/state.json"),
    )
    arguments = argument_parser.parse_args(argv)
    try:
        config = load_config(arguments.config)
        checked_at = now().astimezone(UTC)
        report = evaluate_health(
            config,
            now=checked_at,
            service_result=service_result,
            disk_usage=disk_usage,
        )
        print(format_status(config, report))
        if config.mail is None:
            print("Email alerts are not configured.", file=sys.stderr)
            return 2
        if arguments.status:
            return 1 if report.issues else 0
        outcome = process_report(
            config,
            report,
            state_file=arguments.state_file,
            now=checked_at,
            deliver=deliver,
        )
        print(f"Alert action: {outcome}")
        return 1 if report.issues else 0
    except (ValueError, OSError, smtplib.SMTPException) as error:
        print(f"Backup monitor failed: {error}", file=sys.stderr)
        return 2


def _complete_backups(config: MonitorConfig) -> list[tuple[datetime, Path]]:
    backups: list[tuple[datetime, Path]] = []
    for path in config.backup_dir.glob(f"mjl-{config.environment}-*.dump"):
        if not path.is_file() or path.is_symlink():
            continue
        match = BACKUP_NAME.fullmatch(path.name)
        if match is None or match.group(1) != config.environment:
            continue
        checksum = path.with_name(f"{path.name}.sha256")
        if not checksum.is_file() or checksum.is_symlink():
            continue
        try:
            checksum_parts = checksum.read_text(encoding="ascii").split()
        except (OSError, UnicodeError):
            continue
        if (
            len(checksum_parts) != 2
            or re.fullmatch(r"[a-f0-9]{64}", checksum_parts[0]) is None
            or checksum_parts[1] != path.name
        ):
            continue
        try:
            timestamp = datetime.strptime(match.group(2), "%Y%m%dT%H%M%SZ").replace(
                tzinfo=UTC
            )
        except ValueError:
            continue
        backups.append((timestamp, path))
    return backups


def evaluate_health(
    config: MonitorConfig,
    *,
    now: datetime,
    service_result: Callable[[str], str],
    disk_usage: Callable[[Path], DiskUsage] = shutil.disk_usage,
) -> HealthReport:
    issues: list[HealthIssue] = []
    result = service_result(config.backup_service).strip() or "unknown"
    if result != "success":
        issues.append(
            HealthIssue(
                "backup_service_failed",
                f"The last backup service result is {result}.",
                "Inspect the backup service journal and run a manual backup.",
            )
        )

    backups = _complete_backups(config)
    latest_name: str | None = None
    latest_age: int | None = None
    if not backups:
        issues.append(
            HealthIssue(
                "no_complete_backup",
                "No complete backup and checksum pair was found.",
                "Run and verify a manual backup before relying on the schedule.",
            )
        )
    else:
        latest_timestamp, latest_path = max(backups, key=lambda item: item[0])
        latest_name = latest_path.name
        latest_age_seconds = (now - latest_timestamp).total_seconds()
        latest_age = int(latest_age_seconds // 3600)
        if latest_timestamp > now:
            issues.append(
                HealthIssue(
                    "backup_timestamp_future",
                    "The newest complete backup has a timestamp in the future.",
                    "Check the VM clock and verify the backup before relying on it.",
                )
            )
        elif latest_age_seconds > config.max_age_hours * 60 * 60:
            issues.append(
                HealthIssue(
                    "stale_backup",
                    f"The newest complete backup is {latest_age} hours old.",
                    "Inspect the timer and create a fresh verified backup.",
                )
            )

    usage = disk_usage(config.backup_dir)
    free_percent = int((usage.free * 100) // usage.total) if usage.total else 0
    if free_percent < config.minimum_free_percent:
        issues.append(
            HealthIssue(
                "low_backup_space",
                f"Backup storage has {free_percent}% free space remaining.",
                "Free approved storage or increase the VM disk before the next backup.",
            )
        )

    return HealthReport(
        environment=config.environment,
        issues=tuple(issues),
        latest_backup_name=latest_name,
        latest_backup_age_hours=latest_age,
        free_percent=free_percent,
        service_result=result,
    )


if __name__ == "__main__":
    raise SystemExit(main())
