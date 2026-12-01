from __future__ import annotations

import importlib.util
import io
import os
import socketserver
import ssl
import subprocess
import sys
import tempfile
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import ModuleType
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MONITOR_PATH = PROJECT_ROOT / "scripts" / "vm-backup-monitor.py"


def load_monitor() -> ModuleType:
    spec = importlib.util.spec_from_file_location("vm_backup_monitor", MONITOR_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("Could not load the VM backup monitor")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class VmBackupMonitorHealthTest(unittest.TestCase):
    def setUp(self) -> None:
        self.monitor = load_monitor()
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.backup_dir = self.root / "backups"
        self.backup_dir.mkdir(mode=0o700)
        os.chmod(self.backup_dir, 0o700)
        self.config = self.monitor.MonitorConfig(
            environment="vm-rehearsal",
            backup_dir=self.backup_dir,
            backup_service="mjl-vm-backup.service",
            max_age_hours=24,
            minimum_free_percent=20,
            mail=None,
        )
        self.now = datetime(2026, 12, 2, 12, 0, tzinfo=UTC)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def create_backup(self, timestamp: str) -> None:
        name = f"mjl-vm-rehearsal-{timestamp}.dump"
        (self.backup_dir / name).write_bytes(b"disposable backup")
        (self.backup_dir / f"{name}.sha256").write_text(
            f"{'a' * 64}  {name}\n", encoding="ascii"
        )

    def disk_with_free_percent(self, percent: int):
        return self.monitor.DiskUsage(total=100, used=100 - percent, free=percent)

    def test_reports_fresh_successful_backup_as_healthy(self) -> None:
        self.create_backup("20261202T020000Z")

        health = self.monitor.evaluate_health(
            self.config,
            now=self.now,
            service_result=lambda _: "success",
            disk_usage=lambda _: self.disk_with_free_percent(40),
        )

        self.assertEqual(health.issues, ())
        self.assertEqual(health.latest_backup_age_hours, 10)
        self.assertEqual(health.free_percent, 40)

    def test_reports_missing_backup_failed_service_and_low_space(self) -> None:
        health = self.monitor.evaluate_health(
            self.config,
            now=self.now,
            service_result=lambda _: "timeout",
            disk_usage=lambda _: self.disk_with_free_percent(10),
        )

        self.assertEqual(
            {issue.code for issue in health.issues},
            {"backup_service_failed", "no_complete_backup", "low_backup_space"},
        )

    def test_reports_backup_older_than_24_hours(self) -> None:
        self.create_backup("20261201T110000Z")

        health = self.monitor.evaluate_health(
            self.config,
            now=self.now,
            service_result=lambda _: "success",
            disk_usage=lambda _: self.disk_with_free_percent(40),
        )

        self.assertEqual([issue.code for issue in health.issues], ["stale_backup"])
        self.assertEqual(health.latest_backup_age_hours, 25)

    def test_reports_backup_as_soon_as_it_exceeds_24_hours(self) -> None:
        self.create_backup("20261201T120000Z")

        health = self.monitor.evaluate_health(
            self.config,
            now=datetime(2026, 12, 2, 12, 1, tzinfo=UTC),
            service_result=lambda _: "success",
            disk_usage=lambda _: self.disk_with_free_percent(40),
        )

        self.assertEqual([issue.code for issue in health.issues], ["stale_backup"])
        self.assertEqual(health.latest_backup_age_hours, 24)

    def test_reports_backup_timestamp_in_the_future(self) -> None:
        self.create_backup("20261202T130000Z")

        health = self.monitor.evaluate_health(
            self.config,
            now=self.now,
            service_result=lambda _: "success",
            disk_usage=lambda _: self.disk_with_free_percent(40),
        )

        self.assertEqual(
            [issue.code for issue in health.issues], ["backup_timestamp_future"]
        )

    def test_ignores_malformed_backup_timestamp_and_reports_no_backup(self) -> None:
        self.create_backup("20261399T990000Z")

        health = self.monitor.evaluate_health(
            self.config,
            now=self.now,
            service_result=lambda _: "success",
            disk_usage=lambda _: self.disk_with_free_percent(40),
        )

        self.assertEqual(
            [issue.code for issue in health.issues], ["no_complete_backup"]
        )


class VmBackupMonitorConfigAndStatusTest(unittest.TestCase):
    def setUp(self) -> None:
        self.monitor = load_monitor()
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.backup_dir = self.root / "backups"
        self.backup_dir.mkdir(mode=0o700)
        os.chmod(self.backup_dir, 0o700)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def write_config(
        self,
        *,
        mode: int = 0o600,
        backup_dir: Path | None = None,
        mail_configured: bool = False,
        ca_file: Path | None = None,
    ) -> Path:
        config_path = self.root / "monitor.ini"
        config_path.write_text(
            "\n".join(
                (
                    "[backup]",
                    "environment = vm-rehearsal",
                    f"directory = {backup_dir or self.backup_dir}",
                    "service = mjl-vm-backup.service",
                    "max_age_hours = 24",
                    "minimum_free_percent = 20",
                    "",
                    "[mail]",
                    f"host = {'smtp.example.test' if mail_configured else ''}",
                    "port = 587",
                    "security = starttls",
                    f"username = {'monitor-user' if mail_configured else ''}",
                    f"password = {'test-password' if mail_configured else ''}",
                    f"sender = {'monitor@example.test' if mail_configured else ''}",
                    f"recipient = {'operator@example.test' if mail_configured else ''}",
                    f"ca_file = {ca_file or ''}",
                    "",
                )
            ),
            encoding="utf-8",
        )
        os.chmod(config_path, mode)
        return config_path

    def test_status_explains_that_email_is_not_configured(self) -> None:
        config = self.monitor.load_config(self.write_config())
        report = self.monitor.HealthReport(
            environment="vm-rehearsal",
            issues=(),
            latest_backup_name="mjl-vm-rehearsal-20261202T020000Z.dump",
            latest_backup_age_hours=10,
            free_percent=40,
            service_result="success",
        )

        output = self.monitor.format_status(config, report)

        self.assertIn("Backup health: healthy", output)
        self.assertIn("Latest complete backup: 10 hours old", output)
        self.assertIn("Email alerts: not configured", output)

    def test_rejects_configuration_readable_by_other_users(self) -> None:
        with self.assertRaisesRegex(ValueError, "owned by the caller and private"):
            self.monitor.load_config(self.write_config(mode=0o644))

    def test_rejects_noncanonical_backup_directory(self) -> None:
        noncanonical = self.backup_dir / ".." / "backups"

        with self.assertRaisesRegex(ValueError, "canonical"):
            self.monitor.load_config(self.write_config(backup_dir=noncanonical))

    def test_rejects_mail_ca_file_writable_by_other_users(self) -> None:
        ca_file = self.root / "mail-ca.pem"
        ca_file.write_text("disposable CA", encoding="ascii")
        os.chmod(ca_file, 0o666)

        with self.assertRaisesRegex(ValueError, "Mail CA file.*not writable"):
            self.monitor.load_config(
                self.write_config(mail_configured=True, ca_file=ca_file)
            )

    def test_status_command_reports_health_without_sending_email(self) -> None:
        backup_name = "mjl-vm-rehearsal-20261202T020000Z.dump"
        (self.backup_dir / backup_name).write_bytes(b"disposable backup")
        (self.backup_dir / f"{backup_name}.sha256").write_text(
            f"{'a' * 64}  {backup_name}\n", encoding="ascii"
        )
        output = io.StringIO()
        errors = io.StringIO()

        with redirect_stdout(output), redirect_stderr(errors):
            result = self.monitor.main(
                ["--config", str(self.write_config()), "--status"],
                now=lambda: datetime(2026, 12, 2, 12, 0, tzinfo=UTC),
                service_result=lambda _: "success",
                disk_usage=lambda _: self.monitor.DiskUsage(100, 60, 40),
                deliver=lambda *_: self.fail("Status must not send email"),
            )

        self.assertEqual(result, 2)
        self.assertIn("Backup health: healthy", output.getvalue())
        self.assertIn("Email alerts: not configured", output.getvalue())
        self.assertIn("Email alerts are not configured", errors.getvalue())

    def test_missing_mail_port_is_reported_as_a_configuration_error(self) -> None:
        config_path = self.write_config(mail_configured=True)
        config_path.write_text(
            config_path.read_text(encoding="utf-8").replace("port = 587\n", ""),
            encoding="utf-8",
        )
        errors = io.StringIO()

        with redirect_stderr(errors):
            result = self.monitor.main(["--config", str(config_path), "--status"])

        self.assertEqual(result, 2)
        self.assertIn("Mail port must be a number", errors.getvalue())

    def test_malformed_mail_address_is_reported_as_a_configuration_error(self) -> None:
        config_path = self.write_config(mail_configured=True)
        config_path.write_text(
            config_path.read_text(encoding="utf-8").replace(
                "recipient = operator@example.test", "recipient = a@"
            ),
            encoding="utf-8",
        )
        errors = io.StringIO()

        with redirect_stderr(errors):
            result = self.monitor.main(["--config", str(config_path), "--status"])

        self.assertEqual(result, 2)
        self.assertIn(
            "Mail recipient must be one valid email address", errors.getvalue()
        )


class VmBackupMonitorAlertLifecycleTest(unittest.TestCase):
    def setUp(self) -> None:
        self.monitor = load_monitor()
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        os.chmod(self.root, 0o700)
        self.state_file = self.root / "state.json"
        self.mail = self.monitor.MailConfig(
            host="smtp.example.test",
            port=465,
            security="tls",
            username="monitor-user",
            password="private-test-password",
            sender="monitor@example.test",
            recipient="operator@example.test",
            ca_file=None,
        )
        self.config = self.monitor.MonitorConfig(
            environment="vm-production",
            backup_dir=self.root,
            backup_service="mjl-vm-backup.service",
            max_age_hours=24,
            minimum_free_percent=20,
            mail=self.mail,
        )
        self.started = datetime(2026, 12, 2, 12, 0, tzinfo=UTC)
        self.deliveries: list[tuple[str, str]] = []

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def report(self, *issues: str):
        return self.monitor.HealthReport(
            environment="vm-production",
            issues=tuple(
                self.monitor.HealthIssue(code, f"Problem {code}", f"Fix {code}")
                for code in issues
            ),
            latest_backup_name=None,
            latest_backup_age_hours=None,
            free_percent=10,
            service_result="exit-code" if issues else "success",
        )

    def deliver(self, _mail, subject: str, body: str) -> None:
        self.deliveries.append((subject, body))

    def test_sends_initial_alert_daily_reminder_and_recovery(self) -> None:
        problem = self.report("backup_service_failed", "low_backup_space")

        first = self.monitor.process_report(
            self.config,
            problem,
            state_file=self.state_file,
            now=self.started,
            deliver=self.deliver,
        )
        suppressed = self.monitor.process_report(
            self.config,
            problem,
            state_file=self.state_file,
            now=self.started + timedelta(hours=1),
            deliver=self.deliver,
        )
        reminder = self.monitor.process_report(
            self.config,
            problem,
            state_file=self.state_file,
            now=self.started + timedelta(hours=24),
            deliver=self.deliver,
        )
        recovered = self.monitor.process_report(
            self.config,
            self.report(),
            state_file=self.state_file,
            now=self.started + timedelta(hours=25),
            deliver=self.deliver,
        )

        self.assertEqual(
            (first, suppressed, reminder, recovered),
            ("alert sent", "alert suppressed", "reminder sent", "recovery sent"),
        )
        self.assertEqual(len(self.deliveries), 3)
        self.assertIn("Backup alert", self.deliveries[0][0])
        self.assertIn("vm-production", self.deliveries[0][1])
        self.assertIn("backup_service_failed", self.deliveries[0][1])
        self.assertNotIn("private-test-password", self.deliveries[0][1])
        self.assertIn("Backup recovered", self.deliveries[2][0])

    def test_failed_delivery_is_retried_without_suppressing_alert(self) -> None:
        attempts = 0

        def fail_once(_mail, _subject: str, _body: str) -> None:
            nonlocal attempts
            attempts += 1
            if attempts == 1:
                raise OSError("mail unavailable")

        with self.assertRaisesRegex(OSError, "mail unavailable"):
            self.monitor.process_report(
                self.config,
                self.report("stale_backup"),
                state_file=self.state_file,
                now=self.started,
                deliver=fail_once,
            )

        result = self.monitor.process_report(
            self.config,
            self.report("stale_backup"),
            state_file=self.state_file,
            now=self.started + timedelta(minutes=15),
            deliver=fail_once,
        )

        self.assertEqual(result, "alert sent")
        self.assertEqual(attempts, 2)

    def test_rejects_symlinked_state_before_sending(self) -> None:
        self.state_file.symlink_to(self.root / "missing-state-target")

        with self.assertRaisesRegex(ValueError, "state file.*symlink"):
            self.monitor.process_report(
                self.config,
                self.report("stale_backup"),
                state_file=self.state_file,
                now=self.started,
                deliver=self.deliver,
            )

        self.assertEqual(self.deliveries, [])

    def test_corrupt_state_does_not_block_a_current_alert(self) -> None:
        self.state_file.write_text("not valid JSON\n", encoding="utf-8")
        os.chmod(self.state_file, 0o600)
        errors = io.StringIO()

        with redirect_stderr(errors):
            result = self.monitor.process_report(
                self.config,
                self.report("stale_backup"),
                state_file=self.state_file,
                now=self.started,
                deliver=self.deliver,
            )

        self.assertEqual(result, "alert sent")
        self.assertEqual(len(self.deliveries), 1)
        self.assertIn("invalid state ignored", errors.getvalue().lower())
        saved_state = self.monitor.json.loads(
            self.state_file.read_text(encoding="utf-8")
        )
        self.assertEqual(saved_state["active_issues"], ["stale_backup"])

    def test_future_state_timestamp_does_not_suppress_a_reminder(self) -> None:
        self.state_file.write_text(
            self.monitor.json.dumps(
                {
                    "active_issues": ["stale_backup"],
                    "last_sent_at": (self.started + timedelta(days=2)).isoformat(),
                }
            ),
            encoding="utf-8",
        )
        os.chmod(self.state_file, 0o600)

        result = self.monitor.process_report(
            self.config,
            self.report("stale_backup"),
            state_file=self.state_file,
            now=self.started,
            deliver=self.deliver,
        )

        self.assertEqual(result, "reminder sent")
        self.assertEqual(len(self.deliveries), 1)
        saved_state = self.monitor.json.loads(
            self.state_file.read_text(encoding="utf-8")
        )
        self.assertEqual(saved_state["last_sent_at"], self.started.isoformat())


class VmBackupMonitorMailTransportTest(unittest.TestCase):
    def setUp(self) -> None:
        self.monitor = load_monitor()

    def test_uses_encrypted_authenticated_smtp_and_expected_headers(self) -> None:
        events: list[object] = []

        class FakeSmtp:
            def __init__(self, host, port, *, timeout, context=None):
                events.append(("connect", host, port, timeout, context is not None))

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def login(self, username, password):
                events.append(("login", username, password))

            def send_message(self, message):
                events.append(
                    (
                        "message",
                        message["From"],
                        message["To"],
                        message["Subject"],
                        message.get_content(),
                    )
                )

        mail = self.monitor.MailConfig(
            host="smtp.example.test",
            port=465,
            security="tls",
            username="monitor-user",
            password="private-test-password",
            sender="monitor@example.test",
            recipient="operator@example.test",
            ca_file=None,
        )

        with patch.object(self.monitor.smtplib, "SMTP_SSL", FakeSmtp):
            self.monitor.send_email(mail, "Backup alert", "Action required")

        self.assertEqual(events[0][:4], ("connect", "smtp.example.test", 465, 30))
        self.assertEqual(events[1], ("login", "monitor-user", "private-test-password"))
        self.assertEqual(
            events[2][1:4],
            ("monitor@example.test", "operator@example.test", "Backup alert"),
        )
        self.assertIn("Action required", events[2][4])

    def test_upgrades_starttls_before_sending(self) -> None:
        events: list[str] = []

        class FakeSmtp:
            def __init__(self, _host, _port, *, timeout):
                self.timeout = timeout

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def ehlo(self):
                events.append("ehlo")

            def starttls(self, *, context):
                self.context = context
                events.append("starttls")

            def send_message(self, _message):
                events.append("send")

        mail = self.monitor.MailConfig(
            host="smtp.example.test",
            port=587,
            security="starttls",
            username=None,
            password=None,
            sender="monitor@example.test",
            recipient="operator@example.test",
            ca_file=None,
        )

        with patch.object(self.monitor.smtplib, "SMTP", FakeSmtp):
            self.monitor.send_email(mail, "Backup alert", "Action required")

        self.assertEqual(events, ["ehlo", "starttls", "ehlo", "send"])

    def test_delivers_to_disposable_tls_smtp_receiver(self) -> None:
        with tempfile.TemporaryDirectory() as test_directory:
            test_root = Path(test_directory)
            certificate = test_root / "smtp.crt"
            private_key = test_root / "smtp.key"
            subprocess.run(
                [
                    "/usr/bin/openssl",
                    "req",
                    "-x509",
                    "-newkey",
                    "rsa:2048",
                    "-nodes",
                    "-keyout",
                    str(private_key),
                    "-out",
                    str(certificate),
                    "-days",
                    "1",
                    "-subj",
                    "/CN=localhost",
                    "-addext",
                    "subjectAltName=DNS:localhost",
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            received: list[bytes] = []
            server_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            server_context.load_cert_chain(certificate, private_key)

            class Receiver(socketserver.StreamRequestHandler):
                def handle(self) -> None:
                    self.wfile.write(b"220 localhost disposable receiver\r\n")
                    while line := self.rfile.readline():
                        command = line.split(maxsplit=1)[0].upper()
                        if command in {b"EHLO", b"HELO"}:
                            self.wfile.write(b"250-localhost\r\n250 AUTH PLAIN\r\n")
                        elif command == b"AUTH":
                            self.wfile.write(b"235 authenticated\r\n")
                        elif command in {b"MAIL", b"RCPT"}:
                            self.wfile.write(b"250 accepted\r\n")
                        elif command == b"DATA":
                            self.wfile.write(b"354 end with dot\r\n")
                            message_lines: list[bytes] = []
                            while (message_line := self.rfile.readline()) != b".\r\n":
                                message_lines.append(message_line)
                            received.append(b"".join(message_lines))
                            self.wfile.write(b"250 queued\r\n")
                        elif command == b"QUIT":
                            self.wfile.write(b"221 bye\r\n")
                            return
                        else:
                            self.wfile.write(b"250 ok\r\n")

            class TlsServer(socketserver.TCPServer):
                allow_reuse_address = True

                def get_request(self):
                    connection, address = super().get_request()
                    return server_context.wrap_socket(
                        connection, server_side=True
                    ), address

            try:
                receiver_server = TlsServer(("127.0.0.1", 0), Receiver)
            except PermissionError:
                self.skipTest("local sockets are unavailable in this sandbox")
            with receiver_server as receiver:
                receiver_thread = threading.Thread(
                    target=receiver.serve_forever, daemon=True
                )
                receiver_thread.start()
                try:
                    mail = self.monitor.MailConfig(
                        host="localhost",
                        port=receiver.server_address[1],
                        security="tls",
                        username="monitor-user",
                        password="disposable-password",
                        sender="monitor@example.test",
                        recipient="operator@example.test",
                        ca_file=certificate,
                    )
                    self.monitor.send_email(
                        mail, "Backup alert", "Disposable receiver message"
                    )
                finally:
                    receiver.shutdown()
                    receiver_thread.join(timeout=5)

            self.assertEqual(len(received), 1)
            self.assertIn(b"Subject: Backup alert", received[0])
            self.assertIn(b"Disposable receiver message", received[0])


if __name__ == "__main__":
    unittest.main()
