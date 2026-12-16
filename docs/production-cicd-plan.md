# Remaining VM integration plan

Updated 2026-12-16. This plan tracks unfinished work, not permission to deploy.
[The VM guide](../deploy/vm/README.md) owns the current operator instructions;
[project status](project-status.md) separates implemented capability from gaps.
Completed plans and full test transcripts are in Git history; retained scoped
results and known failures are in [verification history](verification-history.md).

## Confirmed boundary

- Docker Compose with Nginx and FastAPI, connected to the PostgreSQL database
  already prepared by the client. Do not provision a second database container.
  Nginx serves static Vite files and same-origin `/api`; API and database stay private.
- The user publishes through VPN/SSH. A `preprod` push prepares candidates only.
  Install-only delivery loads versioned images and leaves services stopped.
- The client manages Vault, MinIO and Keycloak. All VM application settings and
  secrets come from Vault. The user approved one exception: a protected persistent
  `.env` containing only Vault bootstrap connection details and AppRole credentials.
  No database, SMTP, MinIO or application-setting fallback is allowed.
- SMTP uses Vault settings. MinIO stores Activity documents, financial attachments
  and Partner logos. Existing PostgreSQL storage and Resend remain for staging.
- No historical data import; no preprod files need migration. Existing migration
  history remains intact. Consolidating it requires a separate agreed compatibility
  plan across branches and schema guards; never reset staging as a shortcut.
- Backups remain on the VM: 24-hour loss allowance, 30-day retention, four-hour
  recovery target. Database-only backups cannot recover MinIO files.

## Known client inputs

User-provided observations establish VPN/SSH/sudo access to `172.17.57.20` with
`apartners`, Ubuntu 24.04 x86_64, eight processors, about 15 GiB usable RAM and
97 GiB root storage (about 85 GiB free at observation). Subsequent user screenshots
confirm Docker Engine 29.10.2 and Compose 5.8.1 installed, all three installation
archives verified and loaded, and no running containers. Docker’s bridge uses
172.18.0.0/16, separate from the shown VM subnet 172.17.57.0/25; this does not
establish non-overlap with every client service network. The loaded manifest IDs
match the original archives; `images.txt` records their older config-digest IDs.
The package is `a79a9cce` install-only evidence, not a running application. Existing services, including Samba, must not be removed without agreement.
Outbound HTTPS reached GitHub and Docker; a GHCR HEAD response establishes
reachability only, not image-pull authorization.

Supplied names are `finex.justice.bj`, `api.finex.justice.bj` and sender
`noreply-finex@justice.bj`. Active DNS, public routing, certificates and delivery
are unverified. Capacity must include database growth, retained object versions,
images and 30 days of backup sets. These observations are not a live VM audit.

## 1. Connect the approved Vault boundary

### Decisions confirmed on 16 December 2026

The client’s reply confirms AppRole; its guide shows KV v2-shaped reads. The user accepts
protected bootstrap credentials on the VM and use of the client-prepared database.
These decisions replace the previous no-persistent-bootstrap rule and local
`postgres:5432` deployment target. The PostgreSQL archive already loaded is not
needed for this target; do not start or delete it as part of this planning task.

Known bootstrap inputs:

- `VAULT_ADDR=https://vault.justice.bj`
- `VAULT_SECRET_PATH=pprod/finex/env`
- `VAULT_MOUNT`: name of the KV secrets-store mount supplied by the client;
  connection metadata, not an authentication credential. Interpret it as the KV
  mount for the initial check, separately from the AppRole authentication mount.
- `VAULT_ROLE_ID`, `VAULT_SECRET_ID`: authentication values available to the user
  through the secure channel; never request them in chat or record them here.
- Assume KV v2, AppRole mount `auth/approle`, no namespace and standard certificate
  trust initially. Validate these during the connection check rather than asking
  the client to repeat information we can inspect.

The client explicitly requested a protected `.env` for RoleID and SecretID. The
address, KV mount and secret path were supplied separately as connection values.
Grouping all five in the local probe template is our convenience, not a client
requirement that all five be environment variables. The future loader reads its
bootstrap input as data; application/service settings still come only from Vault.

The user reports all service credentials are already in Vault and authorizes the
working assumption that credentials do not expire. This does not prove that Vault
session tokens have unlimited lifetime: authenticate at each startup/job, read a
complete snapshot and discard the token. No background renewal or automatic login
replay is planned. Unexpected expiry or limited-use credentials require correction
of the assumption, not an authentication loop.

### Immediate slice: bootstrap file and read-only discovery

The protected local input file exists and the user reports its values are filled.
A temporary probe and user-run commands are prepared under `.local/vault-check/`.
No assistant VM connection, Vault request, database write, deployment or commit
has occurred. Live discovery remains pending user execution.

1. The user fills `.env.vault-bootstrap` in the project root. It is ignored by Git
   and the Docker build context, restricted to mode `0600`, and contains only the
   five bootstrap keys above. Do not print its contents after it is populated.
   The file is an input template, not yet consumed by current application code.
2. In the next execution slice, provide a temporary read-only probe for the user
   to run on the VM. Transfer the bootstrap file through SSH into a protected
   service-owned directory; owner-only permissions, outside release/image folders.
   Do not source it as shell code or put secrets in command arguments, logs or
   Compose configuration output. Parse only the expected bootstrap keys as data.
3. Authenticate once over verified HTTPS and read the specified KV path. Print
   only success/failure and structural field names/types, never values, tokens,
   response bodies or raw exceptions. Keep retrieved data in memory. Do not write
   to Vault, contact SMTP/MinIO, run migrations or start application services.
4. Record the actual field mapping without values. Inspect nonsecret connection
   requirements privately when needed; request only missing facts established by
   a failed check (for example a private CA), never disable certificate validation.
   This determines the minimal settings translation before implementation.

Local probe verification (16 December):
`backend/.venv/bin/python -m pytest /tmp/mjl-vault-probe-tests -q` — 8 passed,
using disposable files and HTTP fixtures, not client credentials. Covered successful
field-only output, bad permissions/symlink/missing/duplicate/unknown bootstrap
entries, literal shell-like values and sanitized errors. Ruff lint/format passed
for the probe; `git diff --check` passed. Probe SHA-256:
`036673f587943d69569b436e728d9fd7b006f8a011781e6defa454cfe0c7c750`.
The copied protocol module matches the previously verified source hash below.
Scripts, tests and bootstrap input remain outside commits. These checks do not
establish VM connectivity, actual Vault policy or populated settings completeness.

### Next slice: application integration and Docker package

Outcome: startup loads a complete validated Vault snapshot and connects to the
client database. Preserve staging's existing environment/Resend/PostgreSQL-file
behavior. No business, public API or schema change is planned.

1. Add a small bootstrap loader around the existing Vault protocol client and
   `AppMain.vm.load_settings_from_vault()` seam. Read the protected file directly
   through a read-only mount; do not inject retrieved settings into the process
   environment. Allow only bootstrap keys in the file. No secret cache on disk.
   Use the same path for the web process and settings-driven operational commands.
2. Map the discovered keys into `VMSettings`, including SMTP and private versioned
   MinIO storage. Validate the whole snapshot before opening a listener or database
   connection; missing, malformed or inaccessible settings stop startup safely.
3. Replace the VM-only `postgres:5432` restriction with the client database's
   supplied host/port/name and approved TLS requirements. Construct URLs safely,
   including passwords with special characters; do not accept arbitrary connection
   overrides or weaken staging policy. Check actual PostgreSQL version, required
   extensions, existing schema and migration privileges before any schema write.
   Retain restricted runtime and separately authorized operator identities.
4. Wire the serving entry point: current `python -m AppMain.vm` validates and exits;
   it must serve the app after successful loading. No migrations, Admin creation
   or outgoing mail at startup. Document restart and scheduled-command behavior.
5. Update the inactive VM Compose/package to contain backend and gateway, with no
   local PostgreSQL service or initialization step. Provide protected read-only
   bootstrap-file access to the intended service account, including after reboot.
   Ensure packaging excludes secrets. Do not remove staging/test database services.
6. Rebuild affected Docker images after verification and independent review.
   Transfer the versioned package through SSH when deployment is authorized.
   Code updates can require new images; changing Vault settings requires only a
   coordinated restart. Neither an image transfer nor this plan permits public
   activation or sensitive-data use by itself.

### Remaining checks, not new client questionnaires

The client has answered bootstrap delivery and database ownership. Read Vault
before requesting more configuration descriptions. Still verify the field mapping,
reachability and certificate trust, required settings completeness, database
version/security/permissions and schema state. A prepared database is not proof of
an empty schema or permission to migrate it. Review how existing backup/restore
commands access a client-managed database before reusing them; the agreed recovery
targets remain unchanged. Keycloak enforcement remains a separate slice.

The earlier [client handoff](vault-client-handoff.md) and
[email draft](vault-client-email-draft.md) are superseded by these decisions and
must not be sent as new requests without revision.

### Completed isolated protocol slice (14 December evidence)

The AppRole/KV v2 protocol code was implemented as an isolated slice before the
bootstrap decision. Its original scope was:

- Reuse `httpx` in one focused module. Accept explicit in-memory connection inputs,
  RoleID/SecretID and a requested KV path from the caller; authenticate and read
  the KV v2 response. Do not read environment variables, files or SSH input.
- Verify TLS, bounded reads/timeouts, redirect rejection, cleanup and sanitized
  errors. Do not automatically replay login requests or implement token renewal
  without the client’s usage policy. Use one short-lived retrieval session.
- Exercise it against disposable AppRole/KV v2 data, including denied access,
  malformed responses, unavailable Vault and secret-free error output. Keep new
  test harness/setup temporary, as requested. These are protocol checks, not
  verification of the client’s service or actual settings schema.
- Keep `AppMain.vm` fail-closed. Do not wire startup, modify the inactive Compose
  template, add a credential-delivery service, install Vault Agent or presume
  actual SIGRE path names. No VM changes or rebuilt release needed for this slice.

Implemented as `app/core/vault_client.py`: the client accepts
explicit in-memory bootstrap values, authenticates once per client session,
reuses its token for subsequent reads, bounds streamed responses, disables
environment transport settings, refuses redirects and sanitizes failures. It
requests identity encoding and rejects compressed responses before consuming the
body, so decompression cannot bypass the response budget.

Verification on 2026-12-14 uses temporary harnesses outside the repository under
`/tmp/mjl-vault-review-checks`; they are not release or commit content. The source
SHA-256 of `backend/app/core/vault_client.py` is
`34514219c7e67c6ffb29d1a435b986ecbfd01c4317bdd664ea0688ebec235846`.
Commands and results:

- `PYTHONPATH=backend backend/.venv/bin/python -m pytest /tmp/mjl-vault-review-checks -q`:
  19 passed. This covers AppRole/KV fixtures, stream rejection before consumption,
  cleanup, redirects, safe errors and real loopback HTTPS. An explicitly trusted
  test CA allows retrieval; the default client rejects the untrusted certificate
  before sending HTTP credentials, including with proxy/CA environment overrides.
  The first sandboxed run had 16 passes and three socket-permission setup errors;
  the complete rerun used permission for loopback sockets.
- `backend/.venv/bin/ruff check backend/app/core/vault_client.py /tmp/mjl-vault-review-checks`
  and `backend/.venv/bin/ruff format --check backend/app/core/vault_client.py /tmp/mjl-vault-review-checks`:
  passed.
- `backend/.venv/bin/mypy --strict --follow-imports=skip backend/app/core/vault_client.py`:
  passed. `git diff --check`: passed.

These are protocol and transport checks, not real Vault server integration. No
client Vault or VM service was contacted. Actual client policy, configuration
mapping and startup wiring remain unverified; the decisions above define the next slice.

This slice reuses the client’s documented AppRole direction; if the client later requires
an Agent to own authentication, reassess reuse before adding a second login path.
A separate reviewer checks the implementation and focused evidence before closure.

Independently, the existing closure, frontend/browser and monitor verification
failures can be reproduced and corrected in separate focused slices without
client credentials. Do not combine that backlog with the Vault protocol change.

### Focused verification and independent review

Use disposable local data only; test harnesses/setup remain temporary and are not
committed, as requested. Test the public loader seam with an isolated HTTPS Vault
fixture and, before client acceptance, a disposable real Vault AppRole/KV v2
instance. Bind version and commands/results to the actual candidate. Cover:

- Valid AppRole retrieval creates a fully validated MinIO/SMTP/runtime DB settings
  object before application/database construction; web and jobs use the same path.
- Verify protected bootstrap-file access and data-only parsing: values must not
  execute shell expressions or appear in logs/errors. Verify connection to a
  non-Compose PostgreSQL host with the required TLS checks and passwords containing
  special characters; invalid certificates must fail without a plaintext fallback.
- Wrong identity/policy, expired or consumed SecretID, unavailable/sealed Vault,
  invalid TLS, timeout, missing/deleted KV version, malformed/incomplete values and
  partial multi-record reads all fail safely without fallback or secret leakage.
- The agreed token/rotation behavior, worker/job restarts and no persistent token
  cache; do not claim a mock verifies the real client policy.
- Startup has no provisioning/mail side effects, operator identity separation,
  resource cleanup and focused staging environment/Resend regressions.

A separate review-only agent inspects requirements, implementation, surrounding
code and evidence. The implementer resolves findings and returns the candidate
to the same reviewer. No client VM execution, installation, commit or public
activation is part of this planning task.

Protocol references: [AppRole API](https://developer.hashicorp.com/vault/api-docs/auth/approle),
[KV v2 API](https://developer.hashicorp.com/vault/api-docs/secret/kv/kv-v2),
[AppRole delivery guidance](https://developer.hashicorp.com/vault/docs/auth/approle/approle-pattern).

## 2. Complete Keycloak login and authority

The client [SSO guide](../ressources/guide-sso-keycloak.pdf) identifies
`https://authenticate.justice.bj`, realm `Justice`. Registration and connectivity
are unverified. The disabled claim-contract helper is not live SSO support.

Preserve this contract:

- DSI assigns exactly one business role (Agent, Supervisor, Validator or Admin)
  per governed person plus the required application-access role. The app displays
  the role without editing it; unknown or conflicting roles deny access.
- The app owns projects, activities, assignments, immutable history and
  no-self-validation. Identity roles cannot silently broaden resource access.
- Standard password/email-code login remains. Partners are excluded from SSO;
  Admin SSO is optional. For governed business users, disabling the identity or
  removing access/role blocks both login routes and existing sessions within five
  minutes. When that freshness cannot be established, access fails closed.
- Bind identities explicitly; never auto-link by email/name or automatically
  grant Admin. Reconcile the protected bootstrap Admin with external authority.

Confirm client ID, exact redirect/logout URLs, role names and claim locations,
test identities, identity binding and the supported status/revocation mechanism.
Agree the backend authorization-code/PKCE session flow against the guide’s SPA
examples. Keep secrets and provider tokens out of the browser; the Vault-only
requirement overrides `.env` examples. No new role-management console is needed.
Test both login routes, five-minute revocation, role ambiguity, outages, session
cleanup and existing resource isolation before enabling this integration.

## 3. Finish operational recovery and release activation

Adapt existing safeguards to Vault and combined PostgreSQL/MinIO recovery sets.
Measure the simple pause/drain approach with representative disposable data before
asking the client to accept a backup window. Preserve exact immutable versions,
verified publication, retention after success, empty-target restore and restricted
runtime access. Test actual app downloads after restore, not just database import.

Adapt monitoring and scheduled mail to Vault; verify slow-backup monitoring,
SMTP acceptance, alerts/recovery and one scheduler per database. Confirm alert
recipient, incident ownership and approved storage residency. On-VM backups do
not protect against whole-VM loss; no external storage is authorized by this plan.

For activation, verify Docker/Compose, image/source inventory, TLS/key handling,
DNS/routing and client-IP trust through the actual gateway. Run migrations and
first Admin commands explicitly only after the authentication integration and
operator credentials are ready. Confirm the first Admin recipient separately.
Test failures before traffic changes, compatible application rollback and recovery
without automatic database downgrade or restore. Public access and sensitive data
remain gated on hosting/security approval and a tested restore procedure.

## 4. Reconcile candidate verification and documentation

Historical broad checks are not green: closure, frontend/browser and monitor
failures remain recorded in verification history. Reproduce and fix concrete
failures against the selected candidate; run the required full gates and connected
planning journey. Focused later passes do not replace incomplete broad evidence.
Revalidate migration/schema fingerprints with real PostgreSQL dump/restore when
the candidate schema changes. Client-connected checks remain separate from local
proofs. Refresh baselined French schema/API deliverables before client delivery.

## Review and completion

Each implemented slice ends with a separate review-only agent inspecting the
requirements, actual diff, surrounding code and commands/results. The implementer
fixes accepted findings and returns the candidate to that reviewer. Record skips,
external dependencies and unresolved gaps; review does not establish production
acceptance. Update this plan and project status instead of adding closure plans.
