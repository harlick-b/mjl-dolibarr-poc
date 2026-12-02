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

old_name='mjl-vm-rehearsal-20260101T020000Z.dump'
printf 'previous successful backup' >"$test_root/backups/$old_name"
printf '%s  %s\n' \
  "$(sha256sum "$test_root/backups/$old_name" | cut -d' ' -f1)" "$old_name" \
  >"$test_root/backups/$old_name.sha256"
touch -d '40 days ago' \
  "$test_root/backups/$old_name" "$test_root/backups/$old_name.sha256"

if PATH="$test_root/bin:$PATH" \
  FAKE_VM_DOCKER_LOG="$test_root/docker.log" FAKE_VM_DUMP_FAIL=1 \
  "$project_root/scripts/vm-backup.sh" --config "$config" >/dev/null 2>&1; then
  printf 'Failed pg_dump was reported as successful.\n' >&2
  exit 1
fi

[[ -f "$test_root/backups/$old_name" ]]
[[ -f "$test_root/backups/$old_name.sha256" ]]
[[ -z "$(find "$test_root/backups" -maxdepth 1 -name '.partial-*' -print -quit)" ]]
[[ "$(find "$test_root/backups" -maxdepth 1 -name '*.dump' | wc -l)" -eq 1 ]]

: >"$test_root/docker.log"
if PATH="$test_root/bin:$PATH" \
  FAKE_VM_DOCKER_LOG="$test_root/docker.log" \
  FAKE_VM_ENVIRONMENT=vm-production \
  "$project_root/scripts/vm-backup.sh" --config "$config" >/dev/null 2>&1; then
  printf 'A different running VM environment was accepted.\n' >&2
  exit 1
fi
! grep -q 'pg_dump' "$test_root/docker.log"

# vm_deploy already verifies the live environment before it stops the backend to
# drain requests. Its backup mode must therefore work while backend is stopped.
: >"$test_root/docker.log"
PATH="$test_root/bin:$PATH" \
  FAKE_VM_DOCKER_LOG="$test_root/docker.log" \
  "$project_root/scripts/vm-backup.sh" --config "$config" \
  --deployment-verified >/dev/null
! grep -q 'exec -T backend' "$test_root/docker.log"
grep -q 'pg_dump' "$test_root/docker.log"

mkdir -p "$test_root/path-check/child"
chmod 750 "$test_root"
path_check_mode="$(stat -c '%a' "$test_root")"
sed -i "s#^MJL_VM_BACKUP_DIR=.*#MJL_VM_BACKUP_DIR=$test_root/path-check/child/../..#" "$config"
if PATH="$test_root/bin:$PATH" \
  FAKE_VM_DOCKER_LOG="$test_root/docker.log" \
  "$project_root/scripts/vm-backup.sh" --config "$config" >/dev/null 2>&1; then
  printf 'A noncanonical backup directory was accepted.\n' >&2
  exit 1
fi
[[ "$(stat -c '%a' "$test_root")" == "$path_check_mode" ]]
[[ ! -e "$test_root/.operations.lock" ]]

printf 'vm failed backup preserves prior recovery point: PASS\n'
