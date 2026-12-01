#!/usr/bin/env bash

set -Eeuo pipefail

project_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
service="$project_root/deploy/vm/systemd/mjl-vm-backup.service"
timer="$project_root/deploy/vm/systemd/mjl-vm-backup.timer"
config="$project_root/deploy/vm/vm-backup.conf.example"

[[ -f "$service" && -f "$timer" && -f "$config" ]]
grep -q '^ExecStart=/usr/local/libexec/mjl/vm-backup.sh --config /etc/mjl/vm-backup.conf$' "$service"
grep -q '^TimeoutStartSec=4h$' "$service"
grep -q '^OnCalendar=\*-\*-\* 02:00:00$' "$timer"
grep -q '^Persistent=true$' "$timer"
grep -q '^MJL_VM_BACKUP_RETENTION_DAYS=30$' "$config"
grep -q '^MJL_VM_EXPECTED_ENVIRONMENT=vm-production$' "$config"
grep -q '^MJL_VM_COMPOSE_FILE=/usr/local/libexec/mjl/compose.vm.yaml$' "$config"

printf 'vm daily backup package: PASS\n'
