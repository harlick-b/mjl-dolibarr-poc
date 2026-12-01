#!/usr/bin/env bash

set -Eeuo pipefail

command_line="$*"
printf '%s\n' "$command_line" >>"${FAKE_VM_DOCKER_LOG:?}"

case "$command_line" in
  *"config --quiet"*)
    ;;
  *"exec -T backend"*)
    printf '%s' "${FAKE_VM_ENVIRONMENT:-vm-rehearsal}"
    ;;
  *'printf %s "$POSTGRES_DB"'*)
    printf '%s' "${FAKE_VM_SOURCE_DATABASE:-mjl_vm_rehearsal}"
    ;;
  *"pg_database_size"*)
    printf '%s\n' "${FAKE_VM_DATABASE_BYTES:-1024}"
    ;;
  *"FROM pg_database"*)
    printf '1\n'
    ;;
  *"FROM pg_class"*)
    printf '%s\n' "${FAKE_VM_TARGET_RELATIONS:-0}"
    ;;
  *"pg_dump"*)
    [[ "${FAKE_VM_DUMP_FAIL:-0}" != "1" ]] || exit 70
    printf '%s' 'verified disposable database dump'
    ;;
  *"pg_restore --list"*)
    test -n "$(cat)"
    ;;
  *"pg_restore --exit-on-error"*)
    test -n "${FAKE_VM_RESTORE_MARKER:-}"
    cat >"$FAKE_VM_RESTORE_MARKER"
    ;;
  *)
    printf 'Unexpected docker command: %s\n' "$command_line" >&2
    exit 64
    ;;
esac
