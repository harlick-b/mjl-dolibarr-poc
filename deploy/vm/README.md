# VM deployment guide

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

## Settings contract

`backend/app/core/vm_settings.py` validates the following normalized mapping for
the future Vault adapter. This is an internal Python contract, not a config file
to install on the VM or a committed secret. The client must still provide Vault
authentication, mount/path and source field names. The explicit VM factory and
settings-driven worker/operator entry points are wired, but the VM entry point
fails closed until that Vault adapter is supplied.

| Field | Required value |
| --- | --- |
| `environment` | `vm-preprod` or `vm-production` |
| `database_url` | Runtime PostgreSQL credentials in a `postgresql+psycopg` URL; current Compose host `postgres`, explicit port `5432`, database name, no query overrides. Not an operator/migration credential. |
| `app_base_url` | HTTPS origin, without credentials, path, query or fragment |
| `auth_key` | At least 64 lowercase hexadecimal characters, generated securely |
| `gateway_address` | Private IPv4 address assigned to Nginx on the application network |
| `smtp.host`, `smtp.port` | Mail server host and integer port 1–65535 |
| `smtp.security` | `starttls` or `ssl`; plaintext is rejected |
| `smtp.sender`, `smtp.reply_to` | Valid sender and optional reply address |
| `smtp.username`, `smtp.password` | Both supplied, or both omitted for a client-approved TLS relay |
| `storage.backend` | `minio` for the explicit VM application factory; PostgreSQL storage remains staging’s default |
| `storage.endpoint`, `storage.bucket` | Required for MinIO; an HTTPS service origin and private bucket name |
| `storage.access_key`, `storage.secret_key` | Required for MinIO; bucket-scoped credentials supplied by Vault |
| `storage.secure` | `true`; TLS certificate verification is required for VM settings |
| `storage.connect_timeout_seconds`, `storage.read_timeout_seconds`, `storage.max_retries` | Bounded transport values: greater than zero through 60 seconds, greater than zero through 300 seconds and 0–3 retries |

The boundary rejects missing required values and unknown fields. It never reads
environment variables or files. `auth_policy()` supplies the existing SMTP/login
policy without contacting services; callers must not log or serialize that policy
as it contains runtime secrets (its debug representation hides them). Live Vault
retrieval and Keycloak integration remain pending. The application construction hook
can select the validated MinIO adapter, while the default remains PostgreSQL for
staging. Validation alone does not prove credentials work, bucket versioning or
service reachability, and does not establish deployment readiness.

## Release and activation boundary

The user transfers a versioned package through VPN/SSH. A `preprod` push prepares
candidates through GitHub checks and image publication; it does not deploy to the
VM. Private GHCR publication is a build artifact path, not a requirement for the
VM to download images. Staging continues through its existing Render workflow.

Install-only means verified archives loaded with services stopped. The template
is not an operational Compose deployment. The client manages Vault, MinIO and
Keycloak; we must still implement the application’s Vault connection. All VM
application settings and secrets come from Vault. The 2026-12-16 decision permits
a protected bootstrap `.env` with Vault connection details and AppRole credentials
only, and selects the client-prepared database instead of the packaged PostgreSQL
container. The current template and validator have not yet been adapted; do not
start that container. See the [updated plan](../../docs/production-cicd-plan.md).
No service-setting environment or file fallback is permitted.

Before activation, complete the [remaining integration plan](../../docs/production-cicd-plan.md):
Vault retrieval and restart behavior, separate runtime and migration credentials, TLS and
routing, SMTP delivery, Keycloak enforcement, combined backup/restore and release
verification. Migrations and first-Admin creation are explicit future operator
steps, never startup actions. The first Admin recipient is still unknown;
`noreply-finex@justice.bj` is the proposed sender, not an Admin identity.

## Recovery and monitoring

Accepted targets are at most 24 hours of lost work, 30 days of retained backups
and recovery within four hours. Backups stay on the VM for now; loss of that VM
or disk can therefore lose both live data and backups.

A usable recovery set must include PostgreSQL and every exact MinIO object version
referenced by it. Publish only complete, verified, checksummed sets and retain the
previous valid set on failure. Restore into a separate empty target and verify
application access and protected downloads. Never automatically restore or
downgrade the database during application rollback. Only a compatible preceding
application may be restarted against the actual database schema.

A brief write pause is a proposal awaiting a representative measurement and client
agreement. Drain in-flight work and stop writers/jobs before a coherent snapshot.
The tiny local recovery timings in [verification history](../../docs/verification-history.md)
do not establish client downtime or the four-hour target.

The existing monitor checks every 15 minutes, treats backup age strictly greater
than 24 hours as stale, rejects future timestamps, and supports low-space alerts
(the example 20% threshold needs sizing). It sends an initial alert, daily reminder
and recovery notice, advancing delivery state only after SMTP acceptance. Adapting
this to combined recovery sets and Vault remains unfinished. Verify monitoring
during a slow backup, configure the alert recipient and incident owner, and agree
how whole-VM failure will be detected. SMTP settings must come from Vault.

## Scheduled work

Reviewer summaries run weekdays at 08:00 Africa/Porto-Novo (07:00 UTC), with one
scheduler per database. Project Supervisor and global Validator recipients are
selected in the app. Failed or uncertain sends are not retried that day. VM job
entry points accept explicit validated settings, but Vault retrieval and the
scheduler installation still need integration and live delivery verification.
The old `scripts/install_reviewer_summaries.py` environment-file installer is not
the approved VM procedure. Render staging keeps its existing Blueprint job.

## Retained legacy tooling

The environment-based deployment, database-only backup and private operator-file
monitoring scripts remain in the repository for compatibility and isolated
rehearsals. Their [legacy instructions](legacy-rehearsal.md) are not client VM
activation instructions. Their useful safeguards must survive future adaptation;
copying those scripts unchanged does not satisfy Vault or MinIO recovery needs.
