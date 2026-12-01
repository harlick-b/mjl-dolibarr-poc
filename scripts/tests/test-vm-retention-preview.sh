#!/usr/bin/env bash

set -Eeuo pipefail

project_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
test_root="$(mktemp -d)"
trap 'rm -rf -- "$test_root"' EXIT

mkdir -p "$test_root/backups"
chmod 700 "$test_root/backups"
: >"$test_root/compose.env"
chmod 600 "$test_root/compose.env"
: >"$test_root/compose.vm.yaml"
chmod 644 "$test_root/compose.vm.yaml"
config="$test_root/backup.conf"
printf '%s\n' \
  'MJL_VM_COMPOSE_PROJECT=mjl-vm-test' \
  "MJL_VM_COMPOSE_FILE=$test_root/compose.vm.yaml" \
  "MJL_VM_ENV_FILE=$test_root/compose.env" \
  "MJL_VM_BACKUP_DIR=$test_root/backups" \
  'MJL_VM_EXPECTED_ENVIRONMENT=vm-production' \
  'MJL_VM_BACKUP_RETENTION_DAYS=30' >"$config"
chmod 600 "$config"

old_name='mjl-vm-production-20260101T020000Z.dump'
new_name='mjl-vm-production-20261201T020000Z.dump'
for name in "$old_name" "$new_name"; do
  printf '%s' "$name" >"$test_root/backups/$name"
  printf '%s  %s\n' \
    "$(sha256sum "$test_root/backups/$name" | cut -d' ' -f1)" "$name" \
    >"$test_root/backups/$name.sha256"
done
touch -d '40 days ago' \
  "$test_root/backups/$old_name" "$test_root/backups/$old_name.sha256"
touch -d '35 days ago' \
  "$test_root/backups/$new_name" "$test_root/backups/$new_name.sha256"

output="$(
  "$project_root/scripts/vm-backup.sh" \
    --config "$config" --retention-preview
)"

[[ -f "$test_root/backups/$old_name" ]]
[[ -f "$test_root/backups/$new_name" ]]
[[ "$output" == *"Would remove: $old_name"* ]]
[[ "$output" == *"Retention would remove 1 backup"* ]]

printf 'vm retention preview: PASS\n'
