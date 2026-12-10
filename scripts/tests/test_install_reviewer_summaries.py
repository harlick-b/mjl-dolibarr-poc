"""Installer checks use disposable files and a fake system-command boundary."""

import importlib.util
import subprocess
from pathlib import Path

import pytest


@pytest.fixture
def installer():
    path = Path(__file__).parents[1] / "install_reviewer_summaries.py"
    spec = importlib.util.spec_from_file_location("summary_installer", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def config(tmp_path):
    compose = tmp_path / "compose.vm.yaml"
    env = tmp_path / "production.env"
    compose.write_text("services: {}\n")
    env.write_text("")
    path = tmp_path / "vm-deploy.conf"
    path.write_text(
        f"[deployment]\nenvironment = vm-production\ncompose_project = existing-production\ncompose_file = {compose}\nenv_file = {env}\n"
    )
    path.chmod(0o600)
    return path


def test_installs_using_existing_project_without_direct_dispatch(
    installer, config, tmp_path, monkeypatch
):
    commands = []
    monkeypatch.setattr(
        installer.subprocess, "run", lambda command, **kwargs: commands.append(command)
    )
    destination = tmp_path / "units"
    installer.install(config, destination)
    service = (destination / "mjl-reviewer-summaries.service").read_text()
    assert "existing-production" in service
    assert str(config.parent / "production.env") in service
    assert "EnvironmentFile=" not in service
    assert "WorkingDirectory=/opt/mjl" not in service
    assert commands[0][-2:] == ["-c", "import app.tasks.reviewer_summaries"]
    assert commands[-1] == [
        "/usr/bin/systemctl",
        "enable",
        "--now",
        "mjl-reviewer-summaries.timer",
    ]
    assert not any(
        "mjl-reviewer-summaries.service" in command and "start" in command
        for command in commands
    )
    installer.install(config, destination)
    assert (destination / "mjl-reviewer-summaries.service").read_text() == service


def test_failed_backend_check_leaves_existing_timer_untouched(
    installer, config, tmp_path, monkeypatch
):
    def fail(command, **kwargs):
        raise subprocess.CalledProcessError(1, command)

    monkeypatch.setattr(installer.subprocess, "run", fail)
    destination = tmp_path / "units"
    destination.mkdir()
    service = destination / "mjl-reviewer-summaries.service"
    service.write_text("existing service")
    with pytest.raises(subprocess.CalledProcessError):
        installer.install(config, destination)
    assert service.read_text() == "existing service"


def test_rejects_shared_configuration_before_any_commands(
    installer, config, tmp_path, monkeypatch
):
    config.chmod(0o644)
    commands = []
    monkeypatch.setattr(
        installer.subprocess, "run", lambda command, **kwargs: commands.append(command)
    )
    with pytest.raises(ValueError, match="private"):
        installer.install(config, tmp_path / "units")
    assert commands == []
