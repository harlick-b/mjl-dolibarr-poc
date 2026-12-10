"""Install the weekday timer using the VM's existing deployment configuration."""

import argparse
import configparser
import os
import re
import subprocess
from pathlib import Path

UNITS = Path(__file__).resolve().parents[1] / "deploy/vm/systemd"
SERVICE = "mjl-reviewer-summaries.service"
TIMER = "mjl-reviewer-summaries.timer"


def compose_command(config_file: Path) -> list[str]:
    info = config_file.stat()
    if config_file.is_symlink() or info.st_uid != os.geteuid() or info.st_mode & 0o077:
        raise ValueError("Deployment configuration must be caller-owned and private.")
    config = configparser.ConfigParser(interpolation=None)
    config.read_string(config_file.read_text())
    section = config["deployment"]
    if section["environment"] != "vm-production":
        raise ValueError("A production VM deployment configuration is required.")
    project = section["compose_project"]
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", project):
        raise ValueError("Invalid Compose project name.")
    paths = [Path(section[key]) for key in ("compose_file", "env_file")]
    if any(not path.is_absolute() or not path.is_file() for path in paths):
        raise ValueError(
            "Deployment Compose and environment files must already exist at absolute paths."
        )
    return [
        "/usr/bin/docker",
        "compose",
        "--project-name",
        project,
        "--env-file",
        str(paths[1]),
        "-f",
        str(paths[0]),
        "exec",
        "-T",
        "backend",
        "python",
    ]


def unit_argument(value: str) -> str:
    if any(ord(character) < 32 for character in value):
        raise ValueError("Control characters are not allowed in deployment paths.")
    return (
        '"'
        + value.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("%", "%%")
        .replace("$", "$$")
        + '"'
    )


def install(config_file: Path, destination: Path = Path("/etc/systemd/system")) -> None:
    command = compose_command(config_file)
    service = (
        (UNITS / SERVICE)
        .read_text()
        .replace(
            "@SUMMARY_COMMAND@",
            " ".join(
                unit_argument(part)
                for part in command + ["-m", "app.tasks.reviewer_summaries"]
            ),
        )
    )
    timer = (UNITS / TIMER).read_text()
    # Check the existing backend, without dispatching or starting another container.
    subprocess.run(
        command + ["-c", "import app.tasks.reviewer_summaries"],
        check=True,
        timeout=60,
        capture_output=True,
    )
    destination.mkdir(parents=True, exist_ok=True)
    (destination / SERVICE).write_text(service)
    (destination / SERVICE).chmod(0o644)
    (destination / TIMER).write_text(timer)
    (destination / TIMER).chmod(0o644)
    subprocess.run(["/usr/bin/systemctl", "daemon-reload"], check=True, timeout=60)
    subprocess.run(
        ["/usr/bin/systemctl", "enable", "--now", TIMER], check=True, timeout=60
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("/etc/mjl/vm-deploy.conf"))
    args = parser.parse_args()
    if os.geteuid() != 0:
        parser.exit(1, "Run this installer with sudo on the production VM.\n")
    try:
        install(args.config)
    except (
        OSError,
        ValueError,
        KeyError,
        configparser.Error,
        subprocess.SubprocessError,
    ):
        parser.exit(
            1,
            "Timer installation failed. Check the deployment configuration, running backend and systemd status.\n",
        )
    print("Reviewer summaries enabled for weekdays at 08:00 Africa/Porto-Novo.")


if __name__ == "__main__":
    main()
