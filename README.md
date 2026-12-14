# SIGRE

**SIGRE — Système Informatique de Gestion des Ressources Extérieures** manages
annual activity plans, approvals, execution, financial requests and
supporting documents. Internal teams plan and track work; partner organizations
have a separate read-only view of their approved activities and shared documents.
The interface is French-first, with amounts in XOF (F CFA).

The app uses **React/Vite**, **FastAPI** and **PostgreSQL**. It can be installed as
a PWA, but business operations require an internet connection. It is currently
under development; see [project status](docs/project-status.md) for available
features and remaining limits.

## VM install-only handoff

The client VM package is currently an inactive Docker handoff. See
[`deploy/vm/README.md`](deploy/vm/README.md) and
[`deploy/vm/compose.vm.vault.example.yaml`](deploy/vm/compose.vm.vault.example.yaml).
It may be copied to the VM and images may be loaded after Docker Engine and
Compose v2 are available, but services must remain stopped. The application
does not start until the client-approved Vault connection and bootstrap identity
are implemented. No credentials, certificates or environment configuration are
included in the package.

## Engineering standards

Accepted backend and frontend rules live in the
[API engineering standard](docs/engineering-standards-api.md) and
[UI engineering standard](docs/engineering-standards-ui.md). New and substantially
modified code follows their accepted sections, with SIGRE product decisions and
recorded adaptations taking precedence over source-project examples. The
[adoption plan](docs/engineering-standards-adoption-plan.md) records the staged
migration, evidence and remaining work.

## Run locally

For an existing development setup, use the database already configured in `.env`.
If `DATABASE_URL` points to Supabase, follow **Use Supabase for the development
database** below. The Compose stack uses its own PostgreSQL volume and does not
use `.env`'s `DATABASE_URL`; a new Compose project starts with no existing accounts.
Changing the Compose project name also selects a separate database volume.

For the local container stack, use Docker with Compose v2. For host-side development, use Node **22.12+
within 22.x, or 24.x**, and Python **3.12 or 3.13** with **uv 0.9.26**.

Run these commands from the repository root:

```bash
cp .env.example .env
chmod 600 .env
```

Edit `.env` before starting:

- Generate `POSTGRES_PASSWORD` with `openssl rand -hex 24`.
- Generate `MJL_AUTH_KEY` with `openssl rand -hex 32`.
- Set your private `RESEND_API_KEY` and a verified `EMAIL_FROM` sender.
- Keep `APP_BASE_URL` aligned with the address you use to open the frontend.

Local authentication sends real invitations and login codes through Resend.
There is no public registration or default account. `.env` is ignored by Git.

Set the Compose options once in your terminal; use the same settings for all
commands below, including in any new terminal:

```bash
export COMPOSE_FILE=compose.rebuild.yaml
export COMPOSE_PROJECT_NAME=mjl-rebuild-dev
export COMPOSE_ENV_FILES=.env

docker compose config --quiet
docker compose up -d --build --wait
docker compose exec -T backend alembic upgrade head
```

| Service                | Local address                      |
| ---------------------- | ---------------------------------- |
| Application            | http://localhost:5173              |
| Generated API contract | http://127.0.0.1:8000/openapi.json |

PostgreSQL is available only inside the Compose network. Migrations create the
schema without users or sample business data.

Invite the first administrator, replacing the example name and email with yours:

```bash
docker compose exec -T backend python -m app.tasks.bootstrap_admin \
  --email 'you@example.com' --name 'Your Name'
```

Follow the emailed invitation to set your password. The administrator can then
invite other users from the app.

## Day-to-day development

Install dependencies for local editors and development tools:

```bash
npm --prefix frontend ci
(cd backend && uv sync --frozen --python 3.13)
```

Start the complete app in development mode from the repository root:

```bash
./scripts/dev.sh
```

This command uses `DATABASE_URL`, `MJL_BACKEND_PORT`,
`MJL_FRONTEND_PORT` and the other application settings from `.env`. It applies
all committed migrations, checks that the SQLAlchemy models do not require a new
migration, then starts the FastAPI and Vite development servers together. Stop
both with `Ctrl+C`.

### Use Supabase for the development database

Disable the Supabase Data API, then set `DATABASE_URL` in your private `.env`
to the Direct connection URL (or Session pooler when IPv6 is unavailable).
Use the `postgresql+psycopg://` prefix, URL-encode the password, and include
`?sslmode=require` for encryption. Keep the local authentication and Resend
settings. This enables local development, not production hosting.

Run `./scripts/dev.sh` from the repository root. The Docker stack is not needed
for this mode; stop its services first if they already use the configured ports.
If this is a new empty database, initialize the single ownership-context record once
with `uv run python -m app.tasks.provision_context --reason 'Initialize local
development'` from `backend/` after loading `.env`. This does not create sample
business data. For the first Admin invitation, load `.env` and run `uv run python
-m app.tasks.bootstrap_admin --email 'you@example.com' --name 'Your Name'` from
`backend/`.

Keep integration tests on a separate disposable local PostgreSQL database.

### Develop with the local Docker stack

For frontend hot reload, keep the backend running and replace the containerized
frontend with Vite on your host:

```bash
docker compose stop frontend
npm --prefix frontend run dev
```

Vite forwards `/api` requests to the backend on port 8000. If you change that port,
set `API_PROXY_TARGET` when starting Vite.

Compose builds source into images; it does not mount your working tree. After
backend edits, rebuild it and apply any new migrations:

```bash
docker compose up -d --build backend
docker compose exec -T backend alembic upgrade head
```

Security events are concise JSON records in the backend log stream. Set
`MJL_SECURITY_LOG_MAX_PER_MINUTE` in the backend process environment to adjust
its per-worker volume cap (default 120, range 1–10000). This does not configure
retention. Container startup and the host command above disable routine Uvicorn
access logs to avoid recording every request and query string. The selected
hosting provider must separately enforce protected collection, persistence across
deployments and the retention/expiration policy once approved. No retention
duration or provider integration is configured by this change.

View logs with `docker compose logs -f backend`. Stop the stack with
`docker compose down`; the database volume is retained.

## Prepare a non-sensitive demo staging environment

The staging package builds the React frontend and FastAPI backend into one Render
web service. The browser and `/api` therefore keep the same HTTPS origin required
by the session-cookie, host, Origin and CSRF checks. This package is for disposable
demonstration data only. It does not authorize production or sensitive data, run
migrations automatically, create users, deploy anything, or configure backups.

The existing Supabase project is the staging database. Preserve its current
accounts and data; do not reset it or create a replacement project. Keep its Data
API disabled, require SSL, and copy the **Session pooler** connection from
Supabase's Connect dialog. Convert
the scheme to `postgresql+psycopg://`, URL-encode the password, keep port `5432`,
and append `?sslmode=require`.

Prepare private operator configuration without committing it:

```bash
cp .env.staging.example .env.staging.local
chmod 600 .env.staging.local
```

Reuse the existing private `MJL_AUTH_KEY` for this database so outstanding
authentication proofs remain verifiable. Generate one with `openssl rand -hex 32`
only if none exists. Set `APP_BASE_URL` to the exact HTTPS
Render hostname that will serve the app, and fill in the existing Supabase and
verified Resend values. Replace the staging acknowledgment placeholder with the
exact value `non-sensitive-demo-only`; the process refuses to start until the
operator explicitly enters that non-sensitive-demo boundary.

Load the private values and inspect the existing database's migration version:

```bash
set -a
. ./.env.staging.local
set +a
(cd backend && .venv/bin/alembic current)
```

Apply pending migrations explicitly before deploying code that requires them:

```bash
(cd backend && .venv/bin/alembic upgrade head)
```

Keep the existing ownership-context record and administrator. The following commands
are only for a database missing its ownership record or, for bootstrap, an empty
identity store; skip them when already initialized:

```bash
(cd backend && .venv/bin/python -m app.tasks.provision_context \
  --reason 'Initialize non-sensitive demo staging')
(cd backend && .venv/bin/python -m app.tasks.bootstrap_admin \
  --email 'you@example.com' --name 'Your Name')
```

These are deliberate operator actions. Verify the database host and project before
each command. The bootstrap command sends a real invitation through Resend and is
single-use for an empty identity store.

`render.yaml` describes one free Docker web service in Frankfurt, linked to the
`staging` branch with `autoDeployTrigger: commit`. Connect the repository through
Render's Git provider integration and select `staging` when importing the
Blueprint. For an existing service, verify Settings → Branch is `staging` and
Auto-Deploy is **On Commit**. Once configured, each push or merge to `staging`
triggers a build and deployment; a local commit alone does not. See
[Render's deployment settings](https://render.com/docs/deploys).

Importing or syncing that Blueprint is a deployment action. In Render, enter the
same private values for `DATABASE_URL`,
`MJL_AUTH_KEY`, `APP_BASE_URL`, `RESEND_API_KEY`, `EMAIL_FROM` and
`MJL_STAGING_ACK`; never store them in Git. The image uses Render's assigned port,
serves the immutable Vite build from `/`, and keeps API routes under `/api`. It
intentionally does not run Alembic or bootstrap on startup. Uvicorn does not trust
generic forwarded headers. In this staging policy, per-client abuse limits use
Cloudflare's validated single `CF-Connecting-IP` only when Render's `CF-Ray`
evidence is present; local and test modes keep the socket address.

The existing database is shared staging state: a local app pointed at it can
change the same records as the hosted app. Keep disposable integration tests on
their separate local PostgreSQL database. Before pushing a schema-changing release,
apply and verify its compatible migrations explicitly; auto-deploy updates the app,
not the database schema.

After a future authorized deployment, check `/api/health/live`,
`/api/health/ready`, a direct browser deep link, invitation acceptance, password +
OTP login, logout, one small private document, and behavior after a Render restart.
Free Render services sleep and share the workspace's monthly free-instance hours;
free Supabase projects can pause and have no automatic backups. Those limits make
this staging package unsuitable for production or important data.

## Rehearse the local VM scaffold (not the client VM)

`compose.vm.yaml` is a local disposable scaffold. It packages the immutable Vite build behind Nginx, FastAPI and a
self-hosted PostgreSQL 17 database. It is an infrastructure scaffold for the
proposed preproduction and production VMs. Its `vm` authentication mode reuses
the existing invitation, password, email-code, session and password-reset flows.
Nginx binds HTTPS to host loopback, and the rehearsal may contain only disposable
data. It does not authorize public ingress, sensitive data or production use.

Create a private local configuration and a disposable certificate:

```bash
cp .env.vm.example .env.vm.local
chmod 600 .env.vm.local
mkdir -p .local/vm-scaffold
openssl req -x509 -newkey rsa:2048 -nodes -days 1 \
  -subj '/CN=localhost' \
  -keyout .local/vm-scaffold/tls.key \
  -out .local/vm-scaffold/tls.crt
chmod 600 .local/vm-scaffold/tls.key
```

Set absolute certificate paths and a generated PostgreSQL password in the private
environment file. Generate `MJL_AUTH_KEY` with `openssl rand -hex 32`, and keep
`APP_BASE_URL` equal to the exact HTTPS address and port used in the browser.
The example enables only `vm-rehearsal`, requires the exact
`disposable-rehearsal-only` acknowledgment and captures mail inside the backend
container. Do not use that mailbox for preproduction or production.

Use a unique Compose project name for every environment; this separates its
containers, networks and PostgreSQL volume. The local rehearsal uses:

```bash
export COMPOSE_FILE=compose.vm.yaml
export COMPOSE_PROJECT_NAME=mjl-vm-auth-rehearsal
export COMPOSE_ENV_FILES=.env.vm.local

docker compose config --quiet
docker compose up -d postgres --wait
docker compose --profile operator run --rm migrate alembic upgrade head
docker compose --profile operator run --rm database-provision
docker compose up -d --build --wait
docker compose exec -T backend python -m app.tasks.provision_context \
  --reason 'Initialize disposable VM rehearsal'
docker compose exec -T backend python -m app.tasks.bootstrap_admin \
  --email 'you@example.com' --name 'Your Name'
curl --fail --insecure https://127.0.0.1:8443/api/health/ready
```

These initialization commands are deliberate operator actions and never run at
container startup. Run `database-provision` after every migration. It creates or
rotates a non-administrator database login for the running app, grants only its
required table and sequence access, and keeps the migration-history table read-only.
`migrate` retains the database owner credential for explicit schema changes;
the backend container receives only the restricted runtime credential. Generate
`MJL_DATABASE_RUNTIME_PASSWORD` independently from `POSTGRES_PASSWORD` and never
reuse either value between preproduction and production. The disposable mailbox stores invitation, email-code and
password-reset messages under `/tmp/mjl-vm-mail-rehearsal` inside the backend
container. Remove the rehearsal when testing is complete.

Only Nginx is bound to the host, on `127.0.0.1:${MJL_VM_HTTPS_PORT:-8443}`.
FastAPI and PostgreSQL remain on internal Docker networks. Nginx revalidates HTML
and browser deep links, permits long-lived caching only for Vite's versioned
assets, forces API responses to `no-store`, and accepts the application's 20 MiB
file limit plus its bounded request metadata. Container JSON logs rotate after
three 10 MiB files per service. PostgreSQL data remains in the project-specific
named volume after `docker compose down`.

The backend also joins a separate outbound network so it can reach the approved
HTTPS email provider. This does not publish the backend or PostgreSQL on the host,
and PostgreSQL remains attached only to its internal database network.

Nginx replaces the VM visitor-address header with the address it observes before
forwarding to FastAPI. FastAPI accepts that value only from Nginx's configured
address on the private application network. Keep `MJL_VM_GATEWAY_IP` inside
`MJL_VM_APPLICATION_SUBNET`, and choose an unused private subnet if the example
range conflicts with another Docker or VM network. Generic forwarded headers remain untrusted.
If the client later adds a load balancer, VPN gateway or security portal, its exact
address contract must be reviewed before enabling it.

Real VM preproduction/production requires settings retrieved from Vault and SMTP
mail. The current environment-based VM startup rejects both real VM modes; do
not use the rehearsal mailbox or acknowledgment for real use. Staging retains
its existing Resend configuration. See the settings boundary below.
Use separate project names, databases, volumes, authentication keys, passwords,
certificates and accounts for preproduction and production. Authentication can
still be deliberately disabled with `MJL_AUTH_MODE=off` for an empty scaffold.

Real preproduction or production data also remains blocked until the client and
security owners approve hosting, key custody, disk protection and the remaining
operational controls. Backups are currently kept on the same VM by client
decision. They can recover database damage or operator mistakes but cannot recover
loss of the VM or its disk. Confirm disk capacity from measured PostgreSQL data,
uploaded documents, write-ahead logs and 30 retained days of backups; the proposed
100–200 GB is not yet an accepted capacity.

### VM settings boundary (preparation only)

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
| `storage.backend` | `postgres` for staging, or `minio` for a VM that has approved private object storage |
| `storage.endpoint`, `storage.bucket` | Required for MinIO; an HTTPS service origin and private bucket name |
| `storage.access_key`, `storage.secret_key` | Required for MinIO; bucket-scoped credentials supplied by Vault |
| `storage.secure` | `true`; TLS certificate verification is required for VM settings |
| `storage.connect_timeout_seconds`, `storage.read_timeout_seconds`, `storage.max_retries` | Bounded transport values: 1–60 seconds, 1–300 seconds and 0–3 retries |

The boundary rejects missing required values and unknown fields. It never reads
environment variables or files. `auth_policy()` supplies the existing SMTP/login
policy without contacting services; callers must not log or serialize that policy
as it contains runtime secrets (its debug representation hides them). MinIO and
Keycloak integration are separate pending work. The application construction hook
can select the validated MinIO adapter, while the default remains PostgreSQL for
staging. Validation alone does not prove credentials work, bucket versioning or
service reachability, and does not establish deployment readiness.

### Prepare releases for operator deployment over SSH

A push to `preprod` runs the existing complete foundation checks. After they pass,
GitHub Actions builds the backend and Nginx gateway once, publishes commit-tagged
images to private GHCR, resolves their immutable digests and scans the published
images. An unresolved high or critical finding stops release processing. The
Render service still follows only `staging`.

The user selects and deploys a release through their own VPN/SSH access; a push
does not deploy to the VM. GitHub does not need VM access. The interface below
reflects existing tooling and still requires the Vault integration and disposable
rehearsal described in [the plan](docs/production-cicd-plan.md#client-integration-revision--2026-12-10)
before real client use.

### Historical environment-based VM deployment (not for the client VM)

The following operator interface belongs to the earlier environment-file
deployment flow. Do not use it for the client VM: it injects settings through a
private environment file and predates the Vault-only startup path. The client VM
handoff is the inactive package in `deploy/vm/` above.

The historical deployment interface is:

```bash
sudo /usr/local/libexec/mjl/vm_deploy.py \
  --config /etc/mjl/vm-deploy.conf \
  --release /var/lib/mjl-deploy/incoming/release.json \
  --checksum /var/lib/mjl-deploy/incoming/release.json.sha256
```

Install the command, Compose definition and provisioning SQL as root-owned
operator files. Create private release state and an Nginx-readable maintenance
directory; only root may change either directory:

```bash
sudo install -d -o root -g root -m 755 /usr/local/libexec/mjl
sudo install -o root -g root -m 755 scripts/vm_deploy.py \
  scripts/vm-backup.sh scripts/vm-backup-monitor.py \
  /usr/local/libexec/mjl/
sudo install -o root -g root -m 644 compose.vm.yaml \
  /usr/local/libexec/mjl/compose.vm.yaml
sudo install -o root -g root -m 644 deploy/vm/provision-runtime-role.sql \
  /usr/local/libexec/mjl/provision-runtime-role.sql
sudo install -d -o root -g root -m 700 \
  /etc/mjl /var/lib/mjl-deploy /var/lib/mjl-deploy/incoming
sudo install -d -o root -g root -m 755 /var/lib/mjl-maintenance
sudo install -o root -g root -m 600 deploy/vm/vm-deploy.conf.example \
  /etc/mjl/vm-deploy.conf
sudo editor /etc/mjl/vm-deploy.conf
```

Set `MJL_VM_MAINTENANCE_DIR=/var/lib/mjl-maintenance` and
`MJL_VM_PROVISION_SQL=/usr/local/libexec/mjl/provision-runtime-role.sql` in the
private production environment. Set `MJL_VM_BIND_ADDRESS` to the client-approved
public interface only after the domain, certificate and firewall are ready.

The command accepts only checksummed descriptors containing exact image digests.
It rejects an older release, a changed PostgreSQL image and rollback evidence for
a different running version. Before changing anything, it checks that the real
database revision and restricted application reads still match the recorded
active release. During an upgrade Nginx returns uncached 503 responses and the
backend is stopped gracefully so current requests have a bounded chance to finish
before backup and migration. The deployment then tells the backup command to use
the environment/schema verification it just completed instead of asking the now-
stopped backend again. Scheduled backups still make their own environment check.
The command opens traffic only after the new version
or a compatible application rollback passes. It never downgrades or automatically
restores PostgreSQL.

Before maintenance starts, the command verifies the saved operator snapshot and
keeps one `previous-release` copy containing its descriptor and exact operator
files. A missing or damaged snapshot stops the deployment while the current app
is still serving users. After a successful application rollback, the active state
records the restored application images together with the database schema that is
actually installed, so the next release is not blocked by stale bookkeeping.
Candidate images are also downloaded before maintenance, so registry credentials,
an unavailable image or a registry outage cannot interrupt the working app. If a
host filesystem failure prevents rollback state from being saved, the verified
rollback remains open to users, the command reports incomplete recovery, and the
next deployment stops before maintenance until an operator repairs the state.
If the rollback application itself cannot start or pass its health check, traffic
stays in maintenance and the command reports that both candidate and rollback
failed.

For the first installation, the command accepts only a verified empty database,
then creates the first backup and checks monitoring before opening traffic. A
failed or interrupted first installation leaves a marker and maintenance mode in
place for operator inspection; deleting that marker without establishing the
database state is unsafe.

Before an upgrade descriptor is created, run
`scripts/test_vm_rollback_compatibility.sh` against a disposable `mjl_test_*`
database. It upgrades with the candidate image, provisions the runtime role and
proves that the exact preceding backend image works with the candidate schema.
`scripts/build_vm_release.py` then binds that predecessor, the candidate schema,
the PostgreSQL digest and operator-file checksum into the descriptor.

The default 2-GiB deployment free-space check assumes the release state, Docker
storage and on-VM backup directory use the VM's single SSD filesystem. If the
client mounts any of them separately, configure and verify free space for each
mount before the first operator deployment.

The repository currently publishes and scans immutable candidates, then preserves
a checksummed descriptor plus the exact operator files as one GitHub artifact.
That initial artifact supports a first installation. For an upgrade, the future
operator procedure must read the installed release, run the compatibility check
and build the final descriptor with that exact tested predecessor. The user will
transfer the matching release files and run deployment over SSH. The VM needs
scoped read access to download private images from GHCR; GitHub does not need an
SSH key, VPN access or a self-hosted runner to deliver the release. This procedure
still needs adaptation and rehearsal; it is not a completed deployment runbook.

### Back up and restore the VM database

The VM backup contains the complete PostgreSQL database, including uploaded file
bytes. It does not contain the private Compose environment file, TLS key or
application images. Keep those configuration items recoverable through the
client's approved administrative process.

Install the repository at `/opt/mjl`. Copy the backup commands and the Compose
definition to a root-owned operational directory, then create one root-owned
configuration and backup directory per VM:

```bash
sudo install -d -o root -g root -m 755 /usr/local/libexec/mjl
sudo install -o root -g root -m 755 /opt/mjl/scripts/vm-backup.sh \
  /opt/mjl/scripts/vm-restore.sh \
  /opt/mjl/scripts/vm-backup-monitor.py \
  /opt/mjl/scripts/vm_deploy.py /usr/local/libexec/mjl/
sudo install -o root -g root -m 644 /opt/mjl/compose.vm.yaml \
  /usr/local/libexec/mjl/compose.vm.yaml
sudo install -o root -g root -m 644 \
  /opt/mjl/deploy/vm/provision-runtime-role.sql \
  /usr/local/libexec/mjl/provision-runtime-role.sql
sudo install -d -m 700 /etc/mjl /var/backups/mjl-production
sudo install -m 600 deploy/vm/vm-backup.conf.example \
  /etc/mjl/vm-backup.conf
sudo editor /etc/mjl/vm-backup.conf
```

Refresh these root-owned operational copies after an approved deployment changes
the scripts or `compose.vm.yaml`. Set the actual Compose project, operational
Compose-file path, private environment-file path, backup directory and expected
`vm-preprod` or `vm-production` environment. The command refuses files writable
by other users, a different running environment, a noncanonical or broadly rooted
backup directory, or a retention value other than the agreed 30 days.

Run and inspect one manual backup before enabling the schedule:

```bash
sudo /usr/local/libexec/mjl/vm-backup.sh --config /etc/mjl/vm-backup.conf
sudo /usr/local/libexec/mjl/vm-backup.sh --config /etc/mjl/vm-backup.conf \
  --retention-preview
```

A successful run writes a PostgreSQL custom-format dump and matching `.sha256`
file. It checks free space, validates the dump before publishing it and removes
complete backups older than 30 days only after the new backup succeeds. A failed
run preserves every prior recovery point. Backup and restore operations share a
lock so they cannot overlap.

Install the daily systemd schedule after the manual run succeeds:

```bash
sudo install -m 644 deploy/vm/systemd/mjl-vm-backup.service \
  /etc/systemd/system/mjl-vm-backup.service
sudo install -m 644 deploy/vm/systemd/mjl-vm-backup.timer \
  /etc/systemd/system/mjl-vm-backup.timer
sudo systemctl daemon-reload
sudo systemctl enable --now mjl-vm-backup.timer
systemctl list-timers mjl-vm-backup.timer
```

The timer runs daily at 02:00 in the VM's configured time zone and catches up
after downtime. This meets the accepted maximum 24-hour data-loss window only
while daily runs succeed. A run that exceeds four hours is stopped and counts as
a failed backup. Check `systemctl status mjl-vm-backup.service` and
`journalctl -u mjl-vm-backup.service`; automated failure alerting uses the
monitoring setup below.

### Monitor backups and send email alerts

The backup monitor checks every 15 minutes. It reports a failed backup service,
no complete backup, a backup older than 24 hours, a future-dated backup and backup
storage below the configured free-space threshold. It sends one email when a
problem begins, one reminder after each 24 hours while the same problem remains,
and one recovery email when all checks become healthy. A failed email attempt is
retried on the next check.

Install the private monitor configuration, then fill in the client's mail server,
sender and recipient values. `security` must be `starttls` or `tls`; username and
password are optional but must be supplied together. Leave `ca_file` empty to use
the VM's normal trusted certificate authorities:

```bash
sudo install -o root -g root -m 600 \
  deploy/vm/vm-backup-monitor.conf.example \
  /etc/mjl/vm-backup-monitor.conf
sudo editor /etc/mjl/vm-backup-monitor.conf
```

Check the local status before enabling email alerts:

```bash
sudo /usr/local/libexec/mjl/vm-backup-monitor.py \
  --config /etc/mjl/vm-backup-monitor.conf \
  --status
```

The command shows the environment, last backup-service result, newest complete
backup age, free disk percentage and whether email is configured. It sends no
email in status mode. Missing mail values are reported as `Email alerts: not
configured` and return a configuration error, so do not enable the timer until
all client-provided values are present and the status is understood.

Install and enable the monitor only after that check:

```bash
sudo install -m 644 deploy/vm/systemd/mjl-vm-backup-monitor.service \
  /etc/systemd/system/mjl-vm-backup-monitor.service
sudo install -m 644 deploy/vm/systemd/mjl-vm-backup-monitor.timer \
  /etc/systemd/system/mjl-vm-backup-monitor.timer
sudo systemctl daemon-reload
sudo systemctl enable --now mjl-vm-backup-monitor.timer
systemctl list-timers mjl-vm-backup-monitor.timer
```

Inspect `systemctl status mjl-vm-backup-monitor.service` and
`journalctl -u mjl-vm-backup-monitor.service` after the first run. The monitor
state is root-only under `/var/lib/mjl-backup-monitor`; deleting it causes the
current problem to be reported as new. Email bodies contain only the VM
environment, operational problem and suggested response, never application data
or uploaded files.

This monitor runs inside the VM. It cannot send an email if the whole VM, its
network or its mail route is unavailable. The client's external monitoring and
incident owner remain required for that case.

Restore into a new empty database, never over the running source database. First
create a clearly named empty target through the exact environment's Compose
project, then select one backup filename:

```bash
docker compose --project-name mjl-production \
  --file /opt/mjl/compose.vm.yaml \
  --env-file /etc/mjl/production.env \
  exec -T postgres sh -ceu \
  'createdb --username="$POSTGRES_USER" mjl_restore_YYYYMMDD'

sudo /usr/local/libexec/mjl/vm-restore.sh \
  --config /etc/mjl/vm-backup.conf \
  --backup mjl-vm-production-YYYYMMDDTHHMMSSZ.dump \
  --target-database mjl_restore_YYYYMMDD
```

The restore verifies the checksum and environment, rejects the live/system
databases, refuses a populated target and uses one PostgreSQL transaction. After
checking the restored migration version, accounts and documents, an operator may
change `POSTGRES_DB` in the private Compose environment to the restored database
and rerun `database-provision` for that selected database before deliberately
recreating the stack. This reapplies the restricted runtime grants and rotates its
password without giving the backend the database-owner credential. Keep the original database unchanged until
the recovered application is accepted. Rehearse and time these steps on the
client VM; the agreed recovery target is four hours.

Remove the disposable verification stack, including its database volume, with:

```bash
docker compose --project-name mjl-vm-auth-rehearsal \
  --file compose.vm.yaml \
  --env-file .env.vm.local \
  down --volumes
```

Confirm that exact disposable project name before running the command. Never use
`down --volumes` with a preproduction or production project.

## Find your way around

| Location                                                         | Contents                                                                                                  |
| ---------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| `backend/AppMain/`                                               | FastAPI application composition and environment-backed settings                                           |
| `backend/app/`                                                   | Resource routers/controllers/queries/serializers plus existing feature packages and `core` infrastructure |
| `backend/migrations/versions/`                                   | Ordered database migrations with descriptive filenames                                                    |
| `backend/tests/`                                                 | Tests grouped by feature, with shared disposable fixtures in `conftest.py`                                |
| `frontend/src/App/`                                              | Routing, application setup and PWA updates                                                                |
| `frontend/src/assets/`                                           | Global styles and source-side visual assets                                                               |
| `frontend/src/context/`, `frontend/src/hooks/`                   | Shared providers and hooks                                                                                |
| `frontend/src/pages/`                                            | Business screens and their unit tests                                                                     |
| `frontend/src/components/shared/`, `frontend/src/components/ui/` | Reusable application controls and UI primitives                                                           |
| `frontend/src/helpers/`, `frontend/src/lib/`                     | Non-visual helpers and shared library adapters                                                            |
| `frontend/e2e/`                                                  | Browser journeys grouped by feature                                                                       |

Package-root files configure dependencies, builds, linting and tests. Keep
migration revision IDs and parent links unchanged when reorganizing files.

## Check your changes

Frontend checks:

```bash
npm --prefix frontend run lint
npm --prefix frontend run format:check
npm --prefix frontend run lint:css
npm --prefix frontend run test:unit
npm --prefix frontend run build
```

Backend checks:

```bash
(cd backend && uv run ruff check .)
(cd backend && uv run ruff format --check .)
(cd backend && uv run mypy AppMain app)
```

Backend integration tests need a **separate, disposable PostgreSQL database**
whose name starts with `mjl_test_`. Set `TEST_DATABASE_URL` to its connection URL;
the database user must be able to create and drop test databases. Never point
tests at your development data. From `backend/`, run `uv run pytest -q`, or a
focused group such as `uv run pytest tests/auth -q`.

For a Partner portal browser check using mocked API responses, build the frontend
first, then run:

```bash
cd frontend
npx playwright install chromium
npm run test:e2e -- e2e/partner-portal
```

Playwright starts its own preview server on port 4173. Some browser suites require
an isolated backend and synthetic mailbox configuration and otherwise skip;
check the run's skipped-test count. The connected Activity-submission journey uses
`MJL_CONNECTED_PLANNING_MAILBOX`, `MJL_CONNECTED_PLANNING_CONTAINER` and
`MJL_CONNECTED_PLANNING_DATABASE`. Set `MJL_REQUIRE_CONNECTED_PLANNING=1` when
that journey is a required gate; missing settings then fail instead of skipping.
`MJL_PLAYWRIGHT_PORT` may select another local preview port when a separate
browser run is already active; the synthetic policy origin must use the same port.
The GitHub Actions workflow creates the synthetic policy and mailbox inside its
disposable stack, runs this journey as an explicit gate, and removes the project
and database volume afterward. It does not deploy the app.

## Contributing

Keep changes focused and include checks for the behavior you change. Use the
existing feature folders and shared helpers. Update the relevant guide when
changing a rule, interface or setup requirement:

- [Business rules](docs/business-rules.md): roles, approvals and workflows.
- [Engineering](docs/engineering.md): architecture, API contracts and code conventions.
- [Design](docs/design.md): interface patterns and visual standards.
- [Security](docs/security.md): authentication, authorization and data protection.
- [Project status](docs/project-status.md): implemented capabilities and open work.
- [Functional guide](docs/documentation-fonctionnelle.md): French application
  behavior for testers, security and business readers.
- [Role guide](docs/fiche-fonctionnalites-par-role.md): actions available to
  each internal role.
- [Technical architecture](docs/document-technique-architecture.md): UI, API,
  database and intended production topology.
- [VM operations runbook](docs/vm-operations-runbook.md): intended release,
  backup and restore procedures for production operators.

Include a short explanation of the change and the checks you ran in your pull
request. Keep credentials, local configuration and test data out of commits.

## Reviewer summary scheduling

Reviewer mail always uses the weekday summary; the former
`MJL_REVIEWER_SUMMARY_ENABLED` switch is no longer used. Individual reviewer
emails, including older pending notification records, are never replayed.
Correction emails go to one eligible responsible Agent; in-app notices remain
available to all responsible Agents. No migration or new application secret is
required for this change.

Activate scheduling once after deploying the updated application:

- **Render staging:** sync the existing Blueprint after the code reaches
  `staging`. It creates `mjl-staging-reviewer-summaries` and inherits the existing
  web service's settings; no manual copying of credentials is needed. Check the
  job's execution log after its first run. The cron job is billed separately.
- **Production VM:** from the compatible release's repository directory, run
  `sudo python3 scripts/install_reviewer_summaries.py`. It reuses
  `/etc/mjl/vm-deploy.conf` and enables the timer. See the
  [VM runbook](docs/vm-operations-runbook.md#reviewer-summary-schedule) for
  prerequisites and verification.

Both schedules run Monday through Friday at 08:00 Africa/Porto-Novo
(07:00 UTC). Select each project's Supervisor recipient and the global Validator
recipient in the application. Summaries include older requests still awaiting
approval; no eligible recipient means no summary. Failed or uncertain sends are
not retried that day. Verify the first delivery in the recipients' mailboxes.

Only one scheduler should use each database. Development may share staging's
database but must not run an additional timer; production uses its own database.
These repository files prepare activation; they do not activate the live services.
