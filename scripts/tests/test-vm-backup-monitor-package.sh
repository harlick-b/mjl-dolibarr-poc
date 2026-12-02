#!/usr/bin/env bash

set -Eeuo pipefail

project_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
service="$project_root/deploy/vm/systemd/mjl-vm-backup-monitor.service"
timer="$project_root/deploy/vm/systemd/mjl-vm-backup-monitor.timer"
config="$project_root/deploy/vm/vm-backup-monitor.conf.example"
monitor="$project_root/scripts/vm-backup-monitor.py"

[[ -x "$monitor" && -f "$service" && -f "$timer" && -f "$config" ]]
grep -q '^ExecStart=/usr/local/libexec/mjl/vm-backup-monitor.py --config /etc/mjl/vm-backup-monitor.conf --state-file /var/lib/mjl-backup-monitor/state.json$' "$service"
grep -q '^StateDirectory=mjl-backup-monitor$' "$service"
grep -q '^StateDirectoryMode=0700$' "$service"
grep -q '^TimeoutStartSec=2min$' "$service"
grep -q '^After=network-online.target$' "$service"
! grep -q 'After=.*mjl-vm-backup.service' "$service"
grep -q '^NoNewPrivileges=true$' "$service"
grep -q '^ProtectSystem=strict$' "$service"
grep -q '^OnCalendar=\*:0/15$' "$timer"
grep -q '^Persistent=true$' "$timer"
grep -q '^max_age_hours = 24$' "$config"
grep -q '^minimum_free_percent = 20$' "$config"
grep -q '^security = starttls$' "$config"
grep -q '^recipient =$' "$config"

printf 'vm backup monitoring package: PASS\n'
