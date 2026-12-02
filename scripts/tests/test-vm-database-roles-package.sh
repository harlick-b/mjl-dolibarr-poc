#!/usr/bin/env bash

set -Eeuo pipefail

project_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
compose="$project_root/compose.vm.yaml"
sql="$project_root/deploy/vm/provision-runtime-role.sql"

grep -q 'DATABASE_URL: postgresql+psycopg://${MJL_DATABASE_RUNTIME_USER' "$compose"
grep -q '^  migrate:$' "$compose"
grep -q '^  database-provision:$' "$compose"
grep -q 'profiles: \["operator"\]' "$compose"
grep -q 'NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS' "$sql"
grep -q 'NOINHERIT NOSUPERUSER' "$sql"
grep -q 'Runtime and owner database credentials must be distinct' "$compose"
grep -q 'runtime_owns_no_application_objects' "$sql"
grep -q 'REVOKE ALL ON DATABASE' "$sql"
grep -q 'REVOKE CREATE ON SCHEMA public FROM PUBLIC' "$sql"
grep -q 'REVOKE INSERT, UPDATE, DELETE ON TABLE public.alembic_version' "$sql"
grep -q 'ALTER DEFAULT PRIVILEGES FOR ROLE' "$sql"

printf 'vm database roles package lint: PASS\n'
