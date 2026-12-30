#!/usr/bin/env bash
set -Eeuo pipefail

fail() { echo "DEPLOY FAILED: $*" >&2; exit 1; }

cd -- "$(dirname -- "$(readlink -f -- "$0")")"
[[ -f SHA256SUMS && -f RELEASE.txt && -f compose.yaml ]] || fail "release files are incomplete"
sha256sum --check --quiet SHA256SUMS || fail "release file checksum mismatch"

field() {
  awk -F= -v key="$1" '$1 == key {sub(/^[^=]*=/, ""); print; exit}' RELEASE.txt
}
branch=$(field Branch)
environment=$(field Environment)
release=$(field Release)
commit=$(field Commit)
[[ $branch == preprod || $branch == prod ]] || fail "unknown branch in release record"
if [[ $branch == preprod ]]; then
  expected_environment=vm-preprod
else
  expected_environment=vm-production
fi
[[ $environment == "$expected_environment" ]] || fail "release environment does not match branch"
[[ $release =~ ^(preprod|prod)-[0-9a-f]{8}-[0-9]{8}T[0-9]{6}Z$ ]] || fail "invalid release tag"
[[ $commit =~ ^[0-9a-f]{40}$ ]] || fail "invalid commit identifier"
[[ $(field Backend) == "mjl-backend:$release" ]] || fail "backend image does not match release"
[[ $(field Gateway) == "mjl-gateway:$release" ]] || fail "gateway image does not match release"
backend_id=$(field Backend_Image_ID)
gateway_id=$(field Gateway_Image_ID)
[[ $backend_id =~ ^sha256:[0-9a-f]{64}$ ]] || fail "invalid backend image ID"
[[ $gateway_id =~ ^sha256:[0-9a-f]{64}$ ]] || fail "invalid gateway image ID"
[[ $(field Architecture) == linux/amd64 ]] || fail "unexpected image architecture"
[[ $(field HTTP_Port) == 8080 ]] || fail "unexpected HTTP port"

[[ $(uname -m) == x86_64 ]] || fail "this release requires a linux/amd64 VM"
docker version >/dev/null 2>&1 || fail "Docker is unavailable"
docker compose version >/dev/null 2>&1 || fail "Docker Compose v2 is unavailable"
bootstrap_file=/etc/mjl/sigre-vault-bootstrap
[[ -f $bootstrap_file && -r $bootstrap_file ]] || fail "Vault bootstrap file is missing or unreadable"
bootstrap_permissions=$(stat -c '%u:%a' "$bootstrap_file") || fail "could not verify Vault bootstrap file permissions"
[[ $bootstrap_permissions == 10001:600 ]] || \
  fail "Vault bootstrap file must be owned by UID 10001 with mode 0600"

maintenance_dir=/var/lib/mjl-maintenance
[[ -d $maintenance_dir ]] || fail "maintenance mount directory is missing"
maintenance_owner=$(stat -c '%u' "$maintenance_dir") || fail "could not verify maintenance directory owner"
maintenance_mode=$(stat -c '%a' "$maintenance_dir") || fail "could not verify maintenance directory permissions"
[[ $maintenance_owner == 0 ]] || fail "maintenance mount directory must be root-owned"
(( (8#$maintenance_mode & 0022) == 0 )) || \
  fail "maintenance mount directory must not be writable by group or other users"

project="sigre-$branch"
compose=(docker compose --project-name "$project" --file compose.yaml)
"${compose[@]}" config --quiet || fail "Compose configuration is invalid"

echo "Release: $release ($environment, commit $commit)"
echo "This will briefly stop SIGRE, load the images, apply database migrations, and start the app."
echo "It will not send mail, create an administrator, or remove previous images."
read -r -p "Continue? [y/N] " answer
[[ $answer == y || $answer == Y || $answer == yes || $answer == YES ]] || {
  echo "Cancelled; no deployment changes were made."
  exit 0
}

docker load --input backend-linux-amd64.tar || fail "backend image load failed"
docker load --input gateway-linux-amd64.tar || fail "gateway image load failed"
for image in "mjl-backend:$release" "mjl-gateway:$release"; do
  [[ $(docker image inspect "$image" --format '{{.Architecture}}') == amd64 ]] || \
    fail "$image is not amd64"
done
[[ $(docker image inspect "mjl-backend:$release" --format '{{.Id}}') == "$backend_id" ]] || \
  fail "backend image ID does not match release record"
[[ $(docker image inspect "mjl-gateway:$release" --format '{{.Id}}') == "$gateway_id" ]] || \
  fail "gateway image ID does not match release record"
[[ $(docker image inspect "mjl-backend:$release" --format '{{index .Config.Labels "org.opencontainers.image.revision"}}') == "$commit" ]] || \
  fail "backend image revision does not match release commit"
[[ $(docker image inspect "mjl-gateway:$release" --format '{{index .Config.Labels "org.opencontainers.image.revision"}}') == "$commit" ]] || \
  fail "gateway image revision does not match release commit"

echo "Checking that Vault targets $environment before stopping SIGRE..."
if ! "${compose[@]}" run --rm --no-deps -T \
  --env "SIGRE_EXPECTED_ENVIRONMENT=$environment" \
  --entrypoint python backend - <<'PY'
import os
from AppMain.vm import load_settings_from_vault

try:
    settings = load_settings_from_vault()
    expected = os.environ["SIGRE_EXPECTED_ENVIRONMENT"]
    if settings.environment != expected:
        print("Vault environment does not match this release.")
        raise SystemExit(2)
except SystemExit:
    raise
except Exception:
    print("Could not verify the Vault environment; no settings were displayed.")
    raise SystemExit(1)
print("Vault environment matches this release.")
PY
then
  fail "Vault environment check failed; SIGRE was not stopped"
fi

echo "Applying database migrations..."
"${compose[@]}" stop backend gateway || fail "could not stop the current SIGRE services safely"
if ! "${compose[@]}" run --rm --no-deps -T \
  --entrypoint python backend - <<PY
import os
import sys
from alembic import command
from alembic.config import Config
from AppMain.vm import load_settings_from_vault

try:
    settings = load_settings_from_vault()
    if settings.environment != "$environment":
        print("Migration stopped: Vault environment does not match this release.")
        raise SystemExit(2)
    os.environ["DATABASE_URL"] = settings.database_url.get_secret_value()
    command.upgrade(Config("/app/alembic.ini"), "head")
except SystemExit:
    raise
except Exception as error:
    print("Migration failed (" + type(error).__name__ + "); details and credentials were not displayed.")
    raise SystemExit(1)
PY
then
  fail "database migrations failed; SIGRE remains stopped for investigation"
fi

"${compose[@]}" up -d --wait || fail "services did not become healthy"
curl --fail --silent --show-error --output /dev/null \
  --write-out 'SIGRE readiness: HTTP %{http_code} on port 8080\n' \
  http://127.0.0.1:8080/api/health/ready || fail "readiness check failed"
"${compose[@]}" ps
echo "Deployment complete. Public HTTPS routing remains Ministry-managed."
