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
: >"$test_root/restore.marker"

config="$test_root/backup.conf"
printf '%s\n' \
  'MJL_VM_COMPOSE_PROJECT=mjl-vm-test' \
  "MJL_VM_COMPOSE_FILE=$test_root/compose.vm.yaml" \
  "MJL_VM_ENV_FILE=$test_root/compose.env" \
  "MJL_VM_BACKUP_DIR=$test_root/backups" \
  'MJL_VM_EXPECTED_ENVIRONMENT=vm-rehearsal' \
  'MJL_VM_BACKUP_RETENTION_DAYS=30' >"$config"
chmod 600 "$config"

backup_name='mjl-vm-rehearsal-20261201T020000Z.dump'
backup_path="$test_root/backups/$backup_name"
printf 'known restored contents' >"$backup_path"
printf '%s  %s\n' "$(sha256sum "$backup_path" | cut -d' ' -f1)" \
  "$backup_name" >"$backup_path.sha256"

PATH="$test_root/bin:$PATH" \
  FAKE_VM_DOCKER_LOG="$test_root/docker.log" \
  FAKE_VM_RESTORE_MARKER="$test_root/restore.marker" \
  "$project_root/scripts/vm-restore.sh" \
  --config "$config" --backup "$backup_name" --target-database mjl_restore_test

[[ "$(<"$test_root/restore.marker")" == 'known restored contents' ]]
grep -q -- 'MJL_RESTORE_TARGET=mjl_restore_test' "$test_root/docker.log"

: >"$test_root/restore.marker"
printf 'damaged' >>"$backup_path"
if PATH="$test_root/bin:$PATH" \
  FAKE_VM_DOCKER_LOG="$test_root/docker.log" \
  FAKE_VM_RESTORE_MARKER="$test_root/restore.marker" \
  "$project_root/scripts/vm-restore.sh" \
  --config "$config" --backup "$backup_name" --target-database mjl_restore_damaged \
  >/dev/null 2>&1; then
  printf 'Damaged backup was accepted.\n' >&2
  exit 1
fi
[[ ! -s "$test_root/restore.marker" ]]

printf 'known restored contents' >"$backup_path"
printf '%s  %s\n' "$(sha256sum "$backup_path" | cut -d' ' -f1)" \
  "$backup_name" >"$backup_path.sha256"
: >"$test_root/restore.marker"
if PATH="$test_root/bin:$PATH" \
  FAKE_VM_DOCKER_LOG="$test_root/docker.log" \
  FAKE_VM_RESTORE_MARKER="$test_root/restore.marker" \
  FAKE_VM_TARGET_RELATIONS=1 \
  "$project_root/scripts/vm-restore.sh" \
  --config "$config" --backup "$backup_name" --target-database mjl_restore_populated \
  >/dev/null 2>&1; then
  printf 'Restore into a populated target was accepted.\n' >&2
  exit 1
fi
[[ ! -s "$test_root/restore.marker" ]]

if PATH="$test_root/bin:$PATH" \
  FAKE_VM_DOCKER_LOG="$test_root/docker.log" \
  FAKE_VM_RESTORE_MARKER="$test_root/restore.marker" \
  "$project_root/scripts/vm-restore.sh" \
  --config "$config" --backup "$backup_name" --target-database mjl_vm_rehearsal \
  >/dev/null 2>&1; then
  printf 'Restore over the source database was accepted.\n' >&2
  exit 1
fi

printf 'vm guarded restore: PASS\n'
