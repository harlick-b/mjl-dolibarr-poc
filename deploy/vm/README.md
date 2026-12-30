# VM deployment guide

This directory contains the client-VM package template. It does not contain
Vault, MinIO, Keycloak, SMTP or PostgreSQL credentials. The backend reads runtime
settings from the protected Vault bootstrap mount and client-managed PostgreSQL;
the package remains stopped until activation is authorized.

The VM must have Docker Engine and Docker Compose v2 installed by the client
operator. Confirm that the host is `linux/amd64` before loading images. Use the
manual release helpers described below to create a versioned directory containing
this Compose file, the two image archives, `RELEASE.txt`, checksums and
`deploy-release.sh`. The inventory records each image ID and `linux/amd64`
architecture. Do not pull images from a registry on the VM.

After pushing the selected branch, prepare the release on the developer device:

```sh
./scripts/prepare-vm-release.sh preprod   # or: prod
```

The helper prints the bundle checksum and two `scp` commands. Run them manually
after connecting to the VM. Then, on the VM, verify the copied archive before
extracting and running the packaged helper:

```sh
cd /tmp
sha256sum -c sigre-<release>.tar.gz.sha256
tar -xzf sigre-<release>.tar.gz
cd <release-directory>
sudo ./deploy-release.sh
```

The package contains the exact Compose file and image IDs for that release.
PostgreSQL is supplied by the client and is not part of the package.

The backend fails closed when the bootstrap file or any fixed Vault record is
missing. The release helper checks the selected Vault environment, applies
Alembic migrations using the Vault database settings, starts the two services,
and checks readiness. It briefly stops both SIGRE services before migration so
the old app cannot write while the schema changes; this causes a short outage.
If migration fails, SIGRE remains stopped for investigation and the helper does
not revert the database. It does not create an account or send email. It does not
back up or roll back PostgreSQL and does not remove the previous VM images.

Before starting, create `/etc/mjl/sigre-vault-bootstrap` with owner UID 10001
and mode `0600`. Create `/var/lib/mjl-maintenance` as a root-owned read-only
directory. Public HTTPS and certificates are ministry-managed; this package
serves internal HTTP on port 8080 and does not mount a website certificate/key.
The Compose template does not create missing bind-mount source directories.
The ministry's confirmed database mode is `DB_SSLMODE=disable`. PostgreSQL
traffic from SIGRE therefore has no TLS encryption; the Compose package does not
require or mount a PostgreSQL CA file. The security guide retains verified TLS as
SIGRE's general recommendation, while this deployment follows the ministry's
provided setting. The backend joins a private application network and an outbound network for the
client services, without publishing its API port. Nginx has its own edge network
to support Docker port forwarding. The gateway publishes port 8080 on the VM's
interfaces for the ministry's internal proxy handoff; `MJL_VM_BIND_ADDRESS` can
select a specific host interface if required by the deployment procedure. This is
a host publication setting, not an application setting. Confirm port availability,
then communicate port 8080 to the ministry for its proxy follow-up.

The ministry proxy must preserve the public Host (`pprod-finex.justice.bj`), Origin,
cookies and the complete `/auth/callback` path/query, and support the 30 MiB file
limit (gateway request allowance: 31 MiB). Keep `app_base_url` and Keycloak callback
on public HTTPS. Generic forwarded headers are cleared by SIGRE's gateway;
Uvicorn still uses `--no-proxy-headers`. The gateway supplies its observed peer
address, trusted by the backend only from the fixed application-network gateway
`192.168.240.254`. This deployment-owned constant replaces the Vault parameter.
Do not change that Compose IP without updating the code contract and tests.
With the current configuration, when traffic arrives through a proxy, abuse limits
group requests by the observed proxy address; original visitor IP
forwarding is **not** configured or claimed verified. No arbitrary header trust
is enabled to work around this limitation. Same-origin upstream redirects are
made relative, preserving browser HTTPS. Secure cookies remain policy-driven.

Only the backend needs the supplied SMTP host mapping
`mail.justice.bj:172.17.57.96`. Scheduled jobs must use the same mapping when their
separate deployment is implemented. Do not modify the VM's `/etc/hosts`.
The default `frontend/Dockerfile.vm` target is `gateway-http`; the existing local
rehearsal `compose.vm.yaml` explicitly selects `gateway-tls`, preserving its TLS
certificate mounts and port 8443. Neither rehearsal nor staging is the ministry
activation procedure.

## Settings contract

`backend/app/core/vm_settings.py` validates the following normalized mapping for
the Vault adapter. This is an internal Python contract, not a config file
to install on the VM or a committed secret. The adapter reads the confirmed
`database`, `mail`, `minio`, `keycloak` and `application` records under the configured
root. See the [client handoff](../../docs/vault-client-handoff.md) for exact fields.
The web factory is wired; scheduled-job CLI integration remains deferred.
The VM entry point fails closed until its protected bootstrap file and fixed
records exist. `python -m AppMain.vm` validates configuration and exits; Compose
starts the server through `uvicorn AppMain.vm:create_app --factory`.

| Field | Required value |
| --- | --- |
| `environment` | `vm-preprod` or `vm-production` |
| `database_url` | Runtime PostgreSQL credentials; explicit client host/port/name and ministry-confirmed `sslmode=disable`. `DB_SCHEMA` must be `public`. Not an operator/migration credential. |
| `app_base_url` | HTTPS origin, without credentials, path, query or fragment |
| `auth_key` | Cryptographically random key material of at least 32 bytes, supplied as 64 or more lowercase hexadecimal characters or canonical standard/URL-safe Base64 |
| `smtp.host`, `smtp.port` | Mail server host and integer port 1–65535 |
| `smtp.security` | `MAIL_USE_TLS` accepts `starttls` or `ssl` (TLS-on-connect). Ministry text `"true"` on port 587 maps to STARTTLS; it never falls back to plaintext. `"true"` on other ports and `"false"` are rejected |
| `smtp.sender`, `smtp.reply_to` | Valid sender and optional reply address |
| `smtp.username`, `smtp.password` | Both required by the current VM Vault mapping |
| `storage.backend` | `minio` for the explicit VM application factory; PostgreSQL storage remains staging’s default |
| `storage.endpoint`, `storage.bucket` | Required for MinIO; an HTTPS service origin and private bucket name |
| `storage.access_key`, `storage.secret_key` | Required for MinIO; bucket-scoped credentials supplied by Vault |
| `storage.secure` | `true`; TLS certificate verification is required for VM settings |
| `storage.connect_timeout_seconds`, `storage.read_timeout_seconds`, `storage.max_retries` | Bounded transport values: greater than zero through 60 seconds, greater than zero through 300 seconds and 0–3 retries |

The normalized boundary rejects missing required values and unknown fields.
The Vault adapter selects the documented fields and ignores obsolete
`application.gateway_address`; the ministry can remove it without replacement. The VM loader
reads only the protected Vault bootstrap file; it never reads application
settings from environment variables. `auth_policy()` supplies the existing SMTP/login
policy without contacting services; callers must not log or serialize that policy
as it contains runtime secrets (its debug representation hides them). Keycloak
integration is implemented locally; live ministry verification remains pending. The application construction hook
can select the validated MinIO adapter, while the default remains PostgreSQL for
staging. Validation alone does not prove credentials work, bucket versioning or
service reachability, and does not establish deployment readiness.

## Earlier read-only checks

Before activation, one-off read-only VM checks confirmed SMTP STARTTLS, Keycloak
discovery and PostgreSQL login. Bucket metadata checks returned `AccessDenied`;
the ministry separately confirmed SIGRE read/write access, and no MinIO object
operation was attempted. Those checks and limits are recorded in the
[deployment plan](../../docs/production-cicd-plan.md). The replacement app is now
running internally on port 8080. It follows the ministry's `DB_SSLMODE=disable`
setting, so PostgreSQL traffic is unencrypted; the general TLS recommendation
remains documented separately in the security guide.

## Release and activation boundary

The user transfers a versioned package through VPN/SSH. Pushes do not trigger
these helpers: the operator runs `scripts/prepare-vm-release.sh preprod` or
`scripts/prepare-vm-release.sh prod` manually after pushing. The optional GitHub
release-candidate job is off unless the repository Actions variable
`SIGRE_RELEASE_CANDIDATE_ENABLED` is exactly `true`; unset or any other value
keeps image publication and candidate packaging off. The normal test workflow
still runs. This switch does not deploy to the VM. The helper requires
a clean checkout on the matching branch and an exact match with that branch's
current `origin` tip. It builds two `linux/amd64` images, creates the offline
package, then prunes only the named release builder's cache and removes only
older SIGRE release images (including the earlier date-and-commit tag format)
that no Docker container uses. It also checks both exact archives with the same
pinned Trivy HIGH/CRITICAL gate used by CI. It leaves other Docker projects,
builders and images alone. Staging continues through its existing Render workflow.

Earlier VM handoffs only loaded verified archives with services stopped. The
current release helper also applies migrations and starts SIGRE. This template
requires release tags, protected mounts and client configuration before use.
The client manages Vault, PostgreSQL, MinIO and
Keycloak. The application reads its VM configuration through the Vault adapter. All VM
application settings and secrets come from Vault. The 2026-12-16 decision permits
a protected bootstrap `.env` with Vault connection details and AppRole credentials
only, and selects the client-prepared database instead of the packaged PostgreSQL
container. The VM Compose package has no local PostgreSQL service. See the
[updated plan](../../docs/production-cicd-plan.md).
No service-setting environment or file fallback is permitted.

From the local repository, run the preparation helper after the relevant `preprod`
or `prod` commit is pushed. It prints a checksum and `scp` commands for the user
to run for the archive and its checksum file. On the VM, the user verifies that
outer checksum, extracts the archive and runs `sudo ./deploy-release.sh` from the
extracted release directory. The helper
asks before changing services, verifies its included files and image identities,
checks the Vault environment, applies migrations and starts the app. It retains
the prior images for manual recovery; it does not revert the database. It never
initiates SSH, changes ministry infrastructure, creates the first Admin or sends
an invitation. The first Admin and public HTTPS route remain separate follow-up
steps after the app is reachable through the ministry proxy.
Review the release's pending migration changes before running the helper; it
applies the code's migration head but cannot decide whether a future schema change
is backward-compatible. The helper does not create an extra database backup.

The Compose file keeps local Docker logs with rotation (`10 MB`, three files) for
each service. An operator can inspect recent service output with
`sudo docker compose --project-name sigre-preprod --file compose.yaml logs --tail=100`.
The helper does not add a separate log collector or change ministry logging policy.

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
