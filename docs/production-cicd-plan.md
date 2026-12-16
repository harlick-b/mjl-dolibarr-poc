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
- `VAULT_MOUNT=secret`: confirmed KV mount; connection metadata, not an
  authentication credential or the AppRole authentication mount.
- `VAULT_ROLE_ID`, `VAULT_SECRET_ID`: authentication values available to the user
  through the secure channel; never request them in chat or record them here.
- User-run checks confirmed KV v2 and successful authentication at `auth/approle`
  without a namespace header, using standard certificate verification.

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

### Completed user-run discovery — 16 December 2026

Evidence: the user's terminal screenshots, using the loaded
`mjl-backend:vm-vault-pending` image and temporary read-only mounted scripts under
`~/.sigre-vault-check/`. This is not a new application-image verification.

- Host/container HTTPS health checks and AppRole authentication succeeded.
- Offline comparison confirmed address/mount/path; scoped discovery confirmed
  mount `secret/`, type KV, version 2.
- Reading `secret/data/pprod/finex/env` returned HTTP 404. Listing
  `secret/metadata/pprod/finex/env` returned HTTP 200 with four child entries.
- Each child read succeeded. Only names/types were displayed, never values.
  The root is a parent prefix for these settings, not the combined record assumed
  by the initial probe. Do not repeat discovery or guess other paths.

| Child under `pprod/finex/env` | Observed JSON fields/types |
| --- | --- |
| `database` | Text: `DB_HOST`, `DB_NAME`, `DB_PASSWORD`, `DB_SCHEMA`, `DB_SSLMODE`, `DB_USER`; number: `DB_PORT` |
| `keycloak` | Text: `KEYCLOAK_CLIENT_ID`, `KEYCLOAK_CLIENT_SECRET`, `KEYCLOAK_REALM`, `KEYCLOAK_REDIRECT_URI`, `KEYCLOAK_URL` |
| `mail` | Text: `MAIL_FROM_ADDRESS`, `MAIL_HOST`, `MAIL_PASSWORD`, `MAIL_USERNAME`, `MAIL_USE_TLS`; number: `MAIL_PORT` |
| `minio` | Text: `MINIO_ACCESS_KEY`, `MINIO_BUCKET`, `MINIO_ENDPOINT`, `MINIO_SECRET_KEY`; boolean: `MINIO_SECURE` |

This establishes scoped read access, not value validity, downstream connectivity,
bucket versioning, database privileges, SSO or production readiness. These probes
made no service writes and did not start the application. The assistant made no
VM connection. Temporary scripts, bootstrap inputs and test setup remain uncommitted.

Earlier local probe evidence: eight disposable checks passed with
`backend/.venv/bin/python -m pytest /tmp/mjl-vault-probe-tests -q`, plus Ruff
lint/format. Those checks covered parsing/permissions and safe output, not the
later multi-record command or application startup. Original probe SHA-256:
`036673f587943d69569b436e728d9fd7b006f8a011781e6defa454cfe0c7c750`.
The protocol module hash is retained below.

### Next slice: confirmed service mapping and complete settings contract

Outcome: a small explicit adapter for the confirmed service records, verified with
disposable local data. Preserve staging's environment/Resend/PostgreSQL-file
behavior. No business, public API or database schema change is planned. The
adapter and fail-closed VM factory are now implemented locally; this does not
authorize VM activation or public traffic.

**Application settings — prepare locally, hand off after implementation:** the
user approved supplying one additional Vault record with the four existing
`VMSettings` fields below. Prepare the contract and test it locally now; do not
wait for client provisioning to implement it. Use `pprod/finex/env/application`
as our proposed delivery path under the existing `secret` mount; it is not known
to exist yet. The final client handoff must match the implemented/tested path.

| Field | What we provide or ask the client to do |
| --- | --- |
| `app_base_url` | Supply `https://finex.justice.bj`, the already provided website address. |
| `environment` | Supply `vm-preprod` for the current deployment; this is an application label, not another VM. |
| `gateway_address` | We choose the fixed private Nginx container address in the Docker package and supply that exact value. Check subnet compatibility before VM activation; do not use the VM host/public IP. The client only stores the supplied value in Vault. |
| `auth_key` | The client generates a cryptographically random 64-character lowercase hexadecimal key, for example with `openssl rand -hex 32`, and stores it directly in Vault. Generate it once, preserve it across restarts, never reuse a service password or send the key by email. |

After implementation, tests and independent review, prepare a short email and
update the existing handoff with the exact path, field names, nonsecret values,
key-generation instructions and read access needed by the existing AppRole. State
what was verified locally and what remains to be checked on the VM. The user will
send it to the client; this plan does not authorize sending mail automatically.
Do not send the superseded handoff unchanged or create a new client questionnaire
for values we own. Client provisioning/read access remains a live-startup gate,
not a local implementation gate.

All four application values still come from Vault at runtime. Local tests use a
disposable application record/key. Do not enumerate unrelated paths, hard-code
fallback application values or generate a new authentication key at startup.
Incomplete live configuration must fail safely.

1. Reuse `app/core/vault_client.py` and `AppMain.vm.load_settings_from_vault()`.
   Read the protected bootstrap file as data through a read-only mount; allow
   only the five bootstrap keys, owner-only permissions and no shell evaluation.
   Keep settings/tokens in memory, never process environment, logs or disk caches.
   Authenticate once per startup/job; reuse that token for the fixed child reads.
   No renewal service, runtime listing, generic flattening or retry/login loop.
2. Explicitly map `database`, `mail`, `minio` and the agreed application record
   into validated `VMSettings`. Discard partial/invalid retrievals before opening
   a listener or database connection. Keycloak consumption belongs to slice 2;
   readable credentials do not enable SSO or satisfy the application auth key.
   Separate KV reads are not an atomic snapshot: coordinate related configuration
   changes before restarting, without adding a cross-record versioning service.
3. Apply these concrete mapping rules:
   - Database: safely construct the psycopg URL from host/port/name/user/password
     and SSL mode, including passwords with special characters. Replace only the
     VM `postgres:5432` restriction. Require server-certificate/hostname validation
     and protected CA material if needed; incompatible `DB_SSLMODE` blocks live
     use rather than silently weakening TLS. Allowlist connection options. Retain
     restricted runtime access and separately authorized migration/operator access;
     the supplied `DB_USER` does not establish either permission set.
   - Handle `DB_SCHEMA` explicitly. Inspect runtime SQL, Alembic and integrity
     fingerprints before supporting a non-default schema. Never ignore it or
     interpolate it into SQL/search-path text. An incompatible schema requires a
     separately reviewed scope decision, not an automatic schema/migration rewrite.
   - SMTP: map host/port/credentials/sender. `MAIL_USE_TLS` is text; accept explicit
     documented values that distinguish STARTTLS from TLS-on-connect. Do not use
     string truthiness or infer the security mode from port alone. If private
     inspection cannot establish its meaning, ask that specific question.
   - MinIO: map endpoint/bucket/keys and the actual boolean `MINIO_SECURE`.
     Normalize host-only endpoints to HTTPS only when the flag agrees; reject
     conflicting schemes or insecure transport. Preserve private versioned objects.
   - Require valid integer ports and secret-free validation errors; never print
     settings objects, raw provider responses or parser exceptions.
4. Exercise the real loader and web composition seams with disposable local records
   and PostgreSQL. The Compose command uses the `AppMain.vm:create_app` Uvicorn
   factory; `python -m AppMain.vm` remains a validation command. Existing commands
   accepting explicit settings remain reusable; scheduled-job CLI wiring belongs
   to the later operational slice and must not be reported as completed here.
   No migrations, first Admin creation
   or mail sending at startup. Incomplete configuration must remain fail-closed.
5. After local checks and independent review, update the inactive VM package to
   backend/gateway only, with protected bootstrap mounting and no local PostgreSQL
   service. Keep staging/test databases untouched. Verify the container UID can
   read the restricted mount after restart, secret exclusion from archives/layers,
   private API networking and loopback-only gateway binding. Rebuild affected
   images and record source/image identities. Transfer by SSH only when authorized.
   Code changes require a new image; changed Vault settings require a coordinated
   restart, not a rebuild. Neither packaging nor transfer enables public access.
6. After explicit authorization, give the user bounded service checks against the
   candidate: PostgreSQL TLS/version/schema/privileges with read-only inspection;
   MinIO access/versioning without object writes; Keycloak discovery/issuer without
   user login; SMTP TLS negotiation without sending mail. Audit/authentication
   events may be generated. Do not migrate, create users/buckets or send messages.
   Actual delivery and disposable object round trips need their later scoped checks.

Implementation status: `app/core/vm_vault.py` now reads the owner-only bootstrap
file, retrieves the fixed `database`, `mail`, `minio` and proposed `application`
records in one session, maps their exact fields and validates the result before
app construction. `AppMain.vm` uses this loader and exposes only a generic failure.
The VM Compose handoff now mounts `/etc/mjl/sigre-vault-bootstrap` read-only,
contains backend and gateway only, and has no local PostgreSQL service. Disposable
tests cover the fixed-record mapping, missing bootstrap/application data and
secret-free validation. Focused local verification passed 31 tests (one existing
MinIO application test was excluded because it hangs in this environment), Ruff
and Compose syntax validation. The existing test warning is unrelated to this
slice. Review found blocking network and database TLS defects; the correction
work and fresh evidence below supersede that incomplete candidate.

### Correction plan after the Vault adapter review

Scope: finish this adapter slice and its local evidence. Preserve staging, business
behavior and the existing four service-record names. No client connection, VM
change, migration, commit, transfer or email sending is authorized by this plan.

1. **Restore backend outbound connectivity.** Keep the private application network
   and add an outbound-capable network to the backend. Publish no backend ports;
   retain the gateway's loopback binding and fixed address on the private network.
   Check the effective Compose configuration and actual container access to
   disposable external services. Do not replace the private network with host
   networking or open public ingress.
2. **Enforce PostgreSQL server identity.** Require `verify-full` in both the raw
   Vault mapping and normalized VM settings validation. Provide an explicit,
   read-only CA trust path usable by the container, without environment-variable
   fallback. Retain a narrow connection-option allowlist, required host/port,
   safe URL construction and the existing `public` schema boundary. Document the
   CA mount contract; client CA material remains a live input if their database
   requires it. Reject incompatible SSL modes rather than silently upgrading or
   weakening a client value. Test valid trust, untrusted certificates and hostname
   mismatch against disposable PostgreSQL, including a special-character password.
3. **Remove the unsupported SMTP inference.** Accept documented explicit STARTTLS
   and TLS-on-connect values. Reject ambiguous values such as `true` until their
   meaning is established from client documentation or a narrowly scoped client
   clarification. Do not guess from the port. Local tests can cover both explicit
   modes now; client interpretation is a live-mail configuration dependency, not
   a blocker to these corrections. No email is sent during these checks.
4. **Keep the code small and the handoff accurate.** Normalize the application
   record once rather than four times. Update the deployment guide to the two-image
   package and confirmed bootstrap/record contract. Reconcile touched status and
   security statements that still describe local PostgreSQL or a missing adapter.
   Update the existing client handoff and short email with the proposed
   `application` record, nonsecret values, key-generation/read-access instructions
   and only unresolved TLS/SMTP details. Clearly distinguish implemented web
   loading from deferred job scheduling and Keycloak enforcement.
5. **Close the local verification gap.** Use a disposable HTTPS Vault fixture
   through the real protocol client and a disposable PostgreSQL database. Exercise
   complete loading and application startup, failed/partial retrieval before
   startup, and safe error output. Verify bootstrap ownership/readability under
   the container UID, rejection of unsafe permissions, restart/reload behavior,
   backend egress, private API exposure and loopback gateway access. Reproduce
   the omitted MinIO composition check in a bounded run; resolve the cause or
   record the remaining gap explicitly rather than claiming a complete pass.
   Keep new diagnostic harnesses/setup outside commit content, as requested.
   Run affected staging regression checks, lint, format and Compose validation.
6. **Rebuild and record the candidate.** After source corrections pass focused
   checks, build the affected images and verify the actual package locally with
   disposable data. Record source identity (including an uncommitted-source
   manifest where needed), image IDs, archive checksums and exact check results.
   Verify bootstrap files, credentials and temporary harnesses are excluded from
   build contexts and archives. Produce backend/gateway artifacts only. No SSH
   transfer or activation is part of this correction.
7. **Independent final review.** A separate review-only agent inspects the actual
   diff, surrounding code, plan and fresh runtime/artifact evidence. Resolve
   concrete blocking findings and return corrections to that reviewer. Update
   this plan with passed checks and remaining client inputs; do not equate local
   completion with production acceptance.

The implementation can proceed locally without client secrets. Live startup still
requires the application record and verified database trust/settings; an ambiguous
SMTP value requires its meaning to be resolved. No new configuration framework,
token-renewal service or automatic deployment workflow is needed.

Correction progress (16 December): the backend now has outbound access and the
gateway a separate edge network, while API ports remain private and the gateway
binds only to loopback. Real Docker testing showed the gateway also needs its edge
network for published-port access; this was included in the correction. Both
database validation boundaries require `verify-full` and the fixed CA path
`/run/secrets/mjl-postgres-ca.crt`. Ambiguous SMTP boolean text is rejected; the
application record is mapped once. The operator guide, client handoff and email
are updated. New temporary harnesses live under `/tmp/sigre-vault-correction`,
not in the repository or image; backend tests are excluded from the image context.

Final local verification (16 December, disposable data only):

- `PYTHONPATH=backend backend/.venv/bin/pytest backend/tests/core/test_vm_settings.py backend/tests/auth/test_mail_smtp.py /tmp/sigre-vault-correction/test_adapter.py -q`:
  **45 passed**, no deselections, one existing Starlette deprecation warning.
  This includes the formerly omitted MinIO composition check; local socket
  permission resolved its sandbox limitation. Temporary checks first reproduced
  acceptance of weak database modes and ambiguous SMTP text, then passed after
  correction. Both raw and normalized TLS boundaries are covered.
- From `backend`, `TEST_DATABASE_URL=<disposable-local-database> .venv/bin/pytest tests/auth/test_auth_policy.py -q`:
  **8 passed** with isolated PostgreSQL 17 and fixture teardown. An initial run
  without that fixture had six passes and two setup errors; the complete rerun
  replaces that incomplete evidence. No client database was used.
- `backend/.venv/bin/python /tmp/sigre-vault-correction/rehearse.py`: **exit 0,
  seven checks passed** using the actual candidate images and Compose topology.
  Covered real HTTPS AppRole/KV reads, TLS PostgreSQL readiness through Nginx,
  special-character credentials, private backend/loopback gateway, untrusted CA
  and hostname rejection with specific error causes, running-app settings reload
  after restart (readiness 503 for a nonexistent test database, then 200 after
  restoring it), and missing application record preventing startup without
  fixture secrets in logs. A separate invocation of the real loader under UID
  10001 rejected a mounted file with unsafe permissions. It is not a claim about
  a complete Compose startup in that last permissions check.
  The test CA is injected only into the disposable fixture deployment. Earlier
  runs exposed an invalid test CA, missing gateway edge network and brittle
  Compose-state timing assertions; only this final full run is passing evidence.
  All rehearsal containers/networks and the separate policy database were removed.
- `docker build -f backend/Dockerfile.vm -t mjl-backend:vault-correction-20261216 backend`
  and the corresponding frontend build with `frontend/Dockerfile.vm` and
  `mjl-gateway:vault-correction-20261216`: **passed**.
- `backend/.venv/bin/python /tmp/sigre-vault-correction/package.py`: **passed**.
  The two-image package is `/tmp/sigre-vault-correction/release`; its manifest
  records image IDs, source hashes and archive checksums. Actual manifest layer
  references were inspected: backend 11 layers/11,847 entries, gateway 13
  layers/3,500 entries, with no application `.env`, bootstrap or temporary harness
  files. The initial archive scanner missed OCI-style layer names; its empty-scan
  result was discarded and replaced by this nonempty scan. Checksum verification
  was independently repeated.
- Ruff lint/format for the four touched Python files, Compose `config --quiet`
  and `git diff --check`: **passed**. No broad application suite or production
  audit was run; readiness checks are not authenticated business acceptance.

Candidate image identities (`linux/amd64`):

- Backend: `sha256:1fd70cbba64d79ffd5e2e9005e0f4b822e29c7d9c4d9f1f07d721e0f7534a743`.
- Gateway: `sha256:8f942958699e06563a18ab5d6b3f6b39e6655b8130e34b6700df62c3546290fc`.
- Uncommitted build-input manifest SHA-256:
  `cb606d4ffec2db96a01c7088784f7800b5357716e48ccb015c09dbd85614cb64`.

No migration or schema change was introduced. The rehearsal uses an empty
disposable database for connectivity; it does not establish client migration
permissions, schema compatibility or a restored production database. No commit,
client connection, transfer or activation was performed. Independent review
inspected the diff, runtime evidence, actual archive layers and checksums, and
reran the ten temporary adapter checks. Its archive-inspection finding and minor
documentation corrections were resolved and returned for review. No blocking
finding remains for this local correction slice; client activation gates remain.

Live startup depends on the missing application record and validated service
settings. Public/authenticated use additionally depends on Keycloak enforcement,
recovery and acceptance gates below. Do not combine those independent features
with this adapter slice. End the implementation with a separate review-only agent,
resolve concrete findings and return corrections to that reviewer before closure.

### Remaining checks, not new client questionnaires

Bootstrap delivery, database ownership and service field discovery are settled.
The application record contract is prepared by us; client provisioning and read
access follow the post-implementation handoff. Still verify the field mapping,
reachability and certificate trust, required settings completeness, database
version/security/permissions and schema state. A prepared database is not proof of
an empty schema or permission to migrate it. Review how existing backup/restore
commands access a client-managed database before reusing them; the agreed recovery
targets remain unchanged. Keycloak enforcement remains a separate slice.

The [client handoff](vault-client-handoff.md) and
[email draft](vault-client-email-draft.md) now reflect the confirmed records and
the proposed application record. The user sends them after local review; neither
document claims that the client services or production operation are verified.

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

These historical checks did not contact client Vault or VM services. Later
user-run discovery above confirms scoped live reads; application mapping/startup
and downstream service integration remain unverified.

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

- Fixed child reads plus the agreed application record create a fully validated
  MinIO/SMTP/runtime DB settings object before application/database construction;
  the web factory uses that path; job CLI integration remains the later
  operational slice.
- Verify protected bootstrap-file access and data-only parsing: values must not
  execute shell expressions or appear in logs/errors. Verify connection to a
  non-Compose PostgreSQL host with the required TLS checks and passwords containing
  special characters; invalid certificates must fail without a plaintext fallback.
- Wrong identity/policy, expired or consumed SecretID, unavailable/sealed Vault,
  invalid TLS, timeout, missing/deleted KV version, malformed/incomplete values and
  partial multi-record reads all fail safely without fallback or secret leakage.
- Exact observed field names/types, port bounds, text TLS handling, endpoint
  normalization, schema compatibility and missing application settings.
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

Client ID/realm/URL/secret/redirect field names are known, but values and service
registration remain unverified. Confirm exact redirect/logout URLs, role names
and claim locations,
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
