from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).parents[1] / "vm_deploy.py"
SPEC = importlib.util.spec_from_file_location("vm_deploy", SCRIPT)
assert SPEC and SPEC.loader
vm_deploy = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = vm_deploy
SPEC.loader.exec_module(vm_deploy)


POSTGRES = "postgres:17-alpine@sha256:" + "a" * 64
BACKEND = "ghcr.io/example/mjl-backend@sha256:" + "b" * 64
GATEWAY = "ghcr.io/example/mjl-gateway@sha256:" + "c" * 64


class FakeRunner:
    def __init__(
        self,
        *,
        empty: bool = False,
        active_schema: str = "0042_zero_spending_closure",
        schema_results: list[str] | None = None,
    ):
        self.empty = empty
        self.active_schema = active_schema
        self.schema_results = list(schema_results or [])
        self.commands: list[tuple[str, ...]] = []
        self.fail_on: str | None = None
        self.fail_once = False

    def record(self, stage: str):
        self.commands.append(("stage", stage))

    def run(self, command, *, timeout, capture=False):
        command = tuple(str(part) for part in command)
        self.commands.append(command)
        joined = " ".join(command)
        if self.fail_on and self.fail_on in joined:
            if self.fail_once:
                self.fail_on = None
            raise vm_deploy.DeploymentError(f"forced failure: {self.fail_on}")
        if "pg_is_empty" in joined:
            return "true\n" if self.empty else "false\n"
        if "current_schema" in joined:
            schema = (
                self.schema_results.pop(0)
                if self.schema_results
                else self.active_schema
            )
            return f"{schema}\n"
        if "/usr/bin/openssl x509 -pubkey" in joined:
            return "test public key\n"
        if "/usr/bin/openssl pkey -pubout" in joined:
            return "test public key\n"
        if "app.core.release_probe" in joined:
            return "ok\n"
        if 'printf %s "$MJL_ENVIRONMENT"' in joined:
            return "vm-production\n"
        return ""


class VmDeployTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.compose = self.private_file("compose.vm.yaml", "services: {}\n", 0o600)
        self.env = self.private_file("production.env", "SECRET=value\n", 0o600)
        self.backup_config = self.private_file("backup.conf", "private\n", 0o600)
        self.monitor_config = self.private_file("monitor.conf", "private\n", 0o600)
        self.state = self.private_dir("state")
        self.maintenance = self.private_dir("maintenance")
        self.maintenance.chmod(0o755)
        self.backup_command = self.private_file("vm-backup.sh", "#!/bin/sh\n", 0o700)
        self.monitor_command = self.private_file(
            "vm-backup-monitor.py", "#!/usr/bin/python3\n", 0o700
        )
        self.deploy_command = self.private_file(
            "vm_deploy.py", SCRIPT.read_text(encoding="utf-8"), 0o700
        )
        script_path = mock.patch.object(vm_deploy, "__file__", str(self.deploy_command))
        script_path.start()
        self.addCleanup(script_path.stop)
        self.provision = self.private_file(
            "provision-runtime-role.sql", "-- provision\n", 0o600
        )
        self.certificate = self.private_file("fullchain.pem", "certificate\n", 0o600)
        self.private_key = self.private_file("privkey.pem", "key\n", 0o600)
        self.env.write_text(
            "SECRET=value\n"
            f"MJL_TLS_CERTIFICATE={self.certificate}\n"
            f"MJL_TLS_PRIVATE_KEY={self.private_key}\n"
            f"MJL_VM_PROVISION_SQL={self.provision}\n",
            encoding="utf-8",
        )
        self.operator_files = (
            self.compose,
            self.deploy_command,
            self.backup_command,
            self.monitor_command,
            self.provision,
        )
        self.config = vm_deploy.DeployConfig(
            environment="vm-production",
            compose_project="mjl-production",
            compose_file=self.compose,
            env_file=self.env,
            backup_command=self.backup_command,
            backup_config=self.backup_config,
            monitor_command=self.monitor_command,
            monitor_config=self.monitor_config,
            state_dir=self.state,
            maintenance_dir=self.maintenance,
            public_url="https://mjl.example.test",
            timeout_seconds=300,
            tls_certificate=self.certificate,
            tls_private_key=self.private_key,
            minimum_free_bytes=1,
            operator_files=self.operator_files,
        )

    def tearDown(self):
        self.temp.cleanup()

    def private_file(self, name: str, content: str, mode: int) -> Path:
        path = self.root / name
        path.write_text(content, encoding="utf-8")
        path.chmod(mode)
        return path

    def private_dir(self, name: str) -> Path:
        path = self.root / name
        path.mkdir(mode=0o700)
        return path

    def release(self, *, predecessor=None, commit="1" * 40, branch_sequence=1):
        return vm_deploy.Release(
            version=1,
            commit=commit,
            branch_sequence=branch_sequence,
            created_at="2026-12-02T10:00:00Z",
            backend_image=BACKEND,
            gateway_image=GATEWAY,
            postgres_image=POSTGRES,
            alembic_head="0042_zero_spending_closure",
            operator_files_sha256=vm_deploy._operator_checksum(self.operator_files),
            tested_predecessor=predecessor,
        )

    def test_release_file_requires_matching_checksum_and_immutable_images(self):
        payload = {
            "version": 1,
            "commit": "1" * 40,
            "branch_sequence": 1,
            "created_at": "2026-12-02T10:00:00Z",
            "backend_image": BACKEND,
            "gateway_image": GATEWAY,
            "postgres_image": POSTGRES,
            "alembic_head": "0042_zero_spending_closure",
            "operator_files_sha256": "d" * 64,
            "tested_predecessor": None,
        }
        release_path = self.private_file(
            "release.json", json.dumps(payload) + "\n", 0o600
        )
        checksum = hashlib.sha256(release_path.read_bytes()).hexdigest()
        checksum_path = self.private_file(
            "release.json.sha256", f"{checksum}  release.json\n", 0o600
        )
        self.assertEqual(
            vm_deploy.load_release(release_path, checksum_path).backend_image,
            BACKEND,
        )
        payload["backend_image"] = "ghcr.io/example/mjl-backend:latest"
        release_path.write_text(json.dumps(payload), encoding="utf-8")
        bad_checksum = hashlib.sha256(release_path.read_bytes()).hexdigest()
        checksum_path.write_text(f"{bad_checksum}  release.json\n", encoding="ascii")
        with self.assertRaisesRegex(ValueError, "immutable digest"):
            vm_deploy.load_release(release_path, checksum_path)

    def test_release_builder_records_images_sequence_and_operator_checksum(self):
        operator = self.private_file("compose.vm.yaml", "services: {}\n", 0o600)
        output = self.root / "release.json"
        subprocess.run(
            [
                "python3",
                str(SCRIPT.with_name("build_vm_release.py")),
                "--commit",
                "1" * 40,
                "--branch-sequence",
                "42",
                "--backend-image",
                BACKEND,
                "--gateway-image",
                GATEWAY,
                "--postgres-image",
                POSTGRES,
                "--alembic-head",
                "0042_zero_spending_closure",
                "--operator-file",
                str(operator),
                "--output",
                str(output),
            ],
            check=True,
        )
        checksum_path = output.with_name("release.json.sha256")
        self.assertEqual(output.stat().st_mode & 0o777, 0o600)
        self.assertEqual(checksum_path.stat().st_mode & 0o777, 0o600)
        release = vm_deploy.load_release(output, checksum_path)
        self.assertEqual(release.branch_sequence, 42)
        self.assertEqual(release.postgres_image, POSTGRES)
        self.assertIsNone(release.tested_predecessor)

    def test_first_install_opens_only_after_backup_and_monitor_are_healthy(self):
        runner = FakeRunner(empty=True)
        vm_deploy.execute_deployment(self.config, self.release(), runner)
        commands = [" ".join(command) for command in runner.commands]
        self.assertLess(
            next(
                i for i, command in enumerate(commands) if "systemctl start" in command
            ),
            next(
                i
                for i, command in enumerate(commands)
                if "maintenance disable" in command
            ),
        )
        self.assertLess(
            next(
                i
                for i, command in enumerate(commands)
                if "vm-backup-monitor.py" in command
            ),
            next(
                i
                for i, command in enumerate(commands)
                if "maintenance disable" in command
            ),
        )
        self.assertTrue((self.state / "active-release.json").is_file())

    def test_failed_first_install_external_probe_stays_in_maintenance(self):
        runner = FakeRunner(empty=True)
        runner.fail_on = "/usr/bin/curl"
        with self.assertRaises(vm_deploy.DeploymentError):
            vm_deploy.execute_deployment(self.config, self.release(), runner)
        self.assertTrue((self.maintenance / "enabled").is_file())
        self.assertFalse((self.state / "active-release.json").exists())

    def test_upgrade_preserves_one_verified_previous_release(self):
        active = self.release(commit="0" * 40)
        vm_deploy.execute_deployment(self.config, active, FakeRunner(empty=True))
        predecessor = vm_deploy.Predecessor(
            commit=active.commit,
            backend_image=active.backend_image,
            gateway_image=active.gateway_image,
            alembic_head=active.alembic_head,
        )
        runner = FakeRunner()
        runner.fail_on = "alembic upgrade"

        with self.assertRaises(vm_deploy.DeploymentError):
            vm_deploy.execute_deployment(
                self.config,
                self.release(
                    commit="2" * 40,
                    branch_sequence=2,
                    predecessor=predecessor,
                ),
                runner,
            )

        previous = self.state / "previous-release"
        previous_release = vm_deploy._release_from_dict(
            json.loads((previous / "release.json").read_text(encoding="utf-8"))
        )
        previous_files = tuple((previous / "operator").iterdir())
        self.assertEqual(previous_release, active)
        self.assertEqual(
            vm_deploy._operator_checksum(previous_files),
            active.operator_files_sha256,
        )

    def test_missing_recovery_snapshot_stops_before_production_is_interrupted(self):
        active = self.release(commit="0" * 40)
        (self.state / "active-release.json").write_text(
            json.dumps(active.to_dict()), encoding="utf-8"
        )
        candidate = self.release(
            commit="2" * 40,
            branch_sequence=2,
            predecessor=vm_deploy.Predecessor(
                commit=active.commit,
                backend_image=active.backend_image,
                gateway_image=active.gateway_image,
                alembic_head=active.alembic_head,
            ),
        )
        runner = FakeRunner()

        with self.assertRaisesRegex(vm_deploy.DeploymentError, "snapshot is missing"):
            vm_deploy.execute_deployment(self.config, candidate, runner)

        commands = [" ".join(command) for command in runner.commands]
        self.assertFalse((self.maintenance / "enabled").exists())
        self.assertFalse(any("stop --timeout" in command for command in commands))
        self.assertFalse(any("vm-backup.sh" in command for command in commands))

    def test_image_pull_failure_leaves_production_running(self):
        active = self.release(commit="0" * 40)
        vm_deploy._write_active(self.config, active)
        candidate = self.release(
            commit="2" * 40,
            branch_sequence=2,
            predecessor=vm_deploy.Predecessor(
                commit=active.commit,
                backend_image=active.backend_image,
                gateway_image=active.gateway_image,
                alembic_head=active.alembic_head,
            ),
        )
        runner = FakeRunner()
        runner.fail_on = " pull "

        with self.assertRaises(vm_deploy.DeploymentError):
            vm_deploy.execute_deployment(self.config, candidate, runner)

        commands = [" ".join(command) for command in runner.commands]
        self.assertFalse((self.maintenance / "enabled").exists())
        self.assertFalse(any("stop --timeout" in command for command in commands))

    def test_failed_active_state_write_stays_in_maintenance(self):
        runner = FakeRunner(empty=True)
        with (
            mock.patch.object(
                vm_deploy, "_write_active", side_effect=OSError("disk failure")
            ),
            self.assertRaises(OSError),
        ):
            vm_deploy.execute_deployment(self.config, self.release(), runner)
        self.assertTrue((self.maintenance / "enabled").is_file())
        self.assertFalse((self.state / "active-release.json").exists())

    def test_active_schema_drift_is_rejected_before_backup_or_migration(self):
        active = self.release(commit="0" * 40)
        vm_deploy._write_active(self.config, active)
        candidate = self.release(
            commit="2" * 40,
            branch_sequence=2,
            predecessor=vm_deploy.Predecessor(
                commit=active.commit,
                backend_image=active.backend_image,
                gateway_image=active.gateway_image,
                alembic_head=active.alembic_head,
            ),
        )
        runner = FakeRunner(active_schema="0041_old")
        with self.assertRaisesRegex(vm_deploy.DeploymentError, "schema does not match"):
            vm_deploy.execute_deployment(self.config, candidate, runner)
        commands = [" ".join(command) for command in runner.commands]
        self.assertFalse(any("vm-backup.sh" in command for command in commands))
        self.assertFalse(any("alembic upgrade" in command for command in commands))

    def test_operator_package_cannot_be_omitted(self):
        config = vm_deploy.DeployConfig(
            **{**self.config.__dict__, "operator_files": ()}
        )
        with self.assertRaisesRegex(vm_deploy.DeploymentError, "package is incomplete"):
            vm_deploy.execute_deployment(config, self.release(), FakeRunner(empty=True))

    def test_preflight_rejects_insufficient_disk_before_commands(self):
        runner = FakeRunner(empty=True)
        config = vm_deploy.DeployConfig(
            **{**self.config.__dict__, "minimum_free_bytes": 2_147_483_648}
        )
        with (
            mock.patch.object(
                vm_deploy.shutil,
                "disk_usage",
                return_value=mock.Mock(free=1_073_741_824),
            ),
            self.assertRaisesRegex(vm_deploy.DeploymentError, "disk space"),
        ):
            vm_deploy.execute_deployment(config, self.release(), runner)
        self.assertEqual(runner.commands, [])

    def test_certificate_preflight_rejects_expiry_hostname_and_key_mismatch(self):
        class InvalidCertificateRunner(FakeRunner):
            def __init__(self, failure: str):
                super().__init__(empty=True)
                self.failure = failure

            def run(self, command, *, timeout, capture=False):
                joined = " ".join(str(part) for part in command)
                if self.failure == "expiry" and "x509 -checkend" in joined:
                    raise vm_deploy.DeploymentError("expired certificate")
                if self.failure == "hostname" and "x509 -checkhost" in joined:
                    raise vm_deploy.DeploymentError("wrong hostname")
                if self.failure == "key" and "pkey -pubout" in joined:
                    self.commands.append(tuple(str(part) for part in command))
                    return "different public key\n"
                return super().run(command, timeout=timeout, capture=capture)

        for failure in ("expiry", "hostname", "key"):
            with self.subTest(failure=failure):
                runner = InvalidCertificateRunner(failure)
                with self.assertRaises(vm_deploy.DeploymentError):
                    vm_deploy.execute_deployment(self.config, self.release(), runner)
                self.assertFalse((self.maintenance / "enabled").exists())
                self.assertFalse(
                    any("alembic upgrade" in " ".join(c) for c in runner.commands)
                )

    def test_config_requires_certificates_and_complete_operator_package(self):
        config_path = self.private_file(
            "vm-deploy.conf",
            "\n".join(
                [
                    "[deployment]",
                    "environment = vm-production",
                    "compose_project = mjl-production",
                    f"compose_file = {self.compose}",
                    f"env_file = {self.env}",
                    f"backup_command = {self.backup_command}",
                    f"backup_config = {self.backup_config}",
                    "backup_service = mjl-vm-backup.service",
                    f"monitor_command = {self.monitor_command}",
                    f"monitor_config = {self.monitor_config}",
                    f"state_dir = {self.state}",
                    f"maintenance_dir = {self.maintenance}",
                    "public_url = https://mjl.example.test",
                    "timeout_seconds = 300",
                    f"tls_certificate = {self.certificate}",
                    f"tls_private_key = {self.private_key}",
                    "minimum_free_bytes = 1073741824",
                    "operator_files =",
                    *[f"    {path}" for path in self.operator_files],
                    "",
                ]
            ),
            0o600,
        )
        loaded = vm_deploy.load_config(config_path)
        self.assertEqual(loaded.tls_private_key, self.private_key)
        other_compose = self.private_file("other-compose.yaml", "services: {}\n", 0o600)
        original_config = config_path.read_text(encoding="utf-8")
        config_path.write_text(
            original_config.replace(
                f"compose_file = {self.compose}", f"compose_file = {other_compose}"
            ),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(ValueError, "files used by deployment"):
            vm_deploy.load_config(config_path)
        config_path.write_text(
            original_config.replace(f"    {self.provision}\n", ""),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(ValueError, "complete deployment package"):
            vm_deploy.load_config(config_path)

    def test_existing_install_refuses_compatibility_evidence_for_other_baseline(self):
        active = self.release()
        (self.state / "active-release.json").write_text(
            json.dumps(active.to_dict()), encoding="utf-8"
        )
        candidate = self.release(
            commit="3" * 40,
            branch_sequence=2,
            predecessor=vm_deploy.Predecessor(
                commit="2" * 40,
                backend_image=BACKEND,
                gateway_image=GATEWAY,
                alembic_head="0041_old",
            ),
        )
        runner = FakeRunner(active_schema="0041_old")
        with self.assertRaisesRegex(vm_deploy.DeploymentError, "tested predecessor"):
            vm_deploy.execute_deployment(self.config, candidate, runner)
        self.assertFalse(any("alembic upgrade" in " ".join(c) for c in runner.commands))

    def test_same_commit_is_a_noop_only_for_identical_release_evidence(self):
        active = self.release()
        vm_deploy._write_active(self.config, active)
        runner = FakeRunner(active_schema="0041_old")
        vm_deploy.execute_deployment(self.config, active, runner)
        self.assertIn(("stage", "release already active"), runner.commands)

        changed = self.release(branch_sequence=2)
        with self.assertRaisesRegex(
            vm_deploy.DeploymentError, "different release evidence"
        ):
            vm_deploy.execute_deployment(self.config, changed, FakeRunner())

    def test_failed_upgrade_keeps_maintenance_enabled(self):
        predecessor = vm_deploy.Predecessor(
            commit="0" * 40,
            backend_image=BACKEND,
            gateway_image=GATEWAY,
            alembic_head="0041_old",
        )
        active = self.release()
        active = vm_deploy.Release(
            **{
                **active.__dict__,
                "commit": predecessor.commit,
                "alembic_head": predecessor.alembic_head,
            }
        )
        vm_deploy._write_active(self.config, active)
        runner = FakeRunner(active_schema="0041_old")
        runner.fail_on = "alembic upgrade"
        with self.assertRaises(vm_deploy.DeploymentError):
            vm_deploy.execute_deployment(
                self.config,
                self.release(predecessor=predecessor, branch_sequence=2),
                runner,
            )
        self.assertTrue((self.maintenance / "enabled").exists())
        commands = [" ".join(command) for command in runner.commands]
        drain = next(
            i for i, command in enumerate(commands) if "stop --timeout" in command
        )
        backup = next(
            i for i, command in enumerate(commands) if "vm-backup.sh" in command
        )
        migration = next(
            i for i, command in enumerate(commands) if "alembic upgrade" in command
        )
        self.assertLess(drain, backup)
        self.assertLess(backup, migration)

    def test_pre_migration_failure_keeps_maintenance_when_active_app_is_unhealthy(self):
        predecessor = self.release(commit="0" * 40)
        vm_deploy._write_active(self.config, predecessor)

        class BackupAndProbeFailure(FakeRunner):
            probe_count = 0

            def run(self, command, *, timeout, capture=False):
                joined = " ".join(str(part) for part in command)
                if "app.core.release_probe" in joined:
                    self.probe_count += 1
                if "vm-backup.sh" in joined or (
                    "app.core.release_probe" in joined and self.probe_count > 1
                ):
                    self.commands.append(tuple(str(part) for part in command))
                    raise vm_deploy.DeploymentError("forced verification failure")
                return super().run(command, timeout=timeout, capture=capture)

        runner = BackupAndProbeFailure()
        candidate = self.release(
            commit="2" * 40,
            branch_sequence=2,
            predecessor=vm_deploy.Predecessor(
                commit=predecessor.commit,
                backend_image=predecessor.backend_image,
                gateway_image=predecessor.gateway_image,
                alembic_head=predecessor.alembic_head,
            ),
        )
        with self.assertRaises(vm_deploy.DeploymentError):
            vm_deploy.execute_deployment(self.config, candidate, runner)
        self.assertTrue((self.maintenance / "enabled").exists())
        self.assertTrue(
            any("app.core.release_probe" in " ".join(c) for c in runner.commands)
        )

    def test_interrupted_first_install_requires_operator_inspection(self):
        runner = FakeRunner(empty=True)
        runner.fail_on = "app.core.release_probe"
        with self.assertRaises(vm_deploy.DeploymentError):
            vm_deploy.execute_deployment(self.config, self.release(), runner)
        with self.assertRaisesRegex(
            vm_deploy.DeploymentError, "bootstrap was interrupted"
        ):
            vm_deploy.execute_deployment(
                self.config,
                self.release(commit="2" * 40, branch_sequence=2),
                FakeRunner(empty=True),
            )

    def test_failed_candidate_restores_the_compatible_predecessor(self):
        predecessor = vm_deploy.Predecessor(
            commit="0" * 40,
            backend_image=BACKEND,
            gateway_image=GATEWAY,
            alembic_head="0041_old",
        )
        active = self.release(commit=predecessor.commit)
        active = vm_deploy.Release(
            **{**active.__dict__, "alembic_head": predecessor.alembic_head}
        )
        vm_deploy._write_active(self.config, active)

        class CandidateProbeFailure(FakeRunner):
            probe_count = 0

            def run(self, command, *, timeout, capture=False):
                joined = " ".join(str(part) for part in command)
                if "app.core.release_probe" in joined:
                    self.probe_count += 1
                    if self.probe_count == 2:
                        self.commands.append(tuple(str(part) for part in command))
                        raise vm_deploy.DeploymentError("forced candidate failure")
                return super().run(command, timeout=timeout, capture=capture)

        runner = CandidateProbeFailure(
            schema_results=["0041_old", "0042_zero_spending_closure"]
        )
        with self.assertRaises(vm_deploy.DeploymentError):
            vm_deploy.execute_deployment(
                self.config,
                self.release(predecessor=predecessor, branch_sequence=2),
                runner,
            )
        self.assertFalse((self.maintenance / "enabled").exists())
        self.assertTrue(
            any(
                "rollback application" in " ".join(command)
                for command in runner.commands
            )
        )
        recovered = vm_deploy._read_active(self.config)
        self.assertIsNotNone(recovered)
        self.assertEqual(recovered.commit, active.commit)
        self.assertEqual(recovered.backend_image, active.backend_image)
        self.assertEqual(recovered.gateway_image, active.gateway_image)
        self.assertEqual(recovered.alembic_head, "0042_zero_spending_closure")
        self.assertEqual(recovered.branch_sequence, 2)

        next_release = self.release(
            commit="3" * 40,
            branch_sequence=3,
            predecessor=vm_deploy.Predecessor(
                commit=recovered.commit,
                backend_image=recovered.backend_image,
                gateway_image=recovered.gateway_image,
                alembic_head=recovered.alembic_head,
            ),
        )
        vm_deploy.execute_deployment(self.config, next_release, FakeRunner())
        self.assertEqual(vm_deploy._read_active(self.config), next_release)

    def test_rollback_state_failure_keeps_working_app_open_and_reports_recovery(self):
        predecessor = vm_deploy.Predecessor(
            commit="0" * 40,
            backend_image=BACKEND,
            gateway_image=GATEWAY,
            alembic_head="0041_old",
        )
        active = vm_deploy.Release(
            **{
                **self.release(commit=predecessor.commit).__dict__,
                "alembic_head": predecessor.alembic_head,
            }
        )
        vm_deploy._write_active(self.config, active)

        class CandidateProbeFailure(FakeRunner):
            probe_count = 0

            def run(self, command, *, timeout, capture=False):
                joined = " ".join(str(part) for part in command)
                if "app.core.release_probe" in joined:
                    self.probe_count += 1
                    if self.probe_count == 2:
                        self.commands.append(tuple(str(part) for part in command))
                        raise vm_deploy.DeploymentError("forced candidate failure")
                return super().run(command, timeout=timeout, capture=capture)

        runner = CandidateProbeFailure(
            schema_results=["0041_old", "0042_zero_spending_closure"]
        )
        with (
            mock.patch.object(
                vm_deploy, "_write_active", side_effect=OSError("disk failure")
            ),
            self.assertRaisesRegex(
                vm_deploy.DeploymentError, "rollback could not be fully recorded"
            ),
        ):
            vm_deploy.execute_deployment(
                self.config,
                self.release(predecessor=predecessor, branch_sequence=2),
                runner,
            )

        self.assertFalse((self.maintenance / "enabled").exists())
        self.assertEqual(vm_deploy._read_active(self.config), active)

        next_release = self.release(
            commit="3" * 40,
            branch_sequence=3,
            predecessor=predecessor,
        )
        with self.assertRaisesRegex(vm_deploy.DeploymentError, "schema does not match"):
            vm_deploy.execute_deployment(self.config, next_release, FakeRunner())
        self.assertFalse((self.maintenance / "enabled").exists())

    def test_rollback_health_failure_reports_that_both_releases_failed(self):
        predecessor = vm_deploy.Predecessor(
            commit="0" * 40,
            backend_image=BACKEND,
            gateway_image=GATEWAY,
            alembic_head="0041_old",
        )
        active = vm_deploy.Release(
            **{
                **self.release(commit=predecessor.commit).__dict__,
                "alembic_head": predecessor.alembic_head,
            }
        )
        vm_deploy._write_active(self.config, active)

        class CandidateAndRollbackProbeFailure(FakeRunner):
            probe_count = 0

            def run(self, command, *, timeout, capture=False):
                joined = " ".join(str(part) for part in command)
                if "app.core.release_probe" in joined:
                    self.probe_count += 1
                    if self.probe_count >= 2:
                        self.commands.append(tuple(str(part) for part in command))
                        raise vm_deploy.DeploymentError("forced probe failure")
                return super().run(command, timeout=timeout, capture=capture)

        runner = CandidateAndRollbackProbeFailure(
            schema_results=["0041_old", "0042_zero_spending_closure"]
        )
        with self.assertRaisesRegex(
            vm_deploy.DeploymentError, "candidate and rollback failed"
        ):
            vm_deploy.execute_deployment(
                self.config,
                self.release(predecessor=predecessor, branch_sequence=2),
                runner,
            )
        self.assertTrue((self.maintenance / "enabled").exists())


if __name__ == "__main__":
    unittest.main()
