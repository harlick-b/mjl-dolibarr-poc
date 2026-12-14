# Remaining VM integration plan

Updated 2026-12-14. This plan tracks unfinished work, not permission to deploy.
[The VM guide](../deploy/vm/README.md) owns the current operator instructions;
[project status](project-status.md) separates implemented capability from gaps.
Completed plans and full test transcripts are in Git history; retained scoped
results and known failures are in [verification history](verification-history.md).

## Confirmed boundary

- Docker Compose with Nginx, FastAPI and self-hosted PostgreSQL 17. Nginx serves
  static Vite files and same-origin `/api`; API and database stay private.
- The user publishes through VPN/SSH. A `preprod` push prepares candidates only.
  Install-only delivery loads versioned images and leaves services stopped.
- The client manages Vault, MinIO and Keycloak. All VM application settings and
  secrets come from Vault; no application environment variables or file fallback.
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

### Source review and confirmed direction

Reviewed the client’s [HashiCorp procedure](../ressources/00-Procédure%20de%20configuration%20Hashicorp.pdf),
11 pages, revision entry 1.1 dated 14/12/2026 (cover version still says 1.0).
Pages 2–3 establish AppRole, TLS and startup configuration; pages 4–8 show login,
token lookup and KV reads; pages 10–11 describe error handling, renewal and
rotation. The document installs a PHP client library into Laravel. It does not
instruct us to install a Vault server on the VM. The client still owns that service.

Adapt the protocol to FastAPI/Python; do not add Laravel, PHP, a separate log
database, read replicas or a Vault server because they appear in the example.
The sample uses `POST /v1/auth/approle/login` and KV v2-shaped
`GET /v1/secret/data/<root>/<key>` responses (`data.data`). Those are usable
protocol references, not the actual client endpoint, mount or SIGRE paths.
AppRole is now known; do not ask the client to select an authentication method again.

The example uses `.env` for Vault address, RoleID, SecretID and path. Our approved
no-environment rule still applies. SecretID is a credential even if it is not a
business password. The user confirms credentials arrive through a separate channel and must not
live on the VM. Protected persistent credential files are therefore not the
selected design. Credentials must still reach the process at startup; human
handoff versus automatic client-controlled in-memory delivery is unresolved.
No environment or durable credential cache is permitted. Confirm whether the
external channel may also deliver nonsecret bootstrap connection details.
Initial authentication cannot depend on retrieving its own credential from Vault.

The user asks whether access credentials can stay on the operator’s local
computer. Yes, as a proposed delivery option: a future local helper could read
protected local credential storage and send it through SSH to a process input
kept in memory, never an environment variable, command argument or VM file.
This is not implemented or selected yet. The remote application still needs
the credentials transiently to authenticate. A host reboot loses that memory;
manual delivery requires an operator and their computer for recovery, and cannot
silently promise unattended scheduled jobs or crash restarts. Confirm that trade-off
before designing the helper. Never request credentials in chat or Git-tracked
local project settings. Client-managed automatic delivery remains the alternative. Ask which existing
procedure the client operates before adding tooling. Vault Agent can manage login
and renewal, but still needs initial credentials after losing its memory; it is
not by itself a solution to the no-persistent-credential requirement. Persistent
protected files would require an explicit change to the user’s current rule;
platform identity would require an agreed change from the documented AppRole
integration. None of these alternatives is selected by this plan.

The explicit settings mapping, VM application composition, SMTP transport and
settings-driven job/operator functions exist. `AppMain.vm` deliberately exits
until a Vault adapter is provided. This plan does not authorize activation.

### Protocol slice implemented while client feedback is pending

The AppRole/KV v2 protocol code is implemented as an isolated slice. It can be
verified locally without choosing how credentials reach the VM:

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

Implemented in the working tree as `app/core/vault_client.py`: the client accepts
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
mapping and startup delivery remain unverified and outside this slice.

This slice reuses the client’s documented AppRole direction; if the client later requires
an Agent to own authentication, reassess reuse before adding a second login path.
A separate reviewer checks the implementation and focused evidence before closure.

Independently, the existing closure, frontend/browser and monitor verification
failures can be reproduced and corrected in separate focused slices without
client credentials. Do not combine that backlog with the Vault protocol change.

### Integration slice, after decisions below

Outcome: one loader authenticates to the client’s existing Vault, retrieves the
complete approved configuration, validates it and only then permits application
construction. Keep staging’s existing behavior. No frontend, business, schema or
public API changes. No migrations, Admin creation or outgoing mail at startup.

1. Reuse and extend the protocol module from the preceding slice at the existing
   `AppMain.vm.load_settings_from_vault()` seam; do not add a second login implementation. Reuse the installed `httpx` client
   and `load_vm_settings()`; no provider framework, generic secret manager,
   per-request Vault call or background refresh engine in the first slice.
2. After approval, define a small explicit bootstrap input: HTTPS address,
   AppRole mount, KV mount/root or exact paths, optional namespace and CA trust,
   RoleID and SecretID. Receive credentials through the agreed external handoff
   into process memory only; no persistent VM file, image, Git, environment,
   command argument or log storage. Do not select stdin, an agent or another
   delivery mechanism before the client/operator handoff is clarified. Define
   delivery on restart, host reboot and scheduled jobs. If credentials are supplied
   manually, automatic restarts/jobs cannot be promised. If wrapped/single-use,
   design the consumption/replacement contract before implementation; do not
   assume a reusable unlimited SecretID.
3. Authenticate with AppRole and read only the agreed app paths over verified
   TLS. Bound connection/read timeouts, response size and network retries; reject
   redirects to avoid forwarding credentials. Keep tokens only in memory and
   close the client on all exits. Do not blindly retry an ambiguous login with a
   limited-use SecretID. Never log tokens, request/response bodies or raw exceptions.
4. Translate the agreed Vault shape to `VMSettings` and validate the complete
   snapshot before opening any database connection or listener. Do not substitute defaults for
   missing required secrets/settings or accept a partial old/new configuration
   when a required read fails.
   Map mail `encryption` to approved `starttls`/`ssl` semantics and sender fields
   explicitly; never downgrade TLS. Construct the PostgreSQL URL safely from
   fields, preserving special characters. Retain private `postgres:5432` and
   distinct restricted runtime/privileged credentials. An incompatible client
   hostname is a contract issue, not a reason to weaken validation silently.
5. Wire the VM web factory and settings-driven jobs through the same loader.
   Confirm the container entry command actually serves the application after
   loading: the current `python -m AppMain.vm` only checks configuration and exits.
   Privileged migration/provisioning remain explicit, separately authorized commands
   with separately scoped identities; they are not given the runtime identity.
6. Document the exact startup and failure behavior and rebuild the candidate only
   after focused verification and independent review. Client VM services stay
   stopped until the separate activation gates are satisfied.

Failure to authenticate/read/validate stops startup with a generic operator error;
no application configuration from environment or disk may rescue it. Do not copy
PHP `dd($e)`, exception payload logging, empty-array fallback or partial startup.
The gateway’s availability response belongs to later operational wiring, not a
claim that a process failing before startup can return HTTP 503 itself.

### Configuration shape to agree

Prefer the client’s existing grouped records over a parallel settings store.
The PDF demonstrates `mail`, `database` and `database-logs`, but contains no real
values or full SIGRE schema. Propose the following minimum mapping, with exact
path/key names confirmed from a redacted example before coding the translation:

| Record | Required contents and adaptation |
| --- | --- |
| Application | Environment, HTTPS origin, signing key, trusted gateway address. All must come from Vault under the approved rule. |
| Database | Restricted runtime host/port/database/user/password, or agreed URL. Self-hosted PostgreSQL stays the target. No extra `database-logs` service or replicas. |
| Mail | Host, port, encryption/TLS mode, paired user/password or approved TLS relay, sender address/name and optional reply address. Confirm any required `auth_mode` is supported. |
| MinIO | HTTPS endpoint, private versioned bucket, bucket-scoped credentials and transport settings. The PDF does not define these. |
| Privileged operations | Separate owner/migration access and database initialization contract; not readable by the web application identity. |

Keycloak settings remain part of the separate SSO slice. Bootstrapping the fresh
PostgreSQL container without environment secrets is also unresolved: decide how
its initial owner credential is retrieved and supplied securely before changing
the inactive Compose template. App configuration retrieval alone does not start
a fresh database or make this package operational.

### Renewal and rotation decision

The document recommends cached tokens, token lifetime under one hour, automatic
renewal and password rotation without redeployment. Its example checks a token
before reads and reauthenticates; it does not demonstrate proactive renewal or
refreshing an already-created long-running database pool.

Distinguish Vault token lifetime from service-password lifetime. The proposed
first slice reads static KV settings for each process startup/job, retains no
durable token cache, and uses client-coordinated restart to reload changed values.
The user accepts a restart, but not rebuilding/redeploying the application, for
this purpose. Record that interpretation with the client; it is not transparent
live rotation and cannot support expiring database leases by itself. Reauthentication/restart must remain possible with the agreed
SecretID expiry/use limits. Within a bounded retrieval operation, define any
expiry retry from that policy instead of an unbounded renewal loop.

If uninterrupted rotation or dynamically leased database credentials is required,
stop before implementing the startup-only design. Plan token/lease renewal,
credential refresh, connection replacement and an outage/freshness policy as a
separate agreed scope. Signing-key rotation also affects existing sessions and
proofs; never treat it as an ordinary mail-password refresh. No promise of live
rotation is made by this first slice.

### Real blocking questions

The concise client-facing request is [SIGRE — Configuration Vault à préparer](vault-client-handoff.md).
It lists required settings and the remaining bootstrap, rotation and database
initialization decisions; it contains no credentials and has not been sent.

- Credentials arrive through a separate channel and must not be stored on the
  VM: does an operator supply them in memory at each start, or will the client
  provide automatic delivery? Clarify host reboot, automatic restart and scheduled
  jobs. Are SecretIDs wrapped, single-use or reusable? No actual secrets in chat.
- Restart without rebuilding/redeploying is accepted. Are database credentials
  static KV values or dynamically leased? Confirm token and SecretID lifetimes,
  use limits and replacement policy; do not infer these from the restart decision.
- Supply the actual Vault HTTPS address, trusted CA/namespace if applicable,
  AppRole/KV mounts, SIGRE paths and a redacted key/type example. Confirm minimal
  read policies and separate operator access. Endpoint/service versions and
  reachability are verification inputs, not reasons to install a second Vault.

The isolated protocol slice is complete. Actual startup integration is blocked:
do not invent bootstrap delivery, secret layout or rotation rules. The new module
is not wired into `AppMain.vm`; VM startup remains fail-closed and staging is
unchanged.

### Focused verification and independent review

Use disposable local data only; test harnesses/setup remain temporary and are not
committed, as requested. Test the public loader seam with an isolated HTTPS Vault
fixture and, before client acceptance, a disposable real Vault AppRole/KV v2
instance. Bind version and commands/results to the actual candidate. Cover:

- Valid AppRole retrieval creates a fully validated MinIO/SMTP/runtime DB settings
  object before application/database construction; web and jobs use the same path.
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
