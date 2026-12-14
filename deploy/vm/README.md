# VM install-only package

This directory is an inactive handoff template. It does not start the
application and does not contain Vault, MinIO, Keycloak, SMTP or PostgreSQL
credentials.

The VM must have Docker Engine and Docker Compose v2 installed by the client
operator. Confirm that the host is `linux/amd64` before loading images. Prepare
a versioned directory containing this compose template, the three image archives
(`backend-linux-amd64.tar`, `gateway-linux-amd64.tar` and
`postgres-linux-amd64.tar`) and a `SHA256SUMS` file. The release inventory must
record each archive checksum, image ID and `linux/amd64` architecture. Do not
pull images from a registry on the VM.

Example operator sequence after a release package is prepared:

```text
sha256sum -c SHA256SUMS
docker version
docker compose version
docker load --input backend-linux-amd64.tar
docker load --input gateway-linux-amd64.tar
docker load --input postgres-linux-amd64.tar
docker image inspect mjl-backend:<release> --format '{{.Id}} {{.Architecture}}'
docker image inspect mjl-gateway:<release> --format '{{.Id}} {{.Architecture}}'
docker image inspect mjl-postgres:17-alpine-vault-pending --format '{{.Id}} {{.Architecture}}'
```

Compare the printed IDs with the release inventory before any compose command.
The PostgreSQL archive is tagged locally so the reference survives an offline
`docker load`; the source image digest is recorded in the compose comment and
the release inventory.
Copying the directory over SSH is acceptable; the operator must verify the
checksum after copying. The placeholder tags in the inactive compose template
are not a release identity and must be replaced by the versioned backend and
gateway tags recorded in that inventory.

Do not run `docker compose --profile vault-pending up`. The VM startup command
fails closed until the application has a client-approved Vault adapter and
bootstrap identity. Database initialization, migrations, TLS setup, public
routing, Keycloak activation and combined backup setup remain operator/client
integration steps.
