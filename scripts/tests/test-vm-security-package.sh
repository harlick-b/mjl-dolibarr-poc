#!/usr/bin/env bash

set -Eeuo pipefail

project_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
compose="$project_root/compose.vm.yaml"
nginx="$project_root/frontend/nginx.vm.conf"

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

printf 'vm security package lint: PASS\n'
