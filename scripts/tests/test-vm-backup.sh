#!/usr/bin/env bash

set -Eeuo pipefail

project_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
test_root="$(mktemp -d)"
trap 'rm -rf -- "$test_root"' EXIT

mkdir -p "$test_root/bin" "$test_root/backups"
chmod 700 "$test_root/backups"
cp "$project_root/scripts/tests/fixtures/fake-vm-docker.sh" "$test_root/bin/docker"
chmod 700 "$test_root/bin/docker"
: >"$test_root/compose.env"
chmod 600 "$test_root/compose.env"
: >"$test_root/compose.vm.yaml"
chmod 644 "$test_root/compose.vm.yaml"
: >"$test_root/docker.log"

config="$test_root/backup.conf"
printf '%s\n' \
  'MJL_VM_COMPOSE_PROJECT=mjl-vm-test' \
  "MJL_VM_COMPOSE_FILE=$test_root/compose.vm.yaml" \
  "MJL_VM_ENV_FILE=$test_root/compose.env" \
  "MJL_VM_BACKUP_DIR=$test_root/backups" \
  'MJL_VM_EXPECTED_ENVIRONMENT=vm-rehearsal' \
  'MJL_VM_BACKUP_RETENTION_DAYS=30' >"$config"
chmod 600 "$config"

old_dump="$test_root/backups/mjl-vm-rehearsal-20260101T020000Z.dump"
printf 'old dump' >"$old_dump"
printf '%s  %s\n' "$(sha256sum "$old_dump" | cut -d' ' -f1)" \
  "$(basename "$old_dump")" >"$old_dump.sha256"
touch -d '40 days ago' "$old_dump" "$old_dump.sha256"

output="$({
  PATH="$test_root/bin:$PATH" \
    FAKE_VM_DOCKER_LOG="$test_root/docker.log" \
    "$project_root/scripts/vm-backup.sh" --config "$config"
} 2>&1)"

mapfile -t backups < <(find "$test_root/backups" -maxdepth 1 -type f -name '*.dump')
[[ ${#backups[@]} -eq 1 ]]
[[ "${backups[0]}" != "$old_dump" ]]
(
  cd "$test_root/backups"
  sha256sum --check --status "$(basename "${backups[0]}").sha256"
)
[[ ! -e "$old_dump" && ! -e "$old_dump.sha256" ]]
[[ "$output" == *"Backup completed"* ]]
[[ "$output" == *"Retention removed 1 backup"* ]]
[[ ! -e "$test_root/backups/.partial" ]]

printf 'vm backup success and retention: PASS\n'
