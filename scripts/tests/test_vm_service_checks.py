"""Exercise operator preflight with disposable responses, no network access."""

import importlib.util
import socket
import ssl
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest


@pytest.mark.parametrize("denied", [False, True])
def test_preflight_checks_all_services_without_writes_or_secret_output(
    monkeypatch, capsys, denied
):
    root = Path(__file__).resolve().parents[2]
    monkeypatch.syspath_prepend(str(root / "backend"))
    spec = importlib.util.spec_from_file_location(
        "vm_check_services", root / "deploy/vm/check_services.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(sys, "argv", ["check_services.py", "all"])
    secret = "not-for-output-disposable-secret"
    records = {
        "application": {
            "environment": "vm-preprod",
            "app_base_url": "https://app.example.com",
            "auth_key": "a" * 64,
        },
        "mail": {
            "MAIL_HOST": "mail.justice.bj",
            "MAIL_PORT": 587,
            "MAIL_USE_TLS": "true",
            "MAIL_FROM_ADDRESS": "test@example.com",
            "MAIL_USERNAME": "disposable",
            "MAIL_PASSWORD": secret,
        },
        "minio": {
            "MINIO_ENDPOINT": "storage.example.com",
            "MINIO_BUCKET": "disposable",
            "MINIO_SECURE": True,
            "MINIO_ACCESS_KEY": "disposable",
            "MINIO_SECRET_KEY": secret,
        },
    }
    monkeypatch.setattr(
        module,
        "read_bootstrap",
        lambda: {
            "VAULT_ADDR": "https://vault.example.com",
            "VAULT_ROLE_ID": secret,
            "VAULT_SECRET_ID": secret,
            "VAULT_MOUNT": "secret",
            "VAULT_SECRET_PATH": "disposable/env",
        },
    )

    class Vault:
        def __init__(self, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def read_kv(self, path):
            return records[path.rsplit("/", 1)[-1]]

    class SMTP:
        def __init__(self, **kwargs):
            self.encrypted = False

        def connect(self, host, port):
            return 220, b"disposable greeting"

        def ehlo(self):
            return 250, b"disposable capabilities"

        def has_extn(self, extension):
            return extension == "starttls"

        def starttls(self, *, context):
            assert context.verify_mode == ssl.CERT_REQUIRED
            assert context.check_hostname
            self.encrypted = True

        def close(self):
            assert self.encrypted

    class Denied(Exception):
        code = "AccessDenied"

    class Storage:
        def __init__(self, *args, **kwargs):
            pass

        def bucket_exists(self, bucket):
            if denied:
                raise Denied(secret)
            return True

        def get_bucket_versioning(self, bucket):
            return SimpleNamespace(status="Enabled")

    monkeypatch.setattr(module, "VaultAppRoleClient", Vault)
    monkeypatch.setattr(module.smtplib, "SMTP", SMTP)
    monkeypatch.setattr(
        module.socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("172.17.57.96", 587))
        ],
    )
    monkeypatch.setattr("app.planning.operations.document_storage.Minio", Storage)
    assert module.main() == (1 if denied else 0)
    output = capsys.readouterr().out
    assert "OK: application" in output
    assert "OK: smtp" in output
    assert "OK: MinIO versioning inspection" in output
    assert secret not in output and "a" * 64 not in output
    if denied:
        assert "AccessDenied" in output
    else:
        assert "OK: minio" in output
