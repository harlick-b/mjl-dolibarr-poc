#!/usr/bin/env bash

set -Eeuo pipefail
umask 077

usage() {
  printf 'Usage: %s --config /absolute/path/to/vm-backup.conf [--retention-preview|--deployment-verified]\n' "$0" >&2
  exit 2
}

[[ "${1:-}" == "--config" \
  && ($# -eq 2 || ($# -eq 3 \
    && ("${3:-}" == "--retention-preview" || "${3:-}" == "--deployment-verified"))) ]] \
  || usage
config_file="$2"
action="${3:-backup}"
[[ "$config_file" == /* && -f "$config_file" && ! -L "$config_file" ]] || {
  printf 'Backup configuration must be an absolute, regular, non-symlink file.\n' >&2
  exit 2
}
config_mode="$(stat -c '%a' "$config_file")"
config_owner="$(stat -c '%u' "$config_file")"
if (( (8#$config_mode & 077) != 0 )) || [[ "$config_owner" != "$EUID" ]]; then
  printf 'Backup configuration must be owned by the caller and private.\n' >&2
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
  MJL_VM_BACKUP_RETENTION_DAYS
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
[[ "$MJL_VM_BACKUP_RETENTION_DAYS" =~ ^[0-9]+$ ]] \
  && ((MJL_VM_BACKUP_RETENTION_DAYS == 30)) || {
  printf 'MJL_VM_BACKUP_RETENTION_DAYS must be 30.\n' >&2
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

apply_retention() {
  local mode="$1"
  local cutoff_epoch newest candidate candidate_checksum modified_epoch
  local candidate_name newest_epoch=-1
  retention_removed=0
  cutoff_epoch="$(date -u -d "$MJL_VM_BACKUP_RETENTION_DAYS days ago" +%s)"
  newest=""
  shopt -s nullglob
  for candidate in "$MJL_VM_BACKUP_DIR"/"mjl-${MJL_VM_EXPECTED_ENVIRONMENT}-"*.dump; do
    candidate_name="$(basename "$candidate")"
    [[ "$candidate_name" =~ ^mjl-${MJL_VM_EXPECTED_ENVIRONMENT}-[0-9]{8}T[0-9]{6}Z\.dump$ \
      && -f "$candidate" && ! -L "$candidate" ]] || continue
    candidate_checksum="$candidate.sha256"
    [[ -f "$candidate_checksum" && ! -L "$candidate_checksum" ]] || continue
    modified_epoch="$(stat -c '%Y' "$candidate")"
    if ((modified_epoch > newest_epoch)); then
      newest_epoch="$modified_epoch"
      newest="$candidate"
    fi
  done
  for candidate in "$MJL_VM_BACKUP_DIR"/"mjl-${MJL_VM_EXPECTED_ENVIRONMENT}-"*.dump; do
    candidate_name="$(basename "$candidate")"
    [[ "$candidate_name" =~ ^mjl-${MJL_VM_EXPECTED_ENVIRONMENT}-[0-9]{8}T[0-9]{6}Z\.dump$ \
      && "$candidate" != "$newest" && -f "$candidate" && ! -L "$candidate" ]] \
      || continue
    candidate_checksum="$candidate.sha256"
    [[ -f "$candidate_checksum" && ! -L "$candidate_checksum" ]] || continue
    modified_epoch="$(stat -c '%Y' "$candidate")"
    if ((modified_epoch < cutoff_epoch)); then
      if [[ "$mode" == "preview" ]]; then
        printf 'Would remove: %s\n' "$candidate_name"
      else
        rm -- "$candidate" "$candidate_checksum"
      fi
      ((retention_removed += 1))
    fi
  done
}

if [[ "$action" == "--retention-preview" ]]; then
  apply_retention preview
  printf 'Retention would remove %s backup(s) older than %s days.\n' \
    "$retention_removed" "$MJL_VM_BACKUP_RETENTION_DAYS"
  exit 0
fi

compose=(
  docker compose
  --project-name "$MJL_VM_COMPOSE_PROJECT"
  --file "$MJL_VM_COMPOSE_FILE"
  --env-file "$MJL_VM_ENV_FILE"
)
"${compose[@]}" config --quiet

if [[ "$action" != "--deployment-verified" ]]; then
  actual_environment="$(
    "${compose[@]}" exec -T backend sh -ceu 'printf %s "$MJL_ENVIRONMENT"'
  )"
  [[ "$actual_environment" == "$MJL_VM_EXPECTED_ENVIRONMENT" ]] || {
    printf 'Refusing backup: expected %s, running backend reports %s.\n' \
      "$MJL_VM_EXPECTED_ENVIRONMENT" "$actual_environment" >&2
    exit 1
  }
fi

database_bytes="$(
  "${compose[@]}" exec -T postgres sh -ceu \
    'psql --username="$POSTGRES_USER" --dbname="$POSTGRES_DB" --no-psqlrc --tuples-only --no-align --command="SELECT pg_database_size(current_database())"'
)"
[[ "$database_bytes" =~ ^[0-9]+$ ]] || {
  printf 'Could not determine PostgreSQL database size.\n' >&2
  exit 1
}
available_kib="$(df -Pk "$MJL_VM_BACKUP_DIR" | awk 'NR == 2 {print $4}')"
[[ "$available_kib" =~ ^[0-9]+$ ]] || {
  printf 'Could not determine free backup storage.\n' >&2
  exit 1
}
if ((available_kib * 1024 < database_bytes)); then
  printf 'Insufficient backup storage: database=%s bytes, free=%s KiB.\n' \
    "$database_bytes" "$available_kib" >&2
  exit 1
fi

timestamp="$(date -u +%Y%m%dT%H%M%SZ)"
backup_name="mjl-${MJL_VM_EXPECTED_ENVIRONMENT}-${timestamp}.dump"
backup_path="$MJL_VM_BACKUP_DIR/$backup_name"
checksum_path="$backup_path.sha256"
[[ ! -e "$backup_path" && ! -e "$checksum_path" ]] || {
  printf 'A backup already exists for timestamp %s.\n' "$timestamp" >&2
  exit 1
}

partial_dump="$(mktemp "$MJL_VM_BACKUP_DIR/.partial-dump.XXXXXX")"
partial_checksum="$(mktemp "$MJL_VM_BACKUP_DIR/.partial-checksum.XXXXXX")"
published=0
cleanup() {
  rm -f -- "$partial_dump" "$partial_checksum"
  if ((published == 0)); then
    rm -f -- "$checksum_path"
  fi
}
trap cleanup EXIT INT TERM

"${compose[@]}" exec -T postgres sh -ceu \
  'exec pg_dump --username="$POSTGRES_USER" --dbname="$POSTGRES_DB" --format=custom --no-owner --no-privileges' \
  >"$partial_dump"
[[ -s "$partial_dump" ]] || {
  printf 'PostgreSQL produced an empty backup.\n' >&2
  exit 1
}
"${compose[@]}" exec -T postgres pg_restore --list <"$partial_dump" >/dev/null

digest="$(sha256sum "$partial_dump" | cut -d' ' -f1)"
printf '%s  %s\n' "$digest" "$backup_name" >"$partial_checksum"
mv -- "$partial_checksum" "$checksum_path"
mv -- "$partial_dump" "$backup_path"
published=1

apply_retention apply

backup_bytes="$(stat -c '%s' "$backup_path")"
printf 'Backup completed: %s (%s bytes; database %s bytes; free %s KiB).\n' \
  "$backup_path" "$backup_bytes" "$database_bytes" "$available_kib"
printf 'Retention removed %s backup(s) older than %s days.\n' \
  "$retention_removed" "$MJL_VM_BACKUP_RETENTION_DAYS"
