#!/usr/bin/env bash

set -Eeuo pipefail

usage() {
  printf 'Usage: %s --compose-file PATH --env-file PATH --project NAME --candidate-backend IMAGE --predecessor-backend IMAGE --postgres-image IMAGE --expected-head REVISION\n' "$0" >&2
  exit 2
}

[[ $# -eq 14 ]] || usage
declare compose_file='' env_file='' project='' candidate='' predecessor=''
declare postgres='' expected_head=''
while (($#)); do
  case "$1" in
    --compose-file) compose_file="$2" ;;
    --env-file) env_file="$2" ;;
    --project) project="$2" ;;
    --candidate-backend) candidate="$2" ;;
    --predecessor-backend) predecessor="$2" ;;
    --postgres-image) postgres="$2" ;;
    --expected-head) expected_head="$2" ;;
    *) usage ;;
  esac
  shift 2
done

[[ "$compose_file" == /* && -f "$compose_file" && ! -L "$compose_file" ]] || usage
[[ "$env_file" == /* && -f "$env_file" && ! -L "$env_file" ]] || usage
[[ "$project" =~ ^mjl-compat-[a-z0-9-]{8,50}$ ]] || {
  printf 'Compatibility project must be a unique mjl-compat-* name.\n' >&2
  exit 2
}
image_pattern='^[a-z0-9][a-z0-9._/-]*(:[A-Za-z0-9._-]+)?@sha256:[a-f0-9]{64}$'
[[ "$candidate" =~ $image_pattern && "$predecessor" =~ $image_pattern \
  && "$postgres" =~ $image_pattern ]] || {
  printf 'Compatibility images must use immutable digests.\n' >&2
  exit 2
}
[[ "$expected_head" =~ ^[A-Za-z0-9_]{1,128}$ ]] || usage
grep -Eq '^POSTGRES_DB=mjl_test_[A-Za-z0-9_]+$' "$env_file" || {
  printf 'Compatibility testing refuses a non-test database name.\n' >&2
  exit 2
}

compose=(
  docker compose
  --project-name "$project"
  --file "$compose_file"
  --env-file "$env_file"
)
cleanup() {
  MJL_BACKEND_IMAGE="$candidate" MJL_POSTGRES_IMAGE="$postgres" \
    "${compose[@]}" down --volumes --remove-orphans >/dev/null 2>&1 || true
}
trap cleanup EXIT INT TERM

MJL_BACKEND_IMAGE="$candidate" MJL_POSTGRES_IMAGE="$postgres" \
  "${compose[@]}" config --quiet
MJL_BACKEND_IMAGE="$candidate" MJL_POSTGRES_IMAGE="$postgres" \
  "${compose[@]}" up -d --no-build --no-deps --wait postgres
MJL_BACKEND_IMAGE="$candidate" MJL_POSTGRES_IMAGE="$postgres" \
  "${compose[@]}" --profile operator run --rm migrate alembic upgrade head
MJL_BACKEND_IMAGE="$candidate" MJL_POSTGRES_IMAGE="$postgres" \
  "${compose[@]}" --profile operator run --rm database-provision
MJL_BACKEND_IMAGE="$predecessor" MJL_POSTGRES_IMAGE="$postgres" \
  "${compose[@]}" run --rm --no-deps backend \
  python -m app.core.release_probe --expected-head "$expected_head"

printf 'rollback compatibility: PASS\n'
