"""Read-only VM preflight, also usable with the previously loaded backend image.

Authenticates to Vault and reads fixed records; never logs credentials. SMTP
checks stop before authentication or sending. MinIO checks inspect the bucket
and versioning only: no listing, object reads, uploads, deletes or changes.
"""

import argparse
import smtplib
import socket
import ssl

from pydantic import SecretStr

from app.core.vault_client import VaultAppRoleClient
from app.core.vm_settings import ObjectStorageSettings, SMTPSettings, VMSettings
from app.core.vm_vault import _minio, _smtp, read_bootstrap


def check(label, operation):
    print("Checking:", label, flush=True)
    try:
        operation()
    except Exception as error:
        known = {
            "AccessDenied",
            "NoSuchBucket",
            "InvalidAccessKeyId",
            "SignatureDoesNotMatch",
            "RequestTimeTooSkewed",
        }
        code = getattr(error, "code", None)
        print("FAILED:", label)
        print("Category:", code if code in known else type(error).__name__)
        return False
    print("OK:", label, flush=True)
    return True


def application(record):
    if record["environment"] not in {"vm-preprod", "vm-production"}:
        raise ValueError
    VMSettings.validate_origin(record["app_base_url"])
    VMSettings.validate_key(SecretStr(record["auth_key"]))
    # gateway_address is no longer ministry-owned; the release supplies its
    # private Docker gateway identity. Do not validate the obsolete Vault field.


def smtp(record):
    values = dict(record)
    # Permit running this probe on the old image that rejects "true". This
    # changes only the diagnostic's in-memory copy, never the Vault record.
    mode = values.get("MAIL_USE_TLS")
    if (
        isinstance(mode, str)
        and mode.strip().lower() == "true"
        and values.get("MAIL_PORT") == 587
    ):
        values["MAIL_USE_TLS"] = "starttls"
    settings = SMTPSettings.model_validate(_smtp(values))
    print("SMTP port:", settings.port, flush=True)
    addresses = socket.getaddrinfo(
        settings.host, settings.port, type=socket.SOCK_STREAM
    )
    if settings.host == "mail.justice.bj":
        if not addresses or any(item[4][0] != "172.17.57.96" for item in addresses):
            print("Ministry hostname mapping: NOT EFFECTIVE")
            raise ValueError
        print("Ministry hostname mapping: OK", flush=True)
    else:
        print("Configured SMTP hostname differs from ministry mapping.")
        raise ValueError
    context = ssl.create_default_context()
    if settings.security == "ssl":
        client = smtplib.SMTP_SSL(
            settings.host,
            settings.port,
            timeout=10,
            context=context,
            local_hostname="sigre-precheck.invalid",
        )
    else:
        client = smtplib.SMTP(timeout=10, local_hostname="sigre-precheck.invalid")
    try:
        if settings.security == "starttls":
            code, _ = client.connect(settings.host, settings.port)
            if code != 220:
                raise ValueError
            code, _ = client.ehlo()
            if code != 250 or not client.has_extn("starttls"):
                print("STARTTLS not available in SMTP greeting.")
                raise ValueError
            client.starttls(context=context)
        code, _ = client.ehlo()
        if code != 250:
            raise ValueError
        print("Verified encrypted SMTP connection: OK")
        print("No authentication attempted; no email sent.")
    finally:
        client.close()


def minio(record):
    values = _minio(record)
    values.update(connect_timeout_seconds=5.0, read_timeout_seconds=10.0, max_retries=0)
    settings = ObjectStorageSettings.model_validate(values).minio_settings()
    if settings is None:
        raise ValueError
    client = settings.client()

    def bucket():
        if not client.bucket_exists(settings.bucket):
            print("Configured bucket: NOT FOUND")
            raise ValueError

    def versioning():
        status = client.get_bucket_versioning(settings.bucket).status
        if status != "Enabled":
            print("Versioning: NOT ENABLED")
            raise ValueError

    accessible = check("MinIO bucket inspection", bucket)
    versioned = check("MinIO versioning inspection", versioning)
    print("File read/write permissions remain unverified; no objects accessed.")
    if not accessible or not versioned:
        raise RuntimeError


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "service",
        choices=("application", "smtp", "minio", "all"),
        default="all",
        nargs="?",
    )
    args = parser.parse_args()
    passed = True
    try:
        bootstrap = read_bootstrap()
        with VaultAppRoleClient(
            address=bootstrap["VAULT_ADDR"],
            role_id=bootstrap["VAULT_ROLE_ID"],
            secret_id=bootstrap["VAULT_SECRET_ID"],
            kv_mount=bootstrap["VAULT_MOUNT"],
        ) as vault:
            for name, record, operation in (
                ("application", "application", application),
                ("smtp", "mail", smtp),
                ("minio", "minio", minio),
            ):
                if args.service in (name, "all"):

                    def inspect(record=record, operation=operation):
                        operation(
                            vault.read_kv(bootstrap["VAULT_SECRET_PATH"] + "/" + record)
                        )

                    passed = check(name, inspect) and passed
    except Exception:
        print("Vault bootstrap/client unavailable; no secret values displayed.")
        return 1
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
