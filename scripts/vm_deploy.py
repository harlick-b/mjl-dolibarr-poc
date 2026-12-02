#!/usr/bin/python3
"""Install one immutable MJL application release on a self-hosted VM."""

from __future__ import annotations

import argparse
import configparser
import fcntl
import hashlib
import hmac
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Protocol
from urllib.parse import urlsplit

SHA256 = re.compile(r"[a-f0-9]{64}")
COMMIT = re.compile(r"[a-f0-9]{40}")
REVISION = re.compile(r"[A-Za-z0-9_]{1,128}")
IMAGE = re.compile(r"[a-z0-9][a-z0-9._/-]*(?::[A-Za-z0-9._-]+)?@sha256:[a-f0-9]{64}")
REQUIRED_OPERATOR_FILES = {
    "compose.vm.yaml",
    "provision-runtime-role.sql",
    "vm-backup-monitor.py",
    "vm-backup.sh",
    "vm_deploy.py",
}


class DeploymentError(RuntimeError):
    """The release cannot be installed safely."""


class RollbackStateError(DeploymentError):
    """A verified rollback is available but its state could not be saved."""


@dataclass(frozen=True)
class Predecessor:
    commit: str
    backend_image: str
    gateway_image: str
    alembic_head: str


@dataclass(frozen=True)
class Release:
    version: int
    commit: str
    created_at: str
    backend_image: str
    gateway_image: str
    postgres_image: str
    alembic_head: str
    operator_files_sha256: str
    tested_predecessor: Predecessor | None
    branch_sequence: int = 1

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class DeployConfig:
    environment: str
    compose_project: str
    compose_file: Path
    env_file: Path
    backup_command: Path
    backup_config: Path
    monitor_command: Path
    monitor_config: Path
    state_dir: Path
    maintenance_dir: Path
    public_url: str
    timeout_seconds: int
    tls_certificate: Path
    tls_private_key: Path
    minimum_free_bytes: int
    operator_files: tuple[Path, ...] = ()
    backup_service: str = "mjl-vm-backup.service"


class Runner(Protocol):
    def run(
        self, command: list[str], *, timeout: int, capture: bool = False
    ) -> str: ...

    def record(self, stage: str) -> None: ...


class SystemRunner:
    def run(self, command: list[str], *, timeout: int, capture: bool = False) -> str:
        try:
            completed = subprocess.run(
                command,
                check=True,
                text=True,
                capture_output=capture,
                timeout=timeout,
            )
        except (
            OSError,
            subprocess.CalledProcessError,
            subprocess.TimeoutExpired,
        ) as error:
            raise DeploymentError(f"command failed: {command[0]}") from error
        return completed.stdout if capture else ""

    def record(self, stage: str) -> None:
        print(f"deployment stage: {stage}", flush=True)


def _canonical(path: Path, label: str, *, directory: bool = False) -> Path:
    if not path.is_absolute() or path.is_symlink():
        raise ValueError(f"{label} must be an absolute non-symlink path")
    try:
        resolved = path.resolve(strict=True)
    except OSError as error:
        raise ValueError(f"{label} must already exist") from error
    if (
        resolved != path
        or (directory and not path.is_dir())
        or (not directory and not path.is_file())
    ):
        raise ValueError(f"{label} has an invalid type or path")
    return path


def _private_owned(path: Path, label: str, *, directory: bool = False) -> Path:
    path = _canonical(path, label, directory=directory)
    info = path.stat()
    if info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) & 0o077:
        raise ValueError(f"{label} must be caller-owned and private")
    return path


def _owned_not_writable(path: Path, label: str, *, directory: bool = False) -> Path:
    path = _canonical(path, label, directory=directory)
    info = path.stat()
    if info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) & 0o022:
        raise ValueError(
            f"{label} must be caller-owned and not writable by other users"
        )
    return path


def _immutable_image(value: object, label: str) -> str:
    if not isinstance(value, str) or IMAGE.fullmatch(value) is None:
        raise ValueError(f"{label} must use an immutable digest")
    return value


def _required_env_path(env_file: Path, name: str) -> Path:
    values = []
    for raw_line in env_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key.strip() == name:
            values.append(value.strip())
    if len(values) != 1 or not values[0] or values[0][0] in "'\"":
        raise ValueError(f"{name} must be one unquoted path in the Compose environment")
    return Path(values[0])


def _release_from_dict(payload: object) -> Release:
    if not isinstance(payload, dict) or set(payload) != {
        "version",
        "commit",
        "branch_sequence",
        "created_at",
        "backend_image",
        "gateway_image",
        "postgres_image",
        "alembic_head",
        "operator_files_sha256",
        "tested_predecessor",
    }:
        raise ValueError("release descriptor fields are invalid")
    if payload["version"] != 1:
        raise ValueError("release descriptor version is unsupported")
    if (
        not isinstance(payload["commit"], str)
        or COMMIT.fullmatch(payload["commit"]) is None
    ):
        raise ValueError("release commit is invalid")
    if (
        not isinstance(payload["branch_sequence"], int)
        or payload["branch_sequence"] < 1
    ):
        raise ValueError("release branch sequence is invalid")
    if (
        not isinstance(payload["created_at"], str)
        or re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", payload["created_at"])
        is None
    ):
        raise ValueError("release timestamp is invalid")
    if (
        not isinstance(payload["alembic_head"], str)
        or REVISION.fullmatch(payload["alembic_head"]) is None
    ):
        raise ValueError("release Alembic head is invalid")
    if (
        not isinstance(payload["operator_files_sha256"], str)
        or SHA256.fullmatch(payload["operator_files_sha256"]) is None
    ):
        raise ValueError("operator file checksum is invalid")
    predecessor_payload = payload["tested_predecessor"]
    predecessor = None
    if predecessor_payload is not None:
        if not isinstance(predecessor_payload, dict) or set(predecessor_payload) != {
            "commit",
            "backend_image",
            "gateway_image",
            "alembic_head",
        }:
            raise ValueError("tested predecessor fields are invalid")
        if (
            COMMIT.fullmatch(str(predecessor_payload["commit"])) is None
            or REVISION.fullmatch(str(predecessor_payload["alembic_head"])) is None
        ):
            raise ValueError("tested predecessor identity is invalid")
        predecessor = Predecessor(
            commit=str(predecessor_payload["commit"]),
            backend_image=_immutable_image(
                predecessor_payload["backend_image"], "predecessor backend image"
            ),
            gateway_image=_immutable_image(
                predecessor_payload["gateway_image"], "predecessor gateway image"
            ),
            alembic_head=str(predecessor_payload["alembic_head"]),
        )
    return Release(
        version=1,
        commit=payload["commit"],
        branch_sequence=payload["branch_sequence"],
        created_at=payload["created_at"],
        backend_image=_immutable_image(payload["backend_image"], "backend image"),
        gateway_image=_immutable_image(payload["gateway_image"], "gateway image"),
        postgres_image=_immutable_image(payload["postgres_image"], "PostgreSQL image"),
        alembic_head=payload["alembic_head"],
        operator_files_sha256=payload["operator_files_sha256"],
        tested_predecessor=predecessor,
    )


def load_release(release_path: Path, checksum_path: Path) -> Release:
    release_path = _private_owned(release_path, "Release descriptor")
    checksum_path = _private_owned(checksum_path, "Release checksum")
    checksum_parts = checksum_path.read_text(encoding="ascii").split()
    if len(checksum_parts) != 2 or checksum_parts[1] != release_path.name:
        raise ValueError("release checksum record is invalid")
    actual = hashlib.sha256(release_path.read_bytes()).hexdigest()
    if not SHA256.fullmatch(checksum_parts[0]) or not hmac.compare_digest(
        actual, checksum_parts[0]
    ):
        raise ValueError("release checksum does not match")
    try:
        payload = json.loads(release_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ValueError("release descriptor is not valid JSON") from error
    return _release_from_dict(payload)


def load_config(path: Path) -> DeployConfig:
    path = _private_owned(path, "Deployment configuration")
    parser = configparser.ConfigParser(interpolation=None)
    try:
        with path.open(encoding="utf-8") as stream:
            parser.read_file(stream)
        section = parser["deployment"]
    except (OSError, KeyError, configparser.Error) as error:
        raise ValueError("deployment configuration is invalid") from error
    environment = section.get("environment", "").strip()
    if environment not in {"vm-rehearsal", "vm-preprod", "vm-production"}:
        raise ValueError("deployment environment is invalid")
    project = section.get("compose_project", "").strip()
    if re.fullmatch(r"[a-z0-9][a-z0-9_-]{1,62}", project) is None:
        raise ValueError("Compose project is invalid")
    public_url = section.get("public_url", "").strip().rstrip("/")
    parsed_url = urlsplit(public_url)
    if parsed_url.scheme != "https" or not parsed_url.hostname or parsed_url.path:
        raise ValueError("public_url must be an HTTPS origin")
    try:
        timeout = section.getint("timeout_seconds")
        minimum_free_bytes = section.getint("minimum_free_bytes")
    except ValueError as error:
        raise ValueError("timeouts and disk limits must be whole numbers") from error
    if not 30 <= timeout <= 3600:
        raise ValueError("timeout_seconds must be from 30 to 3600")
    if minimum_free_bytes < 1_073_741_824:
        raise ValueError("minimum_free_bytes must reserve at least 1 GiB")
    operator_files = tuple(
        _owned_not_writable(Path(value.strip()), "Operator file")
        for value in section.get("operator_files", "").splitlines()
        if value.strip()
    )
    if (
        len(operator_files) != len(REQUIRED_OPERATOR_FILES)
        or {path.name for path in operator_files} != REQUIRED_OPERATOR_FILES
    ):
        raise ValueError("operator_files must contain the complete deployment package")
    operator_by_name = {path.name: path for path in operator_files}
    backup_service = section.get("backup_service", "").strip()
    if re.fullmatch(r"[A-Za-z0-9_.@-]+\.service", backup_service) is None:
        raise ValueError("backup_service is invalid")
    env_file = _private_owned(Path(section["env_file"]), "Compose environment")
    tls_certificate = _owned_not_writable(
        Path(section["tls_certificate"]), "TLS certificate"
    )
    tls_private_key = _private_owned(
        Path(section["tls_private_key"]), "TLS private key"
    )
    if _required_env_path(env_file, "MJL_TLS_CERTIFICATE") != tls_certificate:
        raise ValueError("TLS certificate path differs from the Compose environment")
    if _required_env_path(env_file, "MJL_TLS_PRIVATE_KEY") != tls_private_key:
        raise ValueError("TLS private-key path differs from the Compose environment")
    execution_paths = {
        "compose.vm.yaml": Path(section["compose_file"]),
        "vm-backup.sh": Path(section["backup_command"]),
        "vm-backup-monitor.py": Path(section["monitor_command"]),
        "provision-runtime-role.sql": _required_env_path(
            env_file, "MJL_VM_PROVISION_SQL"
        ),
        "vm_deploy.py": Path(__file__).resolve(strict=True),
    }
    if any(
        operator_by_name[name] != execution_path
        for name, execution_path in execution_paths.items()
    ):
        raise ValueError("operator_files do not match the files used by deployment")
    return DeployConfig(
        environment=environment,
        compose_project=project,
        compose_file=_owned_not_writable(Path(section["compose_file"]), "Compose file"),
        env_file=env_file,
        backup_command=_owned_not_writable(
            Path(section["backup_command"]), "Backup command"
        ),
        backup_config=_private_owned(
            Path(section["backup_config"]), "Backup configuration"
        ),
        monitor_command=_owned_not_writable(
            Path(section["monitor_command"]), "Monitor command"
        ),
        monitor_config=_private_owned(
            Path(section["monitor_config"]), "Monitor configuration"
        ),
        state_dir=_private_owned(
            Path(section["state_dir"]), "Release state", directory=True
        ),
        maintenance_dir=_owned_not_writable(
            Path(section["maintenance_dir"]), "Maintenance state", directory=True
        ),
        public_url=public_url,
        timeout_seconds=timeout,
        tls_certificate=tls_certificate,
        tls_private_key=tls_private_key,
        minimum_free_bytes=minimum_free_bytes,
        operator_files=operator_files,
        backup_service=backup_service,
    )


def _operator_checksum(paths: tuple[Path, ...]) -> str:
    digest = hashlib.sha256()
    for path in sorted(paths, key=lambda item: item.name):
        digest.update(path.name.encode())
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def _read_active(config: DeployConfig) -> Release | None:
    path = config.state_dir / "active-release.json"
    if not path.exists():
        return None
    if path.is_symlink() or not path.is_file():
        raise DeploymentError("active release state is invalid")
    try:
        return _release_from_dict(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise DeploymentError("active release state is invalid") from error


def _write_active(config: DeployConfig, release: Release) -> None:
    snapshot = config.state_dir / "active-operator-files"
    temporary_snapshot = Path(
        tempfile.mkdtemp(prefix=".active-operator-files.", dir=config.state_dir)
    )
    try:
        for source in config.operator_files:
            destination = temporary_snapshot / source.name
            shutil.copyfile(source, destination)
            destination.chmod(0o600)
        if (
            _operator_checksum(tuple(temporary_snapshot.iterdir()))
            != release.operator_files_sha256
        ):
            raise DeploymentError(
                "active operator snapshot does not match release state"
            )
        if snapshot.exists():
            shutil.rmtree(snapshot)
        os.replace(temporary_snapshot, snapshot)
    finally:
        shutil.rmtree(temporary_snapshot, ignore_errors=True)

    descriptor = json.dumps(release.to_dict(), indent=2, sort_keys=True) + "\n"
    handle, name = tempfile.mkstemp(prefix=".active-release.", dir=config.state_dir)
    temporary = Path(name)
    try:
        os.fchmod(handle, 0o600)
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write(descriptor)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, config.state_dir / "active-release.json")
    finally:
        temporary.unlink(missing_ok=True)


def _preserve_previous(config: DeployConfig, active: Release) -> None:
    snapshot = config.state_dir / "active-operator-files"
    if not snapshot.is_dir() or snapshot.is_symlink():
        raise DeploymentError("active operator snapshot is missing")
    snapshot_files = tuple(snapshot.iterdir())
    if {
        path.name for path in snapshot_files
    } != REQUIRED_OPERATOR_FILES or _operator_checksum(
        snapshot_files
    ) != active.operator_files_sha256:
        raise DeploymentError("active operator snapshot does not match release state")

    previous = config.state_dir / "previous-release"
    temporary = Path(
        tempfile.mkdtemp(prefix=".previous-release.", dir=config.state_dir)
    )
    try:
        release_path = temporary / "release.json"
        release_path.write_text(
            json.dumps(active.to_dict(), indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        release_path.chmod(0o600)
        operator = temporary / "operator"
        operator.mkdir(mode=0o700)
        for source in snapshot_files:
            destination = operator / source.name
            shutil.copyfile(source, destination)
            destination.chmod(0o600)
        if (
            _operator_checksum(tuple(operator.iterdir()))
            != active.operator_files_sha256
        ):
            raise DeploymentError("previous operator package could not be verified")
        if previous.exists():
            shutil.rmtree(previous)
        os.replace(temporary, previous)
    finally:
        shutil.rmtree(temporary, ignore_errors=True)


def _maintenance(config: DeployConfig, enabled: bool, runner: Runner) -> None:
    flag = config.maintenance_dir / "enabled"
    if flag.is_symlink():
        raise DeploymentError("maintenance state must not be a symlink")
    if enabled:
        descriptor, temporary_name = tempfile.mkstemp(
            prefix=".maintenance.", dir=config.maintenance_dir
        )
        os.close(descriptor)
        os.chmod(temporary_name, 0o644)
        os.replace(temporary_name, flag)
    else:
        flag.unlink(missing_ok=True)
    runner.record(f"maintenance {'enable' if enabled else 'disable'}")


def _compose(config: DeployConfig, release: Release, *arguments: str) -> list[str]:
    return [
        "/usr/bin/env",
        f"MJL_BACKEND_IMAGE={release.backend_image}",
        f"MJL_GATEWAY_IMAGE={release.gateway_image}",
        f"MJL_POSTGRES_IMAGE={release.postgres_image}",
        "/usr/bin/docker",
        "compose",
        "--project-name",
        config.compose_project,
        "--file",
        str(config.compose_file),
        "--env-file",
        str(config.env_file),
        *arguments,
    ]


def _probe(config: DeployConfig, release: Release, runner: Runner) -> None:
    output = runner.run(
        _compose(
            config,
            release,
            "exec",
            "-T",
            "backend",
            "python",
            "-m",
            "app.core.release_probe",
            "--expected-head",
            release.alembic_head,
        ),
        timeout=config.timeout_seconds,
        capture=True,
    ).strip()
    if output != "ok":
        raise DeploymentError("runtime schema probe failed")


def _current_schema(config: DeployConfig, release: Release, runner: Runner) -> str:
    return runner.run(
        _compose(
            config,
            release,
            "exec",
            "-T",
            "postgres",
            "sh",
            "-ceu",
            'psql --username="$POSTGRES_USER" --dbname="$POSTGRES_DB" --no-psqlrc '
            '--tuples-only --no-align --command="SELECT COALESCE('
            "(SELECT version_num FROM public.alembic_version), '') /* current_schema */\"",
        ),
        timeout=config.timeout_seconds,
        capture=True,
    ).strip()


def _external_probe(config: DeployConfig, runner: Runner) -> None:
    for path in ("/", "/api/health/ready"):
        runner.run(
            [
                "/usr/bin/curl",
                "--fail",
                "--silent",
                "--show-error",
                "--max-time",
                "20",
                f"{config.public_url}{path}",
            ],
            timeout=30,
        )


def _certificate_preflight(config: DeployConfig, runner: Runner) -> None:
    check_seconds = max(config.timeout_seconds, 3600)
    runner.run(
        [
            "/usr/bin/openssl",
            "x509",
            "-checkend",
            str(check_seconds),
            "-noout",
            "-in",
            str(config.tls_certificate),
        ],
        timeout=30,
    )
    hostname = urlsplit(config.public_url).hostname
    assert hostname is not None
    runner.run(
        [
            "/usr/bin/openssl",
            "x509",
            "-checkhost",
            hostname,
            "-noout",
            "-in",
            str(config.tls_certificate),
        ],
        timeout=30,
    )
    certificate_key = runner.run(
        [
            "/usr/bin/openssl",
            "x509",
            "-pubkey",
            "-noout",
            "-in",
            str(config.tls_certificate),
        ],
        timeout=30,
        capture=True,
    ).strip()
    private_key = runner.run(
        [
            "/usr/bin/openssl",
            "pkey",
            "-pubout",
            "-in",
            str(config.tls_private_key),
        ],
        timeout=30,
        capture=True,
    ).strip()
    if not certificate_key or not hmac.compare_digest(certificate_key, private_key):
        raise DeploymentError("TLS private key does not match the certificate")


def _open_verified_active(
    config: DeployConfig,
    active: Release,
    runner: Runner,
) -> None:
    runner.run(
        _compose(
            config,
            active,
            "up",
            "-d",
            "--no-build",
            "--no-deps",
            "backend",
            "gateway",
        ),
        timeout=config.timeout_seconds,
    )
    _probe(config, active, runner)
    _maintenance(config, False, runner)
    try:
        _external_probe(config, runner)
    except DeploymentError:
        _maintenance(config, True, runner)
        raise


def _rollback(
    config: DeployConfig,
    candidate: Release,
    active: Release,
    runner: Runner,
) -> bool:
    if candidate.tested_predecessor is None:
        return False
    _maintenance(config, True, runner)
    schema = _current_schema(config, candidate, runner)
    if schema != candidate.alembic_head:
        return False
    runner.record("rollback application")
    runner.run(
        _compose(
            config,
            active,
            "up",
            "-d",
            "--no-build",
            "--no-deps",
            "backend",
            "gateway",
        ),
        timeout=config.timeout_seconds,
    )
    _probe(
        config,
        Release(**{**active.__dict__, "alembic_head": candidate.alembic_head}),
        runner,
    )
    _maintenance(config, False, runner)
    try:
        _external_probe(config, runner)
    except DeploymentError:
        _maintenance(config, True, runner)
        raise
    recovered = Release(
        version=candidate.version,
        commit=active.commit,
        branch_sequence=candidate.branch_sequence,
        created_at=candidate.created_at,
        backend_image=active.backend_image,
        gateway_image=active.gateway_image,
        postgres_image=candidate.postgres_image,
        alembic_head=candidate.alembic_head,
        operator_files_sha256=candidate.operator_files_sha256,
        tested_predecessor=None,
    )
    try:
        _write_active(config, recovered)
    except (DeploymentError, OSError) as error:
        raise RollbackStateError from error
    return True


def execute_deployment(config: DeployConfig, release: Release, runner: Runner) -> None:
    if (
        len(config.operator_files) != len(REQUIRED_OPERATOR_FILES)
        or {path.name for path in config.operator_files} != REQUIRED_OPERATOR_FILES
    ):
        raise DeploymentError("operator file package is incomplete")
    if _operator_checksum(config.operator_files) != release.operator_files_sha256:
        raise DeploymentError("operator file checksum does not match")
    if shutil.disk_usage(config.state_dir).free < config.minimum_free_bytes:
        raise DeploymentError("insufficient free disk space for deployment")
    _certificate_preflight(config, runner)
    active = _read_active(config)
    bootstrap_marker = config.state_dir / "bootstrap-started"
    if active is None and bootstrap_marker.exists():
        raise DeploymentError(
            "a previous bootstrap was interrupted; operator inspection is required"
        )
    if active and release.commit == active.commit:
        if release != active:
            raise DeploymentError("active commit has different release evidence")
        runner.record("release already active")
        return
    if active and release.branch_sequence <= active.branch_sequence:
        raise DeploymentError("release is older than the active branch sequence")
    if active and release.postgres_image != active.postgres_image:
        raise DeploymentError("PostgreSQL image changes require a separate upgrade")
    if active is None and release.tested_predecessor is not None:
        raise DeploymentError("first installation must not name a predecessor")
    if active is not None:
        expected = release.tested_predecessor
        actual = Predecessor(
            commit=active.commit,
            backend_image=active.backend_image,
            gateway_image=active.gateway_image,
            alembic_head=active.alembic_head,
        )
        if expected != actual:
            raise DeploymentError(
                "tested predecessor does not match the active release"
            )

    runner.run(
        _compose(config, release, "config", "--quiet"),
        timeout=config.timeout_seconds,
    )
    environment = (
        runner.run(
            _compose(
                config,
                release,
                "exec",
                "-T",
                "backend",
                "sh",
                "-ceu",
                'printf %s "$MJL_ENVIRONMENT"',
            ),
            timeout=config.timeout_seconds,
            capture=True,
        ).strip()
        if active
        else config.environment
    )
    if environment != config.environment:
        raise DeploymentError(
            "running environment does not match deployment configuration"
        )
    if active is not None:
        if _current_schema(config, active, runner) != active.alembic_head:
            raise DeploymentError("active database schema does not match release state")
        _probe(config, active, runner)
        _preserve_previous(config, active)

    runner.record("release images")
    pull_services = ["backend", "gateway", "migrate", "database-provision"]
    if active is None:
        pull_services.append("postgres")
    runner.run(
        _compose(config, release, "pull", *pull_services),
        timeout=config.timeout_seconds,
    )

    _maintenance(config, True, runner)
    if active is None:
        bootstrap_marker.write_text(f"{release.commit}\n", encoding="ascii")
        bootstrap_marker.chmod(0o600)
    migration_started = False
    try:
        if active is not None:
            runner.record("drain active backend")
            runner.run(
                _compose(
                    config,
                    active,
                    "stop",
                    "--timeout",
                    str(min(config.timeout_seconds, 60)),
                    "backend",
                ),
                timeout=config.timeout_seconds,
            )
        if active is None:
            runner.record("first installation")
            runner.run(
                _compose(
                    config,
                    release,
                    "up",
                    "-d",
                    "--no-build",
                    "--no-deps",
                    "postgres",
                ),
                timeout=config.timeout_seconds,
            )
            empty = runner.run(
                _compose(
                    config,
                    release,
                    "exec",
                    "-T",
                    "postgres",
                    "sh",
                    "-ceu",
                    'psql --username="$POSTGRES_USER" --dbname="$POSTGRES_DB" '
                    "--no-psqlrc --tuples-only --no-align "
                    '--command="SELECT NOT EXISTS (SELECT 1 FROM pg_catalog.pg_class '
                    "WHERE relnamespace = 'public'::regnamespace AND relkind IN "
                    "('r','p','v','m','S')) /* pg_is_empty */\"",
                ),
                timeout=config.timeout_seconds,
                capture=True,
            ).strip()
            if empty != "true":
                raise DeploymentError("first installation database is not empty")
        else:
            runner.record("pre-deployment backup")
            runner.run(
                [
                    str(config.monitor_command),
                    "--config",
                    str(config.monitor_config),
                    "--status",
                ],
                timeout=config.timeout_seconds,
            )
            runner.run(
                [
                    str(config.backup_command),
                    "--config",
                    str(config.backup_config),
                    "--deployment-verified",
                ],
                timeout=config.timeout_seconds,
            )
        migration_started = True
        runner.record("database migration")
        runner.run(
            _compose(
                config,
                release,
                "--profile",
                "operator",
                "run",
                "--rm",
                "migrate",
                "alembic",
                "upgrade",
                "head",
            ),
            timeout=config.timeout_seconds,
        )
        runner.run(
            _compose(
                config,
                release,
                "--profile",
                "operator",
                "run",
                "--rm",
                "database-provision",
            ),
            timeout=config.timeout_seconds,
        )
        runner.run(
            _compose(
                config,
                release,
                "up",
                "-d",
                "--no-build",
                "--no-deps",
                "backend",
                "gateway",
            ),
            timeout=config.timeout_seconds,
        )
        _probe(config, release, runner)
        if active is None:
            runner.run(
                ["/usr/bin/systemctl", "start", config.backup_service],
                timeout=config.timeout_seconds,
            )
            runner.run(
                [
                    str(config.monitor_command),
                    "--config",
                    str(config.monitor_config),
                    "--status",
                ],
                timeout=config.timeout_seconds,
            )
        _maintenance(config, False, runner)
        runner.record("external HTTPS verification")
        _external_probe(config, runner)
        _write_active(config, release)
        bootstrap_marker.unlink(missing_ok=True)
        runner.record("release active")
    except (DeploymentError, OSError):
        try:
            _maintenance(config, True, runner)
        except (DeploymentError, OSError):
            runner.run(
                _compose(config, release, "stop", "gateway"),
                timeout=config.timeout_seconds,
            )
        if active is not None and not migration_started:
            try:
                _open_verified_active(config, active, runner)
            except (DeploymentError, OSError):
                pass
            raise
        if active is not None:
            try:
                if _rollback(config, release, active, runner):
                    runner.record("rollback healthy")
            except RollbackStateError as rollback_error:
                raise DeploymentError(
                    "candidate failed and rollback could not be fully recorded"
                ) from rollback_error
            except (DeploymentError, OSError) as rollback_error:
                raise DeploymentError(
                    "candidate and rollback failed"
                ) from rollback_error
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--release", required=True, type=Path)
    parser.add_argument("--checksum", required=True, type=Path)
    arguments = parser.parse_args(argv)
    started = time.monotonic()
    release: Release | None = None
    try:
        if os.geteuid() != 0:
            raise ValueError("deployment must run as root")
        config = load_config(arguments.config)
        release = load_release(arguments.release, arguments.checksum)
        print(
            "deployment candidate: "
            f"commit={release.commit} backend={release.backend_image} "
            f"gateway={release.gateway_image}",
            flush=True,
        )
        lock_path = config.state_dir / "deployment.lock"
        with lock_path.open("a+", encoding="utf-8") as lock:
            os.chmod(lock_path, 0o600)
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            execute_deployment(config, release, SystemRunner())
        print(f"deployment outcome: success duration={time.monotonic() - started:.1f}s")
        return 0
    except (BlockingIOError, DeploymentError, ValueError, OSError) as error:
        commit = release.commit if release else "unverified"
        print(
            f"Deployment failed: commit={commit} duration={time.monotonic() - started:.1f}s: {error}",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
