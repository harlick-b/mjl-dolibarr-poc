#!/usr/bin/env bash

set -Eeuo pipefail

project_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
compose="$project_root/compose.vm.yaml"
nginx="$project_root/frontend/nginx.vm.conf"
deploy_config="$project_root/deploy/vm/vm-deploy.conf.example"
deploy_command="$project_root/scripts/vm_deploy.py"
compatibility_command="$project_root/scripts/test_vm_rollback_compatibility.sh"

grep -A18 '^        location ~ \^/api' "$nginx" | \
  grep -q 'include /etc/nginx/mjl-security-headers.conf;'
grep -A18 '^        location ~ \^/api' "$nginx" | \
  grep -q 'proxy_hide_header Strict-Transport-Security;'
grep -A18 '^        location ~ \^/api' "$nginx" | grep -q 'proxy_connect_timeout 5s;'
! grep -A18 '^        location ~ \^/api' "$nginx" | \
  grep -q 'add_header Strict-Transport-Security'

grep -A28 '^  backend:$' "$compose" | grep -q '^      - outbound$'
grep -A12 '^  postgres:$' "$compose" | grep -q '^      - database$'
grep -q '^  outbound:$' "$compose"
! grep -A4 '^  outbound:$' "$compose" | grep -q 'internal: true'
grep -q 'if (-f /run/mjl-maintenance/enabled)' "$nginx"
grep -q 'add_header Cache-Control "no-store" always;' "$nginx"
grep -q '^MJL_POSTGRES_IMAGE=' "$project_root/.env.vm.example"
grep -q '^\[deployment\]$' "$deploy_config"
grep -q '^environment = vm-production$' "$deploy_config"
grep -q '^public_url = https://' "$deploy_config"
grep -q 'fcntl.LOCK_EX | fcntl.LOCK_NB' "$deploy_command"
grep -q '"--no-deps"' "$deploy_command"
grep -q 'mjl-compat-' "$compatibility_command"
grep -q 'down --volumes --remove-orphans' "$compatibility_command"
grep -q 'app.core.release_probe' "$compatibility_command"

printf 'vm security package lint: PASS\n'
