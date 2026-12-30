#!/usr/bin/env bash
set -Eeuo pipefail

usage() {
  echo "Usage: $0 preprod|prod" >&2
  exit 2
}

[[ $# == 1 ]] || usage
branch=$1
case "$branch" in
  preprod|prod) ;;
  *) usage ;;
esac

repo_root=$(git rev-parse --show-toplevel)
cd "$repo_root"
[[ $(git branch --show-current) == "$branch" ]] || {
  echo "Refusing: checked-out branch is not $branch." >&2
  exit 1
}
if ! status_output=$(git status --porcelain); then
  echo "Refusing: could not verify the working tree state." >&2
  exit 1
fi
[[ -z $status_output ]] || {
  echo "Refusing: working tree has uncommitted changes." >&2
  exit 1
}

commit=$(git rev-parse HEAD)
remote_commit=$(git ls-remote origin "refs/heads/$branch" | awk 'NR == 1 {print $1}')
[[ -n $remote_commit && $commit == "$remote_commit" ]] || {
  echo "Refusing: HEAD is not the current pushed tip of origin/$branch." >&2
  exit 1
}

command -v docker >/dev/null || { echo "Docker is required." >&2; exit 1; }
command -v sha256sum >/dev/null || { echo "sha256sum is required." >&2; exit 1; }
docker buildx version >/dev/null

short_commit=${commit:0:8}
release_time=$(date -u +%Y%m%dT%H%M%SZ)
release_tag="$branch-$short_commit-$release_time"
if [[ $branch == preprod ]]; then
  environment=vm-preprod
else
  environment=vm-production
fi
release_dir="$repo_root/.local/releases/$release_tag"
bundle="$repo_root/.local/releases/sigre-$release_tag.tar.gz"
builder=sigre-vm-release
[[ ! -e $release_dir && ! -e $bundle ]] || {
  echo "Refusing: release output already exists: $release_tag." >&2
  exit 1
}

if ! docker buildx inspect "$builder" >/dev/null 2>&1; then
  docker buildx create --name "$builder" --driver docker-container >/dev/null
fi

mkdir -p "$release_dir"
cleanup_on_error() {
  status=$?
  if (( status != 0 )); then
    echo "Release preparation failed; incomplete output is at $release_dir." >&2
  fi
  exit "$status"
}
trap cleanup_on_error EXIT

docker buildx build --builder "$builder" --platform linux/amd64 --load \
  --label "org.opencontainers.image.revision=$commit" \
  --tag "mjl-backend:$release_tag" --file backend/Dockerfile.vm backend
docker buildx build --builder "$builder" --platform linux/amd64 --load \
  --label "org.opencontainers.image.revision=$commit" \
  --tag "mjl-gateway:$release_tag" --file frontend/Dockerfile.vm \
  --target gateway-http frontend

for image in "mjl-backend:$release_tag" "mjl-gateway:$release_tag"; do
  architecture=$(docker image inspect "$image" --format '{{.Architecture}}')
  [[ $architecture == amd64 ]] || {
    echo "Refusing: $image has unexpected architecture $architecture." >&2
    exit 1
  }
done

docker save --output "$release_dir/backend-linux-amd64.tar" "mjl-backend:$release_tag"
docker save --output "$release_dir/gateway-linux-amd64.tar" "mjl-gateway:$release_tag"

# Match the existing CI release gate against the exact exported archives.
scanner='aquasec/trivy@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36'
for archive in backend-linux-amd64.tar gateway-linux-amd64.tar; do
  docker run --rm --pull=missing \
    --mount "type=bind,src=$release_dir,dst=/scan,readonly" \
    "$scanner" image --input "/scan/$archive" --scanners vuln \
    --skip-version-check --exit-code 1 --severity HIGH,CRITICAL
done

backend_id=$(docker image inspect "mjl-backend:$release_tag" --format '{{.Id}}')
gateway_id=$(docker image inspect "mjl-gateway:$release_tag" --format '{{.Id}}')
sed "s/REPLACE_WITH_RELEASE/$release_tag/g" \
  deploy/vm/compose.vm.vault.example.yaml > "$release_dir/compose.yaml"
install -m 0755 scripts/deploy-vm-release.sh "$release_dir/deploy-release.sh"
cat > "$release_dir/RELEASE.txt" <<EOF
Branch=$branch
Environment=$environment
Commit=$commit
Release=$release_tag
Backend=mjl-backend:$release_tag
Gateway=mjl-gateway:$release_tag
Backend_Image_ID=$backend_id
Gateway_Image_ID=$gateway_id
Architecture=linux/amd64
HTTP_Port=8080
EOF
(cd "$release_dir" && sha256sum \
  backend-linux-amd64.tar gateway-linux-amd64.tar compose.yaml \
  deploy-release.sh RELEASE.txt > SHA256SUMS)

tar -czf "$bundle" -C "$(dirname "$release_dir")" "$(basename "$release_dir")"
(cd "$(dirname "$bundle")" && sha256sum "$(basename "$bundle")" > "$(basename "$bundle").sha256")

# Remove only prior images created by this helper, and only when no container
# (running or stopped) refers to that exact image ID. Do not prune shared images.
container_id_output=$(docker ps -aq)
container_ids=()
container_images=()
if [[ -n $container_id_output ]]; then
  mapfile -t container_ids <<< "$container_id_output"
  container_image_output=$(docker inspect --format '{{.Image}}' "${container_ids[@]}")
  mapfile -t container_images <<< "$container_image_output"
fi
for repository in mjl-backend mjl-gateway; do
  if ! image_references=$(docker image ls --format '{{.Repository}}:{{.Tag}}' "$repository"); then
    echo "Could not list local $repository images; refusing to report release preparation complete." >&2
    exit 1
  fi
  [[ -n $image_references ]] || continue
  while IFS= read -r reference; do
    [[ $reference == "$repository:$release_tag" ]] && continue
    tag=${reference#*:}
    [[ $tag =~ ^((preprod|prod)-[0-9a-f]{8}-[0-9]{8}T[0-9]{6}Z|20[0-9]{6}-[0-9a-f]{8})$ ]] || continue
    image_id=$(docker image inspect "$reference" --format '{{.Id}}')
    in_use=false
    for used_id in "${container_images[@]}"; do
      [[ $used_id == "$image_id" ]] && in_use=true && break
    done
    if [[ $in_use == false ]]; then
      docker image rm "$reference" >/dev/null
      echo "Removed unused prior SIGRE image: $reference"
    else
      echo "Kept SIGRE image used by a container: $reference"
    fi
  done <<< "$image_references"
done

# Cache belongs only to the named release builder; other builders and images
# are left alone. Run this after the archives and checksum have been written.
docker buildx prune --builder "$builder" --all --force

echo
echo "Release ready: $bundle"
echo "Bundle checksum (verify on the VM before extracting):"
cat "$bundle.sha256"
echo "After connecting to the VM, copy with:"
printf 'scp %q %q\n' "$bundle" '<user>@<vm>:/tmp/'
printf 'scp %q %q\n' "$bundle.sha256" '<user>@<vm>:/tmp/'
echo "No SSH connection or transfer was started by this helper."
