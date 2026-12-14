# Legacy VM rehearsal procedures

These procedures describe retained environment-based tooling for isolated, disposable
local rehearsals only. They are incompatible with the client’s Vault-only deployment
and do not cover a complete PostgreSQL plus MinIO recovery set. Do not execute
these host-installation commands on the client VM. Commands run from the repository
root. See the [current VM guide](README.md) for the supported handoff boundary.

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
its existing Resend configuration. See the [current settings contract](README.md#settings-contract).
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

### Historical environment-based VM deployment (not for the client VM)

The following operator interface belongs to the earlier environment-file
deployment flow. Do not use it for the client VM: it injects settings through a
private environment file and predates the Vault-only startup path. The client VM
handoff is described in the [current VM guide](README.md).

Real-mode examples below are retained history: the current application rejects
environment-based `vm-preprod` and `vm-production` startup, so these examples
cannot currently complete a real-mode deployment.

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

