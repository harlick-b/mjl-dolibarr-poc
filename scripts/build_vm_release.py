#!/usr/bin/python3
"""Build a checksummed VM release descriptor from published image digests."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from vm_deploy import _operator_checksum, _release_from_dict


def _private_atomic_write(path: Path, content: str, *, encoding: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.", dir=path.parent
    )
    temporary = Path(temporary_name)
    try:
        os.fchmod(descriptor, 0o600)
        with os.fdopen(descriptor, "w", encoding=encoding) as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--branch-sequence", required=True, type=int)
    parser.add_argument("--backend-image", required=True)
    parser.add_argument("--gateway-image", required=True)
    parser.add_argument("--postgres-image", required=True)
    parser.add_argument("--alembic-head", required=True)
    parser.add_argument("--operator-file", action="append", required=True, type=Path)
    parser.add_argument("--tested-predecessor", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    arguments = parser.parse_args(argv)

    predecessor = None
    if arguments.tested_predecessor:
        active = _release_from_dict(
            json.loads(arguments.tested_predecessor.read_text(encoding="utf-8"))
        )
        predecessor = {
            "commit": active.commit,
            "backend_image": active.backend_image,
            "gateway_image": active.gateway_image,
            "alembic_head": active.alembic_head,
        }
    payload = {
        "version": 1,
        "commit": arguments.commit,
        "branch_sequence": arguments.branch_sequence,
        "created_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "backend_image": arguments.backend_image,
        "gateway_image": arguments.gateway_image,
        "postgres_image": arguments.postgres_image,
        "alembic_head": arguments.alembic_head,
        "operator_files_sha256": _operator_checksum(tuple(arguments.operator_file)),
        "tested_predecessor": predecessor,
    }
    release = _release_from_dict(payload)
    descriptor = json.dumps(release.to_dict(), indent=2, sort_keys=True) + "\n"
    _private_atomic_write(arguments.output, descriptor, encoding="utf-8")
    checksum = hashlib.sha256(descriptor.encode()).hexdigest()
    _private_atomic_write(
        arguments.output.with_name(f"{arguments.output.name}.sha256"),
        f"{checksum}  {arguments.output.name}\n",
        encoding="ascii",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
