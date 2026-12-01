#!/usr/bin/env bash

set -Eeuo pipefail
umask 077

usage() {
  printf 'Usage: %s --config FILE --backup NAME --target-database NAME\n' "$0" >&2
  exit 2
}

[[ $# -eq 6 ]] || usage
config_file=""
backup_name=""
target_database=""
while (($#)); do
  case "$1" in
    --config) config_file="${2:-}" ;;
    --backup) backup_name="${2:-}" ;;
    --target-database) target_database="${2:-}" ;;
    *) usage ;;
  esac
  shift 2
done

[[ "$config_file" == /* && -f "$config_file" && ! -L "$config_file" ]] || {
  printf 'Restore configuration must be an absolute, regular, non-symlink file.\n' >&2
  exit 2
}
config_mode="$(stat -c '%a' "$config_file")"
config_owner="$(stat -c '%u' "$config_file")"
if (( (8#$config_mode & 077) != 0 )) || [[ "$config_owner" != "$EUID" ]]; then
  printf 'Restore configuration must be owned by the caller and private.\n' >&2
  exit 2
fi

# The configuration is an operator-owned root file, not application input.
# shellcheck disable=SC1090
source "$config_file"

required=(
  MJL_VM_COMPOSE_PROJECT
  MJL_VM_COMPOSE_FILE
  MJL_VM_ENV_FILE
  MJL_VM_BACKUP_DIR
  MJL_VM_EXPECTED_ENVIRONMENT
)
for name in "${required[@]}"; do
  [[ -n "${!name:-}" ]] || {
    printf '%s must be set in %s.\n' "$name" "$config_file" >&2
    exit 2
  }
done

[[ "$MJL_VM_COMPOSE_PROJECT" =~ ^[a-z0-9][a-z0-9_-]{1,62}$ ]] || {
  printf 'Invalid Compose project name.\n' >&2
  exit 2
}
[[ "$MJL_VM_COMPOSE_FILE" == /* && -f "$MJL_VM_COMPOSE_FILE" \
  && ! -L "$MJL_VM_COMPOSE_FILE" ]] || {
  printf 'MJL_VM_COMPOSE_FILE must name a regular, non-symlink absolute path.\n' >&2
  exit 2
}
compose_file_resolved="$(realpath -e -- "$MJL_VM_COMPOSE_FILE")"
compose_mode="$(stat -c '%a' "$MJL_VM_COMPOSE_FILE")"
compose_owner="$(stat -c '%u' "$MJL_VM_COMPOSE_FILE")"
if [[ "$compose_file_resolved" != "$MJL_VM_COMPOSE_FILE" \
  || "$compose_owner" != "$EUID" ]] \
  || (( (8#$compose_mode & 022) != 0 )); then
  printf 'MJL_VM_COMPOSE_FILE must be canonical, caller-owned and not writable by group or others.\n' >&2
  exit 2
fi
[[ "$MJL_VM_ENV_FILE" == /* && -f "$MJL_VM_ENV_FILE" \
  && ! -L "$MJL_VM_ENV_FILE" ]] || {
  printf 'MJL_VM_ENV_FILE must name a regular, non-symlink absolute path.\n' >&2
  exit 2
}
env_mode="$(stat -c '%a' "$MJL_VM_ENV_FILE")"
env_owner="$(stat -c '%u' "$MJL_VM_ENV_FILE")"
if (( (8#$env_mode & 077) != 0 )) || [[ "$env_owner" != "$EUID" ]]; then
  printf 'MJL_VM_ENV_FILE must be owned by the caller and private.\n' >&2
  exit 2
fi
[[ "$MJL_VM_BACKUP_DIR" == /* && -d "$MJL_VM_BACKUP_DIR" \
  && ! -L "$MJL_VM_BACKUP_DIR" ]] || {
  printf 'MJL_VM_BACKUP_DIR must be a pre-created absolute directory.\n' >&2
  exit 2
}
[[ "$MJL_VM_EXPECTED_ENVIRONMENT" =~ ^vm-(rehearsal|preprod|production)$ ]] || {
  printf 'Invalid expected VM environment.\n' >&2
  exit 2
}
backup_dir_resolved="$(realpath -e -- "$MJL_VM_BACKUP_DIR")"
backup_dir_mode="$(stat -c '%a' "$MJL_VM_BACKUP_DIR")"
if [[ "$backup_dir_resolved" != "$MJL_VM_BACKUP_DIR" \
  || "$(dirname -- "$backup_dir_resolved")" == "/" \
  || "$(stat -c '%u' "$MJL_VM_BACKUP_DIR")" != "$EUID" ]] \
  || (( (8#$backup_dir_mode & 077) != 0 )); then
  printf 'Backup directory must be canonical, specific, caller-owned and private.\n' >&2
  exit 2
fi
exec 9>"$MJL_VM_BACKUP_DIR/.operations.lock"
flock -n 9 || {
  printf 'Another VM backup or restore operation is already running.\n' >&2
  exit 1
}
[[ "$target_database" =~ ^[a-zA-Z_][a-zA-Z0-9_]{0,62}$ ]] || {
  printf 'Invalid target database name.\n' >&2
  exit 2
}
expected_prefix="mjl-${MJL_VM_EXPECTED_ENVIRONMENT}-"
[[ "$backup_name" =~ ^${expected_prefix}[0-9]{8}T[0-9]{6}Z\.dump$ ]] || {
  printf 'Backup name does not belong to %s.\n' "$MJL_VM_EXPECTED_ENVIRONMENT" >&2
  exit 2
}

backup_path="$MJL_VM_BACKUP_DIR/$backup_name"
checksum_path="$backup_path.sha256"
[[ -f "$backup_path" && ! -L "$backup_path" \
  && -f "$checksum_path" && ! -L "$checksum_path" ]] || {
  printf 'Backup and checksum must be regular, non-symlink files.\n' >&2
  exit 1
}
[[ "$(wc -l <"$checksum_path")" -eq 1 ]] || {
  printf 'Checksum file has an invalid format.\n' >&2
  exit 1
}
read -r expected_digest checksum_name extra <"$checksum_path"
[[ "$expected_digest" =~ ^[a-f0-9]{64}$ \
  && "$checksum_name" == "$backup_name" && -z "${extra:-}" ]] || {
  printf 'Checksum file does not match the selected backup.\n' >&2
  exit 1
}
actual_digest="$(sha256sum "$backup_path" | cut -d' ' -f1)"
[[ "$actual_digest" == "$expected_digest" ]] || {
  printf 'Backup checksum verification failed.\n' >&2
  exit 1
}

compose=(
  docker compose
  --project-name "$MJL_VM_COMPOSE_PROJECT"
  --file "$MJL_VM_COMPOSE_FILE"
  --env-file "$MJL_VM_ENV_FILE"
)
"${compose[@]}" config --quiet

actual_environment="$(
  "${compose[@]}" exec -T backend sh -ceu 'printf %s "$MJL_ENVIRONMENT"'
)"
[[ "$actual_environment" == "$MJL_VM_EXPECTED_ENVIRONMENT" ]] || {
  printf 'Refusing restore: expected %s, running backend reports %s.\n' \
    "$MJL_VM_EXPECTED_ENVIRONMENT" "$actual_environment" >&2
  exit 1
}
source_database="$(
  "${compose[@]}" exec -T postgres sh -ceu 'printf %s "$POSTGRES_DB"'
)"
[[ "$target_database" != "$source_database" \
  && "$target_database" != "postgres" \
  && "$target_database" != "template0" \
  && "$target_database" != "template1" ]] || {
  printf 'Refusing to restore over the source or a system database.\n' >&2
  exit 1
}

target_exists="$(
  "${compose[@]}" exec -T --env MJL_RESTORE_TARGET="$target_database" postgres \
    sh -ceu "psql --username=\"\$POSTGRES_USER\" --dbname=postgres --no-psqlrc --tuples-only --no-align --command=\"SELECT 1 FROM pg_database WHERE datname = '\$MJL_RESTORE_TARGET'\""
)"
[[ "$target_exists" == "1" ]] || {
  printf 'Target database %s does not exist. Create an empty database first.\n' \
    "$target_database" >&2
  exit 1
}
target_relations="$(
  "${compose[@]}" exec -T --env MJL_RESTORE_TARGET="$target_database" postgres \
    sh -ceu "psql --username=\"\$POSTGRES_USER\" --dbname=\"\$MJL_RESTORE_TARGET\" --no-psqlrc --tuples-only --no-align --command=\"SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname NOT IN ('pg_catalog', 'information_schema') AND n.nspname !~ '^pg_toast' AND c.relkind IN ('r', 'p', 'v', 'm', 'S', 'f')\""
)"
[[ "$target_relations" == "0" ]] || {
  printf 'Refusing restore: target database %s is not empty.\n' \
    "$target_database" >&2
  exit 1
}

started_epoch="$(date +%s)"
"${compose[@]}" exec -T --env MJL_RESTORE_TARGET="$target_database" postgres \
  sh -ceu 'exec pg_restore --exit-on-error --single-transaction --no-owner --no-privileges --username="$POSTGRES_USER" --dbname="$MJL_RESTORE_TARGET"' \
  <"$backup_path"
elapsed_seconds="$(( $(date +%s) - started_epoch ))"

printf 'Restore completed into %s from %s in %s second(s).\n' \
  "$target_database" "$backup_name" "$elapsed_seconds"
