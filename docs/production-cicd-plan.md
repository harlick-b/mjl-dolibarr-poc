# Remaining VM integration plan

Updated 2026-12-30. This plan tracks unfinished work, not permission to deploy.
[The VM guide](../deploy/vm/README.md) owns the current operator instructions;
[project status](project-status.md) separates implemented capability from gaps.
Completed plans and full test transcripts are in Git history; retained scoped
results and known failures are in [verification history](verification-history.md).

## Current deployment strategy — 30 December 2026

This section supersedes conflicting historical sequencing and infrastructure
assumptions below. The initial deployment compatibility changes are committed on
`preprod` at `970011fb7ae92b96285951cc3592a6e4ce11dd7b`; the current source also
includes the separately reviewed auth-key compatibility commit `2eedf35b`. The
initial images are built and scanned. Read-only VM checks have confirmed SMTP
STARTTLS, Keycloak discovery, database login and the available port; MinIO
object operations remain untested under the read-only limit. The replacement
images from `2eedf35b` were transferred and loaded. User-provided VM output showed
the database migrated through `0065_vm_attachment_limit`, both Compose services
healthy and HTTP 200 on port 8080. This establishes internal readiness only; public
proxy access is confirmed by the ministry; successful SSO and first Admin login
remain pending.

The latest decision makes Ministry SSO the sole VM sign-in method. This source
slice disables local password login, OTP, invitation acceptance and password
recovery in VM runtime while retaining those flows for local development and
staging. It does not change business roles, permissions or other account
administration. The December 28 dual-login decision below is superseded for VM
authentication only. The user authorized source commits on 30 December; no new
image is built or deployed by this slice.

The user-provided live backend log shows repeated callback outcomes: `invalid`
and `denied`, with no successful login in the supplied excerpt. `invalid` is the
generic callback outcome for authentication errors not mapped to a more specific
result, which can include a failed or expired browser-flow check. `denied` means
the verified identity failed SIGRE's identity/access contract. The events do not
include safe sub-reasons, so they do not identify which claim was absent or
misplaced. No token contents should be logged. After this source change is
reviewed and released, a real SSO retry remains necessary to verify the claim
placement and callback/session behavior.
Preserve SSO and the
four-role release (Admin, Agent, Supervisor, Validator). Modular permissions,
GS/Observateur/PTF access, the new dashboard and inherited broad-test repairs
remain deferred. Preserve unrelated changes and the existing backend virtualenv.

### SSO login candidate verification — 30 December 2026

Final source checks before the two authorized commits:

- Backend: `python -m pytest tests/auth/test_sso_journey.py tests/auth/test_ministry_identity.py tests/core/test_vm_settings.py -q --tb=short`
  passed **102 tests**, with one existing TestClient deprecation warning, against
  a disposable local PostgreSQL 17 database. Earlier runs exposed stale error
  expectations and inconsistent test cookie/origin setup; those were corrected
  and all three files were rerun together. No ministry services were contacted.
- Frontend: `npm run test:unit -- --run src/pages/Auth/index.test.jsx src/App/sso-navigation.test.jsx src/helpers/RestClient/rest-client-adapter.test.js`
  passed **30 tests**. Changed backend Ruff checks and `git diff HEAD --check`
  passed. These are focused checks, not a full repository suite.
- Browser: actual login rendering captured at 1852×1014 and 390×844 with a
  synthetic anonymous SSO-only session response. No sign-in or email was sent.
  The composition follows the supplied inspiration; the existing branded rail
  is reused, so this is not a claim of pixel-identical artwork.
- Independent source review found no remaining blocking finding after the
  response-reference and isolated test-policy corrections. Live SSO acceptance
  remains pending the next release and ministry-account retry.

Tested backend/frontend diff SHA-256 (relative to `ba98cf8a`):
`9844a73f89dd0602e32c590bd2fd3c17f4b610c4ecb0e71e4aa4b76def0d8ff2`.
No image build, push, VM change or first-admin invitation was performed.

### Ministry ownership and need-to-know approach

The user confirms that this is a new VM supplied with the ministry's standard
infrastructure settings. The ministry has supplied the SMTP `extra_hosts` mapping,
manages HTTPS termination and certificates, and will handle the proxy follow-up
after we provide the HTTP port. The ministry considers the supplied information
sufficient for deployment; this is their infrastructure responsibility. Treat their
confirmed settings and directions as the integration contract, not as defaults to
replace with our preferred practices.

- Adapt SIGRE to the confirmed contract. If a project-imposed restriction conflicts
  with it, trace the restriction, record any concrete recommendation or consequence,
  and plan the requested change within the user's authorization. Do not present an
  optional recommendation as a ministry requirement or require the ministry to change
  its infrastructure merely to match our preferences.
- Check the repository, supplied instructions and available read-only VM evidence
  before asking the ministry. Ask only for information that is necessary to resolve a
  demonstrated blocker and cannot be determined within our responsibilities. Optional
  questions and uncertainty must not stop independent work. Ministry assurances are
  accepted as their direction; report actual test results separately.
- The candidate publishes HTTP port 8080 on VM interfaces for the ministry handoff.
  Host port availability was confirmed read-only; communicate the port and let the
  ministry handle its proxy follow-up. Do not make proxy topology or
  source-IP details prerequisites. Original visitor addresses are not taken from
  arbitrary proxy headers; note the effect on rate limits if it matters during testing.
- The user has authorized the application to use the ministry-confirmed PostgreSQL
  mode. VM inspection remains read-only: no VM configuration changes, activation,
  migration, email sending or MinIO object writes are part of this source change.

### Plan to build and activate the ministry release

This is the work plan for the locally authorized candidate and future releases.
VM transfer, migrations and activation are separate manual operator steps. Use the standalone
[managed-environment deployment skill](../skills/managed-environment-deployment/SKILL.md)
for this work. The December 30 package was transferred and its images loaded on the
VM; the user later loaded the replacement images and activated Compose. The older
December 28 images were also removed. Subsequent helper runs are not a push trigger;
they require an explicit manual invocation after the relevant branch is pushed.

1. **Complete pre-build VM checks.** Complete within the user's read-only limit.
   SMTP hostname mapping and verified STARTTLS passed; Keycloak discovery passed;
   Vault settings and the auth-key encoding were inspected without printing values;
   PostgreSQL login and `SELECT 1` passed with the ministry's mode; port 8080 had no
   listener. MinIO bucket/versioning metadata returned `AccessDenied`, while the
   ministry separately confirmed SIGRE read/write access. No object operation or
   email was performed. No further pre-build VM check is currently available under
   the read-only restriction.
2. **Adapt the candidate to the ministry contract.** Complete in source. The
   gateway publishes internal HTTP on port 8080, Vault `gateway_address` is no
   longer required, and SIGRE uses `DB_SSLMODE=disable` without a PostgreSQL CA
   mount. The auth-key validator now accepts the ministry's canonical Base64 key
   and preserves hex compatibility; Base64 is converted only at the internal
   policy boundary. PostgreSQL traffic is unencrypted; this consequence and the
   general verified-TLS recommendation remain documented.
3. **Freeze and verify the candidate.** Complete. The full candidate was reviewed
   independently, corrected findings were returned to the same reviewer, and the
   initial December 30 changes were committed at
   `970011fb7ae92b96285951cc3592a6e4ce11dd7b`. The auth-key compatibility change
   was separately reviewed, corrected and re-reviewed, then committed and pushed
   to `preprod` as `2eedf35b`. This is the current replacement-image source.
   Focused settings checks passed (44 passed, one known host-stalled test
   excluded), with Ruff and diff
   checks passing. The initial `970011fb` backend and replacement backend both
   report migration head `0065_vm_attachment_limit`.
4. **Build a two-image offline release.** The initial package is complete and was
   transferred and loaded, but predates the auth-key compatibility change. The
   replacement package from `2eedf35b` is built at
   `/tmp/sigre-release-20261230-2eedf35b`. Both exact `linux/amd64` image archives
   passed the pinned HIGH/CRITICAL Trivy gate with zero findings. Image labels,
   migration head, synthetic Base64-key acceptance, Compose syntax and gateway
   Nginx syntax passed local checks. The package checksums pass. It was transferred
   and loaded. The user's later output confirmed migration head
   `0065_vm_attachment_limit`, healthy containers and HTTP 200 on port 8080.
5. **Prepare the real operator procedure.** The manual helpers are implemented in
   `scripts/prepare-vm-release.sh` and `scripts/deploy-vm-release.sh`, with the
   operator contract in `deploy/vm/README.md`. The older production engine remains
   separate because it assumes packaged PostgreSQL and local HTTPS files. The
   optional GitHub candidate build/publication job is gated by the repository
   Actions variable `SIGRE_RELEASE_CANDIDATE_ENABLED`; only the exact value `true`
   enables it, while ordinary CI tests still run. This job does not deploy to the
   VM. The local helper is always manually invoked and is not triggered by commits
   or pushes. Review and verify this helper candidate before using it. It applies migrations with the
   Vault-backed database URL, scans the exact archives using CI's pinned Trivy
   HIGH/CRITICAL gate, and has no automatic database rollback or extra backup gate.
6. **Transfer and activate.** After the helper candidate is reviewed, the user
   manually runs it on the pushed `preprod` or `prod` branch, verifies the printed
   checksum after transfer, then runs the packaged helper on the VM. The helper
   confirms the target environment, applies migrations, starts backend and gateway,
   and checks health at internal HTTP port 8080. The user communicates port 8080 to
   the ministry; the ministry owns proxy routing and public HTTPS. A first Admin
   invitation is a separate step and must not be sent without telling the user
   first. Real SSO and MinIO object operations remain separate verification steps.

The plan assumes the ministry supplies the managed infrastructure; it does not
require an additional proxy location or source-IP question to continue independent
work. The initial images were transferred and loaded, then removed. Replacement
images with Base64 auth-key support are running internally. Real SSO login, public
proxy access and object-level MinIO operations remain untested.

### Authorization and evidence boundary

- VM checks are **read-only**. The user's latest correction overrides the supplied
  proposal for MinIO write tests: no uploads, overwrites, deletes, test files,
  or other object writes are authorized. Do not send email. The user separately
  authorized migration and service activation; their command output is recorded
  above. Local disposable tests remain separate from ministry data.
- Provide complete, targeted commands for the user to execute on the VM. Record
  actual returned results; do not infer a pass from a ministry assurance. Read-only
  service checks may authenticate and generate service audit records.
- Never display secrets, raw Vault records or secret-bearing exceptions. Do not
  modify ministry-managed infrastructure. Ask only about a demonstrated blocker after inspecting
  available evidence and the ministry's supplied directions.
- PostgreSQL integration does not block independent SMTP, gateway, settings or
  storage checks. The candidate follows the confirmed database mode; basic VM
  database login passed. User-provided output later showed both services healthy
  and HTTP 200 on port 8080; public access and real login remain unverified.

### Ministry answers and outstanding verification

| Area | Confirmed direction / prior evidence | Next work and limit |
| --- | --- | --- |
| SMTP | Ministry supplied `mail.justice.bj:172.17.57.96`; Vault supplies text `"true"` on port 587. | VM read-only check passed hostname mapping and verified STARTTLS on port 587. No authentication or email sending was attempted. |
| HTTP/HTTPS | Ministry owns public HTTPS and certificates; internal SIGRE HTTP should use port 8080 if available. | Initial VM check found no listener. After user-started Compose, their output showed HTTP 200 on port 8080. Public proxy follow-up remains with the ministry. Keep backend private, public HTTPS origin, secure cookies, CSRF and SSO callback behaviour. |
| MinIO | Ministry confirms SIGRE has read/write access. Earlier bucket and versioning inspections returned `AccessDenied`. | Current read-only inspections also returned `AccessDenied` for bucket and versioning metadata. This does not establish whether object reads/writes work. No object operation was attempted because writes/test files are not authorized. Record the ministry confirmation; do not ask again for the same access confirmation. Versioning remains unverified. |
| `gateway_address` | Ministry requests removal of the Vault dependency; previous value was not a plain IP address. | The candidate removes the Vault field and uses the fixed private Compose gateway address. Local gateway checks reject spoofed forwarded headers. VM proxy routing remains for the ministry after port 8080 is communicated. |
| `auth_key` | The VM check found the Vault value is canonical Base64 decoding to 32 bytes. The previous image only accepted lowercase hexadecimal. | The replacement validator accepts canonical standard/URL-safe Base64 of at least 32 decoded bytes and retains hex support. The replacement package was loaded and the app started; no secret was displayed. |
| SSO | Earlier configuration/callback checks and Keycloak discovery passed from the VM. | Discovery passed; preserve the public HTTPS origin, secure cookies and callback path through proxy setup. Client-secret acceptance, real login, roles and sessions remain untested. Discovery is not end-to-end acceptance. |
| PostgreSQL | Ministry confirms `DB_SSLMODE=disable`, TLS disabled and app/database on the same VM. | Current candidate used Vault settings to connect and run read-only `SELECT 1` successfully. It uses `sslmode=disable` and has no CA mount dependency. PostgreSQL traffic is unencrypted. The security guide retains verified TLS as SIGRE's general recommendation. |

### Previous sequencing (superseded)

The prior strategy called for investigating PostgreSQL without changing its
connection mode and described PostgreSQL settings as unchanged. That was the
state before the user authorized SIGRE to follow the ministry's confirmed
`DB_SSLMODE=disable`. The current strategy above replaces that restriction and
defines the local build, review and handoff steps. Earlier VM checks and later
operator activation remain subject to the read-only boundary and explicit
authorization recorded above.

### Candidate progress and verification

Implemented: backend SMTP host mapping; text `"true"` on port 587 maps to verified
STARTTLS; internal HTTP gateway on VM interfaces at port 8080 with public HTTPS
origin unchanged; Vault `gateway_address` dependency removed in favour of the
fixed private Compose gateway address; Vault-provided PostgreSQL mode follows
`DB_SSLMODE=disable`, with PostgreSQL CA mount removed. Legacy local rehearsal
retains its explicit TLS image target.
The already-deployed replacement package contains a one-off diagnostic script
for checking auth-key format, SMTP and MinIO without sending mail or performing
object operations. It is not committed to the branch. Future releases use the
manual release helpers described in the VM deployment guide.

Evidence for the working tree based on `2cff1d76` (30 December):

- Host focused run after PostgreSQL mode and binding changes: **72 passed, 1
  deselected** across VM settings, client address, SMTP, Keycloak OIDC and
  diagnostic-script tests. The existing application-composition test stalled in
  the host runtime; it was excluded from this host run, not passed. Executed from
  the backend directory with the existing project virtualenv:
  `/home/yoann/Documents/Projects/mjl-dolibarr-poc/backend/.venv/bin/python -m pytest tests/core/test_vm_settings.py tests/auth/test_client_address.py tests/auth/test_mail_smtp.py tests/auth/test_keycloak_oidc.py ../scripts/tests/test_vm_service_checks.py -k 'not application_selects_shared_minio_storage_without_changing_default' -q --tb=short`.
- Container focused run after those changes: **71 passed**, including that
  application-composition test, using current backend source mounted read-only in
  `mjl-backend:20261228-a014a1a2`, network disabled. Command:
  `python -m pytest tests/core/test_vm_settings.py tests/auth/test_client_address.py tests/auth/test_mail_smtp.py tests/auth/test_keycloak_oidc.py -q -p no:cacheprovider --tb=short`.
- One-off read-only diagnostic tests ran before commit and remain out of the branch
  per the repository deployment lesson; fakes expose no object-write or email-send
  methods and verify checks continue after a denied inspection.
- Gateway integration after default host binding changed to `0.0.0.0:8080`:
  `python -m pytest scripts/tests/test_vm_ministry_gateway.py -q` **1 passed**
  with disposable local containers. Current mounted Nginx configuration
  preserves callbacks, relative redirects, headers and maintenance handling and
  rejects spoofed forwarding. This uses existing images, not rebuilt release artifacts.
- Ruff check and format check passed for the six changed Python files.
- Independent source and standards reviews found no remaining blocking findings;
  documentation findings were corrected and re-reviewed. Review is not live acceptance.

Built-artifact checks: backend import and ministry PostgreSQL mode parsing passed;
the backend reports migration head `0065_vm_attachment_limit`; the built gateway
passed Nginx configuration and `/login`/HSTS checks over an isolated local Docker
network. The packaged Compose file validated; both exact archives passed the pinned
Trivy HIGH/CRITICAL gate with zero findings. `sha256sum -c SHA256SUMS` passed.

VM checks completed against the December 30 image: SMTP STARTTLS passed, the
PostgreSQL login and read-only `SELECT 1` passed, Keycloak discovery passed, and
port 8080 had no listener. MinIO bucket/versioning metadata checks returned
`AccessDenied`; the ministry separately confirms object read/write access, and no
object operation was attempted. The old image rejected the ministry's Base64
`auth_key`, which the replacement code now supports.

The user's later output shows the replacement package loaded, migrations at
`0065_vm_attachment_limit`, healthy backend and gateway, and HTTP 200 on port
8080. The ministry's public proxy, first Admin login and real SSO login remain
unverified. Any MinIO
object-level validation would require an authorized write test; the ministry's
read/write confirmation is the current evidence.
Until visitor-IP handling is established, rate limits group visitors by the
ministry proxy address. Public secure-cookie and real SSO behaviour remain
end-to-end checks after proxy routing. The December 30 replacement release is
running internally. Broad-suite repairs stay deferred.

### PostgreSQL investigation findings

The initial mismatch is resolved in the current candidate. Before this change,
`_database_url` in `backend/app/core/vm_vault.py` and the normalized validator in
`backend/app/core/vm_settings.py` required `verify-full` and a fixed CA path, while
Compose mounted that CA file. The candidate now accepts only the ministry-confirmed
`DB_SSLMODE=disable` and omits the CA mount. It does not claim TLS protection for
the PostgreSQL connection.

Git commit `b42523ffc90e3f1c2b6ebd1e8fe84d71f4378968` (16 December),
“Integrate VM Vault settings with verified PostgreSQL TLS”, introduced this
boundary while replacing the earlier private Compose database assumption.
The historical adapter-review section below records the rationale: authenticate
the database server and reject incompatible settings rather than silently alter them.
[Security](security.md) records a broad contractual PSSIE/encryption objective
(`CLIENT-SEC-01`) and the project's proposed `MJL-SEC-10` control. The inspected
repository does **not establish an external requirement or approved ADR mandating
this exact mode and CA path for a same-VM connection**. Tests establish implemented
behaviour, not ministry approval or the applicability of a specific standard.

The ministry confirms same-VM hosting; an earlier endpoint probe accepted TCP
and returned no TLS support. The final container route and database listen address
remain unverified. Same-device hosting does not establish those details. The
ministry explicitly directs SIGRE to use its existing non-TLS mode, so the
application follows that setting. The result provides no encryption in transit on
the database connection. The broader project security baseline still recommends
verified TLS where the managed service supports it; it is documented as a
recommendation for this deployment, not an instruction to the ministry to change
its service.

The durable lesson is to distinguish parser incompatibilities, service activation
and denied inspection from proven runtime failure. No write access is inferred
from a read-only MinIO pass, and no SSO acceptance from discovery alone.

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

## 2. Integrate the existing ministry Keycloak service

Updated 2026-12-17. VM settings load the existing Keycloak record. A standalone
OIDC client now implements discovery, authorization URL construction with PKCE,
code exchange, signed identity validation and refresh. The local browser login,
account enrollment, session renewal and logout journey is implemented and tested.
Live SSO remains disabled while the ministry identity resolver is unset. No VM
action has occurred. The user confirmed that the actual ministry role names are unavailable.
Outcome: primary ministry login with secondary password/email-code login. Adapt our
app to the existing service; do not change Keycloak clients, roles or policies.
No provider framework, role-management console or background polling job.

### Contract and evidence

- Standard login is independent: Keycloak disablement does not disable an enabled
  local account or its sessions. Local roles remain app-managed. This replaces
  the previous five-minute cross-login restriction.
- SSO uses the ministry's application-access role and exactly one recognized
  business role. Partners remain excluded; Admin SSO is optional. Both routes
  preserve resource isolation, immutable approvals and no-self-validation.
- The [client guide](../ressources/guide-sso-keycloak.pdf), sections 3.3–3.5,
  specifies a base role `[appname]`, business roles `[appname]_[code_du_role]`,
  optional `users_[code_entite]` roles and backend confidential-code login.
  Missing base access requires an access-denied page. Organization roles must
  not silently broaden SIGRE project/activity permissions.
- Section 4.5 specifies short-lived tokens (5–15 minutes), renewal and server-side
  token storage. Respect actual provider lifetimes, without separate five-minute
  polling. Actual role-removal, disablement and logout behavior needs testing.
- VM checks confirmed readable `KEYCLOAK_URL`, `KEYCLOAK_REALM`,
  `KEYCLOAK_CLIENT_ID`, `KEYCLOAK_CLIENT_SECRET`, `KEYCLOAK_REDIRECT_URI`.
  They did not confirm successful login, exact roles or token claim locations.

### A. Verify the supplied contract and establish separate account types

#### Integration checkpoint — 2026-12-17

Source: `ressources/guide-sso-keycloak.pdf`, version 1.0, sections 3.2–3.5,
4.5 and 6–7; current application code and the user-reported VM checks above.
This checkpoint used local files only, without contacting the VM or Keycloak.

| Topic | Evidence and consequence |
| --- | --- |
| Login approach | Section 3.5 supports a confidential backend client. FastAPI owns the code exchange and secrets; React uses an app cookie. The section 3.4 public-SPA example is not a reason to put tokens or the client secret in React. The supplied secret supports this choice but does not prove the client's enabled flow. |
| Vault settings | The five Keycloak fields were readable. `vm_vault.py` and `vm_settings.py` now load them. Their actual callback compatibility and live client authentication remain unverified. |
| Protocol | `keycloak_oidc.py` supports discovery, code exchange and renewal with signed identity checks. It now feeds the local browser journey; the production claim adapter remains unset. |
| Accounts | Migration `0062` and credential guards implement separate login types, shared email uniqueness and passwordless Keycloak accounts. Migration `0063` now binds issuer/subject and enrolls authorized SSO accounts. |
| Permissions | Sections 3.3.1–3.3.2 require base access plus business roles, but supply naming examples only. `keycloak_contract.py` accepts an explicitly supplied mapping and a normalized `roles` list; it does not establish the ministry's claim format. |
| Sessions | `AuthService.context()` checks local validity and SSO authority. Middleware renews expired provider authority before protected work; standard sessions stay independent. |

**Minimum missing access contract:** the exact existing base-access role; the
existing Keycloak role corresponding to each of Agent (`AGENT_SAISIE`),
Supervisor (`AGENT_VERIFICATEUR`), Validator (`VALIDATEUR_DEFINITIF`) and Admin
(`ADMIN_PLATEFORME`); where those roles are delivered (which token/response and
which field); and whether the delivered email is verified/trusted. These are
names and structural facts, not passwords or complete tokens. The five service
settings cannot answer them. Section 3.3 normally asks the supplier to submit
roles for DSI creation; our instruction is to adapt to existing configuration,
so request its existing mapping, not new roles or provider changes. If one of
the required roles has no existing equivalent, report that mismatch explicitly.

**What can be verified without changing ministry configuration:** a later,
user-run read-only discovery check can establish issuer, advertised code/PKCE
support, signing keys and endpoint URLs. It cannot establish client-specific
redirect registration, effective roles or trustworthy email. An existing
authorized user's browser login can verify the callback and show that user's
role/email fields, with explicit authorization and redacted observations only.
One user's response cannot establish the mapping for all four business roles;
the remaining names require DSI confirmation or authorized observations.
App client credentials are not that person's login. Do not use directory
enumeration or create a ministry user.
A temporary user-run discovery check is prepared in the ignored
`.local/vault-check/keycloak_check.py`, with transfer/run commands in that
folder’s README. It reads only the existing Keycloak Vault record, checks public
HTTPS discovery and compares the supplied callback with the current app route.
Four mocked checks passed (matching/different callback, sanitized HTTP failure,
missing secret). The user subsequently ran it on the VM: discovery returned 200
for `https://pprod-authenticate.justice.bj`, realm `TESTAD`, client `finex`, with
callback `https://pprod-finex.justice.bj/auth/callback`. Issuer, code flow, S256
and HTTPS endpoint checks passed. This does not validate client credentials,
registered redirects, user roles or email trust. Before startup, verify that
`application.app_base_url` is `https://pprod-finex.justice.bj`; its actual Vault
value has not been checked.
The browser-login inspection is not yet prepared: first verify and serve the
existing callback securely. Do not enable the app with guessed roles or build a
parallel login receiver. The existing role contract may instead be supplied by
DevOps; the guide’s examples do not establish SIGRE’s role names.
The diagnostic and commands received a separate read-only review before use.

**Implemented local boundary:** one SSO journey,
covering primary login action → ministry redirect → callback → authorized
account/session → renewal → logout. Use synthetic roles and identities in tests
only. Do not ship a guessed mapping or enable live SSO without the verified
access contract. Missing role mapping leaves standard login available and SSO
unavailable; it must never create an account or grant a default role. Existing
mandatory Vault/database configuration checks still apply at startup.
The final claim adapter and mapping can be completed once the missing facts
arrive; until then local tests demonstrate our flow, not ministry compatibility.

Progress: VM settings now validate the five Keycloak fields and expose the
validated record to the VM application factory. Standard login remains unchanged.
The role-independent protocol client is tested with synthetic identities and
locally generated signing keys. The exact base role, four business role names
and their claim location remain external inputs; none is inferred from examples.
An existing authorized ministry account can be used for the later browser check.
Do not create ministry users or require a new account for local implementation.

Use the guide and user-run read-only VM checks. Verify discovery/issuer, supplied
callback and client flow; use an existing authorized account to inspect the required
role structure. Never print secrets or complete tokens, guess role prefixes or
scan unrelated clients. Record the existing base role, four business mappings
and claim source without credentials. If the client cannot support the backend
flow, explain the mismatch before changing our architecture; do not assume a
Keycloak configuration change is available.

The user confirms no existing accounts on the target VM. Use two mutually
exclusive account types, `keycloak` and `standard`, with one stored business role
per account and normalized email uniqueness across both types. A Keycloak account
is identified by the stable issuer/subject pair, not by email alone. No account
linking, merging, conversion or role-per-login model is needed.

On the first valid SSO login, create the Keycloak account from verified identity
and the required base role plus exactly one supported business role. No local
password or email OTP is created. Reject an email already owned by another app
account, including during later email changes; never take over that account.
Verify that the supplied identity provides a trustworthy email suitable for this
rule; missing/untrusted identity data denies enrollment, rather than changing the
ministry configuration. Do not import or search the whole ministry directory.

Standard accounts retain the existing invitation/password/OTP process and cannot
reuse an email already registered in SIGRE. Keycloak accounts cannot acquire
standard access through invitation, password reset or account administration.
The primary/secondary distinction is a login choice, not automatic fallback.
Same-email uniqueness applies to SIGRE's registered accounts, not the entire
Keycloak directory. It cannot prove two different emails belong to different
people; do not claim it supplies global person deduplication.

Migration `0062` has replaced the former password requirement for every active
account with account-type-specific constraints, without inventing passwords.
Existing staging users remain standard accounts with their roles and credentials.
Resource assignments and audit continue to reference the existing user ID.
Persist the current validated Keycloak role on SSO enrollment/renewal; do not
allow local role editing for Keycloak accounts. Role changes must invalidate
stale SSO sessions and update assignment/reviewer eligibility consistently,
without rewriting historical decisions. Standard-account roles remain local.

### B. Implement one complete login path

Account-separation slice (implemented 2026-12-17; verification below): migration
`0062_account_login_types` adds an immutable login type, defaulting existing and
invited users to `standard`. Database constraints keep
Keycloak users passwordless and exclude Partner SSO; the existing normalized
email uniqueness applies across both types. Guard local login, invitations,
password recovery and local role changes for Keycloak users. Preserve standard
credentials/session proofs and existing resource IDs. No SSO enrollment, identity
linking, role guesses or client execution is part of this slice. Verify migration
preservation, cross-type credential rejection and email collisions using isolated
PostgreSQL, refresh fresh/restored schema fingerprints, rerun affected auth flows,
then obtain independent review. No new public account-creation API is needed.

The steps below form one delivery boundary, not separately usable login slices.
Reuse the completed settings, protocol client and account-type constraints.

1. Bind verified provider identity to the observed access contract. Extract only
   the relevant application's roles from the confirmed response, then reuse the
   role check. Do not treat a decoded, unverified access token as authorization,
   assume roles are in the ID token, or infer a role prefix from the client ID.
   Service/application settings remain in Vault; test mappings remain test-only.
2. Add login-start and callback handling beside existing auth routes, using
   authorization code, PKCE S256, state, nonce and maintained OIDC validation.
   Validate signature, issuer, audience, expiry and exact callback; reject replay
   and arbitrary return URLs. Reuse opaque cookies, CSRF, rate limits and audit.
   Provider tokens never reach React, browser storage or logs.
3. Add only external-identity and SSO-session persistence required
   by A. Enforce email and issuer/subject uniqueness in the database, including
   concurrent first logins/invitations. Reuse stored `User.role` consistently in
   session responses, guards, transactional authorization, assignment lists,
   reviewer eligibility, notifications and audit. Use additive migrations and update schema-integrity checks;
   preserve staging history. No automatic migrations at startup.
4. Renew SSO tokens when needed during active use, respecting provider expiry
   and app session limits. Re-evaluate roles on renewal; deny SSO access when
   renewal fails or roles become absent/ambiguous. Protect stored refresh tokens,
   serialize concurrent renewal and clear credentials on logout. A valid local
   cookie alone must not extend expired SSO authority. Standard login does not
   contact Keycloak and remains usable during a Keycloak outage.
5. End the app session on logout and integrate the provider logout supported by
   the existing client. Do not assume configured back-channel notifications or
   promise immediate revocation. Measure actual access-removal behavior.
6. Present ministry login as the primary action and standard login as the
   secondary choice, with denied/cancelled, email-conflict and unavailable states.
   Preserve standard login/OTP for standard accounts. Use existing design,
   localization and accessibility conventions; no new dashboard.

Integrate these changes through existing `webapi/authentication.py`, the auth
controller/session checks, User/Context persistence and the Auth page. Keep
provider calls outside database transactions and recheck account/session state
before granting access. Match routing to the supplied exact callback, including
Nginx and rate-limit coverage; do not silently substitute the path in our tests
for the client's value. Callback codes/tokens must not enter access logs or
browser storage. Do not broaden CORS/CSP merely to copy the guide's SPA example.
Record any difference from the guide's security-header and silent-SSO checklist
for DSI acceptance; do not claim backend renewal alone proves that acceptance.

#### Journey implementation — 2026-12-17

The browser routes, UI, enrollment and renewal are implemented locally. Production
still supplies no identity resolver, so missing role/email evidence cannot grant
an account or enable ministry login. The callback must equal `app_base_url` plus
`/auth/callback` or the legacy `/api/v1/auth/keycloak/callback`. The VM gateway
internally routes the former to the existing API handler, preserving query
parameters and the external redirect URI for the token exchange. No ministry
configuration change is required for this route adaptation.

Renewal retains the existing app session ceiling and provider token expiry. A
role/email change increments the user version and invalidates every existing
session, including the renewing one. Its 401 response clears the browser’s old
role and protected cache; a fresh login receives the updated identity. Concurrent
renewal returns a short retry response instead of reusing a refresh token. Session
verification retries only that response within its existing ten-second deadline. Failure closes access and
clears the cookie so the person can sign in again. No five-minute polling is added.

Provider logout uses the discovered HTTPS end-session endpoint and client ID only,
after confirmed local logout. Keycloak may request confirmation; no token is sent
to React, no return URL is invented and no global logout guarantee is claimed.
If discovery has no logout endpoint, only local logout is available. Real logout,
role-removal timing and client compatibility still require an authorized ministry
browser check. The backend flow does not implement the guide's SPA iframe checks.

Migration `0063` refuses downgrade when identity bindings exist. Refresh tokens,
login nonce and PKCE verifier are encrypted using a domain-separated key derived
from the existing `auth_key`; retain that key for recovery. Key replacement forces
reauthentication rather than silently creating new credentials. Nginx API error
logging is suppressed because it can include callback codes in query strings;
backend safe error reporting remains enabled, and access logging remains off.

### C. Verify and deliver

Local verification on 2026-12-17, working candidate based on `209d3625`:

- From `backend/`: `.venv/bin/pytest -q tests/auth/test_keycloak_oidc.py
  tests/core/test_vm_settings.py` — 44 passed, one existing Starlette/httpx
  deprecation warning. The sandboxed attempt timed out in `TestClient.__enter__`;
  the complete rerun outside the sandbox passed in 3.02 seconds. Neither run
  contacted ministry services or used real credentials.
- Targeted Ruff and mypy checks cover the protocol module; `git diff --check`
  checks the pending diff. Independent spec and standards reviewers inspected
  the actual code and reran focused tests, with no blocking protocol findings.
- Review fixes restore raw-secret redaction assertions and test HTTPS rejection
  with otherwise complete Keycloak settings. No new ministry test user is needed.

Account-separation verification, same working candidate plus migration `0062`:

- Dedicated disposable PostgreSQL 17.11, loopback only; no client services or
  shared development database. `.venv/bin/pytest -q tests/auth/test_account_types.py`
  — 6 passed, including preserved credentials, cross-type email collisions,
  local credential rejection, upgrade/downgrade and destructive-downgrade refusal.
- `.venv/bin/pytest -q tests/auth` — 258 passed, 24 skipped, 4 failed before
  test corrections (551.01s). Three historical migration tests wrongly tried
  downgrading through the existing irreversible `0058`; one schema assertion
  omitted the existing optional error `fields` property. Corrected the fixtures
  and assertion, without changing application behavior or weakening protections.
- Affected-file rerun: `.venv/bin/pytest -q tests/auth/test_profile_migrations.py
  tests/auth/test_access.py tests/auth/test_auth.py` — 30 passed, 1 failed due to
  a missing synthetic row version. After fixing that fixture,
  `.venv/bin/pytest -q tests/auth/test_profile_migrations.py` — 2 passed (6.74s).
  The whole auth suite was not rerun after these test-only corrections. Skips
  retain disabled Admin role-change cases; deprecation warnings concern
  Starlette/httpx and OpenAPI validation.
- Fresh `alembic upgrade head`, PostgreSQL `pg_dump -Fc`/`pg_restore --exit-on-error`
  into another empty disposable database, and actual `environment_verified`
  calls accept both schemas. Manifest SHA-256 values are `393c0232…b13` (fresh)
  and `9d8a10c8…bad34` (restored). These are historical migration-0062 values;
  the current integrity allowlist uses migration-0063 values recorded below.
  Removing the new credential constraint is rejected by the runtime check.
- Targeted Ruff and mypy pass. Independent read-only security and migration
  reviews inspected code, manifests and corrections; security review reran the
  six account tests and the updated migration test. No blocking findings remain.

Historical migration tests must construct their intended predecessor directly
in an isolated database; later irreversible migrations cannot be used as their
setup downgrade path. Existing standard session proofs remain unchanged.

Remaining live integration: confirm the existing ministry role/claim/email
contract, implement its exact adapter and verify supplied callback compatibility.
The local journey above is implemented. No image has been rebuilt, transferred
or started in this slice.

Use disposable local data/identities with teardown. Cover successful SSO,
invalid/replayed callback, missing base role, conflicting/unknown business roles,
expiry, renewal, logout and outage. Check resource isolation and no-self-validation
for both account types, concurrent sessions and role changes that leave standard
accounts untouched. Cover first SSO enrollment, email collisions in both signup
orders and later updates, concurrent enrollment, forbidden cross-type login/reset,
assignment/reviewer eligibility and notification recipients after role changes.
Run focused standard login/OTP/recovery, bootstrap and staging regressions.

Use an existing authorized ministry account for client-connected callback,
role, renewal and logout checks. Exercise disablement and role changes locally;
perform these against ministry accounts only with explicit DSI authorization.
Record observed access-removal delay when authorized. Without a live login check,
record an external verification gap; local tests are not ministry acceptance.
Do not create ministry users, edit provider configuration or enable public access.

Rebuild verified backend/gateway archives after implementation, record source and
image identity and transfer via SSH when authorized. The previous package cannot
acquire SSO from Vault changes alone. No deployment or commit is authorized by
this planning task.

#### Journey verification before review corrections — 2026-12-17

Candidate: uncommitted `preprod` working tree based on `209d3625`; SHA-256 of the
sorted per-file hashes/names for its 33 changed backend/frontend files:
`c3a2a9db4cd694a36e1485537f384abfe0f0f86b72b4644b524360f5bbab6bfb`.
No client credentials or services were used. PostgreSQL 17.11 ran in an isolated
loopback-only container; every test used disposable data with teardown.

- Backend focused protocol/account/journey run: 37 passed before the final
  logging and assignment checks. Final `.venv/bin/pytest
  tests/auth/test_sso_journey.py tests/auth/test_security_logging.py -q` —
  25 passed (65.57s), including role/email rejection on renewal, concurrent refresh,
  expired-cookie recovery, protected-endpoint role changes and SSO assignment.
- Broad `.venv/bin/pytest tests/auth tests/core/test_vm_settings.py -q` —
  313 passed, 24 skipped, three existing deprecation warnings (639.34s). Skips
  retain tests for the deliberately disabled Admin role-change API. This run
  started before the final SSO-only logging/test corrections; the final affected
  files were fully rerun above. It is not a full-backend or live-provider run.
- Frontend: `npx vitest run src/App/sso-navigation.test.jsx
  src/pages/Auth/index.test.jsx` — 22 passed. Covers primary/unavailable SSO,
  denial feedback, authorization navigation, failed-start retry, local logout
  confirmation before provider navigation and unchanged standard logout.
- Broader UI command `npx vitest run src/pages/Auth/index.test.jsx src/App/
  src/context/AccessProvider.test.jsx` — 69 passed, two failed. Both upload-control
  failures in `state-handling.test.jsx` reproduce on an untouched `209d3625`
  archive; they are existing verification debt, not a green full UI suite.
- Adjacent planning checks: current reviewer-created brief workflow passes.
  Three older assignment/role-change cases and one cross-year draft fixture fail
  identically on untouched `209d3625`. They expect access to private Agent drafts,
  omit a now-required amount, or omit the 2028 PTA. These unrelated fixtures were
  not rewritten in the SSO slice. The new SSO assignment test uses an authorized
  reviewer-created brief and confirms 404 before assignment, then editable access.
- Fresh migration and `pg_dump -Fc` / `pg_restore --exit-on-error` into another
  empty local database pass the actual runtime schema check. Manifest hashes:
  fresh `100cae2e2d723c7512b15ff3587e4a5dc7c2aa94737568725d4f9da35478a39e`,
  restored `7860e661d0c1722de8a387d77a7efdaa1dbb0d2bce2653b5452b3e524111c0a0`.
  The restored check concerns schema compatibility, not a complete recovery drill.
- Changed Python files pass Ruff; `mypy AppMain app` passes (224 files).
  Changed UI files pass ESLint and focused Prettier checks; `npm run build`
  passes with the existing chunk-size warning. `git diff --check` passes.
- Nginx `-t` passes with the edited config mounted into the existing local
  `mjl-gateway:vault-correction-20261216` image, a disposable certificate,
  no network and writable temporary directories. An initial harness attempt
  lacked `/var/lib/nginx/tmp`; adding the Compose-equivalent tmpfs fixed it.
  No new Docker image was built and no server was started.

Independent security and structure reviewers inspected requirements, actual
changes, surrounding code and evidence. Corrections clear expired/consumed cookies
without ending a valid session on callback replay, fail closed on incompatible
callbacks, and verify navigation, role-based endpoint access and resource scope.
Routine SSO activity uses bounded security output; enrollment/identity changes
retain atomic audit. No new architecture or ministry configuration change was
needed. Existing baseline test debt and live integration gates remain explicit.

### Readiness and independent review

The complete local journey is implemented and tested using synthetic
provider responses. Finishing the real claim adapter and enabling live login
depend on the access contract in A. Account separation is settled; no
account-association decision remains. Client acceptance uses an existing
authorized ministry account, not a request to create a new test user. No request
to recreate known Vault credentials is needed. The user authorized the local implementation after the checkpoint. Deployment,
commit and client communication remain outside this slice. The checkpoint itself
was documentation-only; implementation evidence is recorded above.

Finish with a separate review-only agent inspecting requirements, actual diff,
surrounding authentication/resource access and exact verification evidence.
Resolve blocking findings, rerun affected checks and return corrections to the
same reviewer before declaring completion.


#### Review corrections and current verification — 2026-12-17

Fixed the two browser/session interactions missed by the earlier checks:
concurrent session verification now retries only `503 sso_renewing` within the
existing deadline; a role/email change discovered on any protected request
invalidates every old session. Its 401 clears the cookie and browser cache before
a fresh login. Updated the stale implementation summary and historical hash note.

Current candidate: uncommitted `preprod` on `209d3625`, 35 changed backend/frontend
files, sorted source-manifest SHA-256:
`48cf0e9c22b08321c2f3909e2e4d51c49c5ae4b8064d1ac948ae3fec31d0ade5`.
Manifest: `/tmp/sigre-sso-review-fixes-source-manifest.txt`.

- Regression tests reproduced both findings before the fixes.
- `.venv/bin/pytest tests/auth/test_sso_journey.py
  tests/auth/test_security_logging.py -q`: 25 passed (41.35s), one existing
  Starlette/httpx deprecation warning. Actual HTTP overlap exchanges one refresh
  token; Admin-to-Agent renewal on a business request expires both old sessions,
  and fresh login has the new role. Disposable PostgreSQL only.
- `npx vitest run src/context/AccessProvider.test.jsx
  src/App/sso-navigation.test.jsx src/pages/Auth/index.test.jsx`: 51 passed.
  Includes bounded renewal waiting and removal of cached administrative data.
- Targeted Ruff, `mypy AppMain app` (224 files), focused Prettier and
  `npm run build` pass. ESLint has no errors and retains the existing lifecycle
  ref-cleanup warning; the build retains its existing chunk-size warning.
- `git diff --check` passes. Schema/migrations were unchanged by these fixes;
  earlier schema evidence remains applicable. Broad suites were not rerun;
  previously recorded baseline failures remain outstanding.

The same independent security and structure reviewers rechecked the corrections;
no blocking findings remain. No client service, VM, image rebuild, deployment or
commit was involved. Live ministry integration remains gated as described above.


#### UI review corrections — 2026-12-17

Ministry login retains the shared primary auth button. When SSO is offered,
local login uses the existing outline button with full width and a 44px minimum
height; staging retains its original primary action. Unavailable feedback now
has one message slot, including the callback-error case. No backend, shared
component or design-token changes were needed.

`npx vitest run src/pages/Auth/index.test.jsx src/App/sso-navigation.test.jsx`:
23 passed. Targeted ESLint, Prettier and `git diff --check` pass. No backend suites
were rerun for these UI-only fixes. The independent design reviewer cleared both
findings; rendered mobile/zoom/keyboard acceptance remains outstanding.
Current sorted source-manifest SHA-256 (35 changed backend/frontend files):
`09c828becffcf047b23a018b3f1b164a85378e4410c4b9d7df148989fbc41950`. Earlier backend evidence applies to unchanged backend source;
the earlier UI candidate hashes are historical. No commit or deployment performed.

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


#### VM callback routing correction — 2026-12-17

The confirmed `/auth/callback` is now an exact Nginx internal rewrite to the
existing `/api/v1/auth/keycloak/callback` handler. The backend accepts either
exact path on its configured origin; it sends the original Vault redirect URI in
both authorization and token exchange. State, cookie binding, replay protection,
proxy headers and confidential-query logging protections remain shared. No new
frontend callback page, ministry configuration change or live SSO enablement.

Verification against working-tree changes on `41293b16`:

- New external-callback journey failed with 503 before the fix.
- From `backend`, using disposable PostgreSQL via `TEST_DATABASE_URL`,
  `.venv/bin/pytest tests/auth/test_sso_journey.py tests/auth/test_keycloak_oidc.py -q`:
  **36 passed**. No broad application suite was run for this narrow route change.
- After formatting, `.venv/bin/pytest tests/auth/test_sso_journey.py -q -k
  'gateway_callback or incompatible_callback'`: **3 passed, 21 deselected**.
- `backend/.venv/bin/python /tmp/sigre-callback-review/verify_gateway.py`: **passed**
  using the changed Nginx config, a temporary certificate and synthetic upstream.
  Verified exact/legacy routing, unchanged query and cookies, trusted IP,
  security/no-store headers, SPA fallback, maintenance and upstream failures,
  and absence of callback codes in both container log streams. Initial harness
  attempts needed a publishable network, acceptance of either 502/504 and a
  client timeout longer than Nginx's upstream timeout; final run passed.
  Containers/network were removed; this temporary harness is not committed.
- `backend/.venv/bin/ruff check` on the changed controller and test file passed;
  formatter correction only, with no behavioral change.

Final source SHA-256 values (no schema change):

- `backend/app/controllers/keycloak_login.py`: `07b7309a026027f7f47534b59896500e83af009bcaf55c9a9c5f408634c530bd`
- `backend/tests/auth/test_sso_journey.py`: `63de675044ead7344ca1afa13dc25364488b5da50bcbb925e65c6da336ad4109`
- `frontend/nginx.vm.conf`: `02040dca50cb6229dc67cb16cf7ae9ebf4029519b99da1096ad59c25c9b4c260`

Remaining delivery work is separate: rebuild the backend and gateway images,
then transfer/load through SSH when requested. Live login still requires the
verified ministry role/email contract and a matching application origin in Vault.

## Early SSO release — 28 December 2026

Authorized local slice: Admin, Agent, Supervisor and Validator retain fixed
permissions. GS, Observateur, PTF and custom roles remain unavailable. Admission
(`sigre`) without a role yields the shared waiting screen and logout only; absent
admission, unsupported or conflicting SIGRE roles cannot grant business access.
At that time, standard login stayed independent. The 30 December VM SSO-only
decision supersedes that login behavior; roles and permissions remain outside
the current auth slice. No Keycloak configuration changes are authorized.

Implementation uses the existing OIDC/login composition and verified issuer/subject
binding; no email linking. The user confirmed ministry email trust is not a blocking
external input; consume email from the verified ministry identity, without requiring
`email_verified`. The ministry PDF specifies role naming, not claim paths. Use the
[Keycloak defaults](https://www.keycloak.org/docs/latest/server_admin/index.html):
access-token `realm_access.roles` plus `resource_access[configured client].roles`.
Verify signature, issuer, subject, authorized client and expiry before reading roles.
Actual ministry claim placement remains a controlled-live-login check, not a DSI
questionnaire or a reason to accept arbitrary claims.

Reconciliation is deliberately limited: port admission/waiting semantics into a
new migration after `0063_keycloak_sessions`; preserve applied revision identifiers
and the existing immutable `auth_type` storage field. Do not add a competing
`identity_source` column or merge the ongoing permission branch. A later integration
must reconcile its independent migration ancestry and identity-source naming.
The current slice does not make the older preprod application a complete release
candidate for all newer business changes.

Checks: protocol/role contract, actual callback → session → protected endpoints,
waiting/denied/conflicting roles, renewal/removal, email collision, standard-login
regressions; PostgreSQL fresh/predecessor upgrade and guarded schema compatibility;
waiting screen navigation/logout and frontend checks. Finish with an independent
review-only agent and resolve concrete findings. Live login, final image/schema
identities and VM service/recovery checks remain separate unfinished release work.

Progress: implementation is in isolated `/tmp/mjl-sso-preprod`, branch `preprod`,
based on `566957b293c9c661787f5d64bdae3e3152e0dff0`. The concurrent permissions
checkout is untouched. The user subsequently authorized review and commit of this
slice. No image publication or VM action was performed.

Fresh local evidence (28 December 2026): backend commands ran from `backend` with
`/home/yoann/Documents/Projects/mjl-dolibarr-poc/backend/.venv/bin` executables and
`TEST_DATABASE_URL` pointing only to a disposable PostgreSQL 17 container.

- `pytest tests/auth/test_sso_journey.py tests/auth/test_sso_admission.py
  tests/auth/test_ministry_identity.py tests/auth/test_keycloak_contract.py
  tests/auth/test_keycloak_oidc.py tests/auth/test_account_types.py
  tests/core/test_vm_settings.py -q --tb=short`: **116 passed**, no skips,
  one existing Starlette/httpx deprecation warning (`/tmp/mjl-sso-backend-final.log`).
- After adding the deactivation assertion, a rerun exposed an accidentally
  duplicated test assertion (`NameError`). Removed that duplicate;
  `pytest tests/auth/test_account_types.py -q --tb=short`: **6 passed**
  (`/tmp/mjl-sso-account-final.log`). No application behavior changed afterward.
- After migration SQL string formatting, `pytest tests/auth/test_sso_admission.py
  -q --tb=short`: **1 passed** (`/tmp/mjl-sso-migration-final.log`). The local
  `/tmp/mjl-sso-manifest.py` harness reran fresh migration, predecessor upgrade
  preserving the old account, and actual PostgreSQL 17 dump/restore. Fresh and
  upgraded fingerprint: `7595a87923bb8b8bfb3c3b7b18ceee686e82a76496c96ec4b4ad7ba0f05fb2d5`;
  restored: `40b6697f6b37806a9a3a55d59085bc0619e155d1b6514f1710e4ca7c30ffa0e2`.
  Both match the guarded catalog variants (`/tmp/mjl-sso-manifest-final.log`).
- `mypy app AppMain`: **225 source files passed** (`/tmp/mjl-sso-mypy3.log`).
  Ruff check and format check passed for `AppMain`, `app`, the new migration and
  all six changed/new backend test files (233 files formatted).
- `npm --prefix frontend run test:unit -- src/pages/Access/access.test.jsx
  src/pages/Profile/ProfileView.test.jsx src/pages/Auth src/App/navigation.test.js
  src/context/AccessProvider.test.jsx`: **75 passed, one existing disabled
  role-change test skipped**, five test files (`/tmp/mjl-sso-ui-rerun.log`).
  The initial failure revealing a missing historical Partner label was corrected;
  retaining that display label does not restore Partner access.
- From `frontend`, `MJL_PLAYWRIGHT_PORT=4289 npm run test:e2e --
  e2e/auth/sso-waiting.spec.js`: **2 passed** (`/tmp/mjl-sso-browser-final.log`).
  Mobile 390px and desktop 1280px verify waiting, no business requests, and logout.
  The earlier failing locator omitted the required-field asterisk; the corrected
  run is green. Mobile screenshot visually checked; no overflow or navigation.
- `npm --prefix frontend run build`: passed (`/tmp/mjl-sso-build.log`), retaining
  the bundle-size warning. ESLint on all ten changed/new frontend files: no errors,
  one existing effect-cleanup warning in `AccessProvider`; Prettier check passed.
- No broad application suite, benchmark, real ministry login, external email or
  VM recovery/activation check was run. Focused evidence is not release acceptance.

Candidate identities (SHA-256):

- Final changed backend/frontend source manifest, including tests/new files,
  `/tmp/mjl-sso-source-manifest.json`:
  `5c68c00870c522d90c2b5271f3b3f5aabcfd103cbf02dc775eb0fb718462ca77`.
- `backend/migrations/versions/0064_sso_admission.py`:
  `e6731b84418ad44c63d77c742e00d9855d8772e145ddb5af9f2fb94637710b2c`.
- Built frontend artifact manifest `/tmp/mjl-sso-frontend-artifact.json`:
  `e253e81eb05c44caccf420060a0b8ff2160e5a8e952b358538241fc56916601b`.

Independent review: earlier excerpt-only reviewers caught localization and Partner
label regressions, now corrected. The separate review-only `sso_final_audit` agent
independently inspected the complete actual diff, surrounding code, requirements,
raw logs and artifact manifests: no blocking specification or standards findings.
It verified all 34 source/test and 18 build manifest entries against actual files,
and migration hashes against measured schema evidence. The local review gate is
closed; this is not user acceptance or production readiness. `git diff --check`
passes. Local documentation links resolve except the pre-existing Git-ignored
ministry PDF reference, which remains available in the original checkout and was
read there. Repository lessons were evaluated; no new entry was warranted.

Final pre-commit review: separate specification and standards reviewers found no
code corrections needed. The standards review identified an obsolete SSO paragraph
in the security guide; corrected it to the approved waiting/admission contract and
locally wired adapter. Source still matches the tested manifest; configured
`lint-staged` checks passed for all ten staged frontend files. Runtime suites were
not repeated for these documentation-only corrections.

Next release work remains controlled live verification of ministry claims and
session lifecycle, reconciliation of newer business changes before selecting a
complete release candidate, then separately authorized image/VM work. No new
permission-module work or migration merge is implied by this slice.


## Integrate non-modular main improvements — 28 December 2026

Authorized source: local `main` at `a894f65e`, into `preprod` at `c88cf172`.
Bring mobile/navigation and planning/execution presentation, 30 MiB attachments,
Partner-control cleanup and standard-account admission/role administration.
Exclude permission foundation/action grants and the consolidated dashboard branch.
Preserve fixed business-role checks, exact XOF, immutable approvals and files,
no-self-validation, verified SSO identity ownership, MinIO and Vault VM composition.

Integration seams: reconcile auth controllers/projections/UI using existing
`auth_type` storage, never duplicate `identity_source`; preserve preprod's applied
migration lineage and add a forward 30 MiB migration retaining both storage modes.
Keep the stricter VM PDF checks and gateway protections. Carry current product
rules and UI guidance from main while retaining VM/security evidence and boundaries.
The user confirms the application Vault record now exists; account-testing and
first-Admin arrangements do not block local preparation. No live service check is
implied by that confirmation.

Verification: existing main account/attachment/UI regressions plus SSO callback,
renewal and identity restrictions; PostgreSQL predecessor upgrade and dump/restore
fingerprints; MinIO attachment workflows; focused responsive/navigation browser
checks; type/lint/build gates. Finish with independent review-only agents, fix
concrete findings, record exact source and results. No image publication or VM
activation is authorized by this integration slice. Reconciliation is complete;
final backend checks and both independent integration review gates have passed.


Integration decisions and verification (28 December 2026):

- Existing VM revisions `0060_object_storage_references` through `0064_sso_admission` stay
  unchanged. Main's independent `0060_attachment_limit` / `0061_application_access`
  are not replayed. New `0065_vm_attachment_limit` raises the four attachment
  constraints to 30 MiB, retaining PostgreSQL/MinIO reference integrity and refusing
  a downgrade if larger immutable files exist. VM Nginx permits 31 MiB requests
  to accommodate file metadata; application validation still limits each file.
- Fixed-role administration uses the existing immutable `auth_type` ownership;
  `identity_source` is its response projection, not another database column.
  Waiting invitations omit absent roles from invitation-binding facts. Restored
  role changes reach the existing eligibility checks (409/503), so stale tests
  expecting disabled-route validation (422) were corrected.
- Review corrections: remove a duplicated SSO ownership condition, render one
  detailed attachment error beside its field with the shared generic summary,
  and reconcile historical SSO sequencing with the approved early release.
- PostgreSQL 17 fresh and `0064` predecessor-upgrade schema fingerprints both
  measured `9483efecd9ef85f644aca2ade8e0fca8dcd16066cbcc6489da3618eed0de54ac`.
  Actual dump/restore measured
  `0da9080f6ce9a11c1d10d49979bd106e2c46856ff4a30aed8414b8f5dfbf05ce`.
  The runtime eligibility guard accepts these measured variants at revision 0065.
- Actual VM Nginx configuration, isolated local containers and a disposable
  upstream: 30 MiB upload returned 204, 32 MiB request returned 413
  (`/tmp/mjl-main-gateway.log`). No ministry server was contacted.
- `pytest tests/core/test_vm_settings.py tests/auth/test_keycloak_oidc.py
  tests/auth/test_ministry_identity.py tests/auth/test_keycloak_contract.py -q
  --tb=short`: **78 passed** (`/tmp/mjl-main-protocol-final.log`). An earlier
  sandboxed attempt stalled after 27 checks and was terminated; it was not a pass.
- `npm run test:unit -- src/pages/Access src/pages/Profile`: **26 passed**.
  The broader touched-area run over Access, Profile, Planning, Execution,
  Dashboard, App and context completed **306 passed, 13 failed, 4 skipped**
  (`/tmp/mjl-main-ui-initial.log`); this remains a failing broad run.
- Unchanged local main baseline reproduced the saved-percentage submission
  failure, old planning-card selectors, and document fixtures using `agent_ids`
  where the page reads `agents`. Baseline first group: 37 passed / 9 failed;
  remaining five files: 12 passed / 1 failed. Candidate focused rerun of
  execution-closure, document-denial, planning-assignments and Projects:
  **12 passed**, matching main; their initial failures did not reproduce.
- `MJL_PLAYWRIGHT_PORT=4289 npm run test:e2e --
  e2e/auth/sso-waiting.spec.js e2e/auth/application-access.spec.js
  e2e/auth/mobile-navigation.spec.js e2e/planning/project-selection.spec.js
  e2e/planning/planning-design.spec.js e2e/execution/activity-detail.spec.js`:
  **22 passed**. After the two review UI corrections, rebuilt and reran the
  affected role-modal and failed-editor-attachment journeys: **2 passed**.
- Final `npm run build`, configured `lint-staged` (47 JavaScript/JSX files),
  targeted Ruff, and mypy (225 source files): passed. The build retains the
  existing bundle-size warning; pytest retains the Starlette/httpx deprecation.

Known release concern outside this integration: persisted percentage values such
as `"100.00"` can hide submission of an otherwise complete Activity. Backend
`task_hierarchy.format_percentage` emits decimal strings while the frontend
submission validator expects integer strings. This reproduces on unchanged main
and is also present in preprod before this merge; it needs a separate bounded
repair before release readiness is claimed. Stale UI fixture/selector failures
also remain recorded. Focused passes do not erase the broader failing run.

Candidate identities (SHA-256):

- Source/test manifest `/tmp/mjl-main-source-manifest.json` (83 files):
  `79d3670c837eb462980ed4b7d037c9ccdd917007655d8a4b581def1c1581309a`.
- Migration `0065_vm_attachment_limit.py`:
  `392028a9518743fe33960ff66e512898fa3ab894b6220b810a096ab5604c3f63`.
- Final frontend build manifest `/tmp/mjl-main-frontend-artifact-manifest.json`
  (18 files): `c5d2edf94b449f9db390a8e512af96bca8fc46fdf9e493519e29e82354b43cba`.

Independent UI/standards review directly inspected requirements, actual diff,
source and logs and reran the focused candidate/baseline comparison: corrections
resolved, no new integration blocker. The separate backend/specification reviewer
verified final 111/50/78-test logs, all source/artifact hashes and the single
immutable login-source contract: no blocking integration finding remains. Both
review gates are closed; release limitations below remain. No image was published
or VM activated.


Backend run accounting: the combined authentication run (`test_application_access`,
`test_sso_journey`, `test_sso_admission`, `test_account_types`, `test_lifecycle`,
`test_access`) was interrupted after **83 passed / 9 failed** to inspect failures.
Its first four complete files contain 46 tests and passed; all nine failures were
obsolete 422 expectations for enabled role changes. The affected lifecycle and
access files were rerun in full after correcting those expectations: **111 passed**.
The original interrupted run is not described as a completed suite.

The initial broader storage/financial run was interrupted after an error marker;
pytest then raised a teardown `KeyError` and did not emit a final result summary.
Its last-failed test, `test_upload_audit_failure_rolls_back_document`, passed an
isolated rerun (**1 passed**, `/tmp/mjl-main-storage-error.log`). The final focused
run covers the complete documents/storage files, three financial upload workflows,
partner logos and disabled Partner access; the interrupted broad run is not green.
Repository lessons were evaluated; existing migration-fingerprint and storage
workflow guidance covers the findings, so no extra lesson was added.


Final focused backend verification:

```sh
pytest tests/auth/test_lifecycle.py tests/auth/test_access.py -x -q --tb=short
pytest tests/execution/test_documents.py tests/execution/test_document_storage.py tests/execution/test_disbursement.py::test_agent_enters_bounded_disbursement_details_and_optional_attachment tests/execution/test_reversement_requests.py::test_reversement_attachment_accepts_30_mib_and_rejects_oversize tests/execution/test_virement.py::test_agent_enters_virement_no_greater_than_approved_disbursement tests/planning/test_partner_logo.py tests/partner_portal/test_disabled_access.py -x -q --tb=short
```

These ran from `backend/` with the existing virtualenv and `TEST_DATABASE_URL`
pointing only at the task-owned disposable PostgreSQL 17 container. Results:
**111 passed** (`/tmp/mjl-main-auth-final.log`) and **50 passed**
(`/tmp/mjl-main-storage-final.log`), with no skips. The latter includes PostgreSQL
and MinIO-reference upload/download across the predecessor upgrade, 30 MiB limits,
refused destructive downgrade, active-PDF rejection, storage failure rollback,
financial attachment workflows and disabled Partner access. Existing
Starlette/httpx and OpenAPI validator deprecation warnings remain.

Final hygiene: `git diff --check` and staged whitespace checks passed; local
document links resolve except the existing Git-ignored ministry PDF, available
in the original checkout. Task-owned test containers, credentials and dependency
symlinks were removed. The original permissions worktree remains untouched.


## Saved Activity percentage correction — 28 December 2026

Authorized scope: fix saved whole-percentage values blocking Activity submission
on both local `main` and `preprod`; no API, database, role or deployment changes.
A saved `100.00` must mean the same whole percentage as `100`, while fractional
Task or Subtask values remain invalid. Reuse the existing form conversion at the
saved Activity completeness boundary, without changing integer-only form input.

The existing `editableWholePercentage` helper moved unchanged from ActivityForm
to its shared validation module. ActivityDetail now normalizes saved task and
subtask weights before its completeness check. Values are copied, not mutated;
server authorization and current-version submission remain authoritative.

The existing routed submission regression now covers integer and decimal-formatted
whole values, fractional parent and fractional child rejection, successful POST,
current version and refreshed submitted state. Before correction: 1 failed,
3 passed, 12 excluded by the test-name filter. After correction, on each branch:

```sh
npm run test:unit -- src/pages/Planning/lib/activity-submission-validation.test.js src/pages/Planning/pages/planning-workflow.test.jsx -t 'saved Activity weights|Activity submission validation|a saved draft stays editable'
```

**11 passed, 11 excluded by the filter** on each branch. These focused results do
not replace the older broad failing run. Logs: `/tmp/mjl-percentage-red.log`,
`/tmp/mjl-percentage-main-green.log`, `/tmp/mjl-percentage-preprod-green.log`.
Both `npm run build` runs pass (existing bundle-size warning retained); targeted
ESLint and Prettier checks pass. Backend suites were not rerun because backend
and API contracts are unchanged. Source files and test are byte-identical on both
branches; the four-file source manifest `/tmp/mjl-percentage-source-manifest.json`
has SHA-256 `a1eee9f6fc3060654ea0651722925d559e91f62b18309f99441fec2222881cbe`.
Independent review-only inspection cleared both source diffs and the workflow
regression evidence. Final independent documentation/evidence review also
passed with no blocking findings; configured staged checks passed on each branch.

The percentage defect is resolved locally. Remaining release work is separate:
complete candidate verification, build/deliver versioned images, check live
ministry services and finish combined database/file recovery, Vault-backed
scheduling and monitoring. No image publication or VM activation was performed.
Existing lessons were evaluated; shared boundary normalization is already covered
by the repository guidance, so no additional lesson was added.


## Release preparation — 28 December 2026

The user deferred pre-existing broad-suite test repairs until after deployment.
Those suites remain failing or interrupted, not passed. Unfinished repairs were
removed from the release diff and saved in the original checkout's ignored
`.local/deferred-release-tests-20261228/` directory.

The completed Partner creation conflict fix is retained on main and preprod: a
conflict refreshes the list while preserving the entered draft and error. Preprod
also handles malformed monitor email headers through the existing configuration
error path; deployment tests use a private script copy without weakening the
production ownership checks. No roles, dashboard, SSO or ministry setup changed.

Final focused checks on this source:

- On each branch, `npm run test:unit -- src/pages/Planning/pages/planning-workflow.test.jsx -t 'a planning mutation invalidates|a 409 planning mutation'`: **2 passed, 14 excluded by the filter**.
- On preprod, `pytest scripts/tests/test_vm_backup_monitor.py scripts/tests/test_vm_deploy.py -q`: **42 passed, 3 subtests passed**.
- Targeted Ruff and working-tree whitespace checks passed. Independent specification and standards source reviews found no blocking findings.

Local preparation covers committing this candidate and building versioned
backend/gateway images with a transfer inventory and checksums. The package's
verification record will identify its source commit and actual artifact checks.
This does not authorize publication, VM startup or production migrations. Live
ministry SSO/services, recovery and operational checks remain outstanding. Existing
engineering patterns suffice; no new standards adaptation or durable lesson is
needed. Deferred broad failures are not represented as a green CI gate.

Local artifact result: source `b483755371e8a9fdc31ea47301883ddd2eb33ed4`,
release `20261228-b4837553`. Both linux/amd64 builds passed; Compose validation,
offline VM import, migration-head inspection (`0065_vm_attachment_limit`) and
gateway configuration checks passed. Archive hashes and exact image identities
were independently checked. Full commands, logs, inventory and checksums are in
the original checkout's `.local/releases/20261228-b4837553/` package.

The first scanner database download exhausted local disk space; its disposable
cache was removed. A bounded memory-cache retry completed, and both images failed
the existing HIGH/CRITICAL gate: gateway 6 HIGH findings; backend 20 HIGH and
2 CRITICAL findings, including one Python dependency finding (pypdf). These are
package-level findings, not unique vulnerability counts. Activation remains
blocked. Dependency/base-image remediation and assessment require a separate
corrective slice; no gate exception was introduced. Broad test repairs remain
deferred. This documentation follow-up does not change the built source candidate.

## Image security correction — 28 December 2026

Authorized slice: correct the failed image security gate before VM upload and
SSO verification. Update the PDF dependency and VM base/runtime packages; preserve
SSO, application behavior, ministry mounts and database migration history. Use
existing PDF/document checks, offline VM/gateway checks and the pinned image scan;
do not resume deferred broad-suite repairs. The failing scan of candidate
`b4837553` is the baseline. Independent review-only inspection closes the slice.
A replacement package must identify its exact source and pass archive checks;
publication, live configuration and activation are separate operator steps.

Implemented candidate: pypdf 7.4.2 (only dependency changed), Python 3.13 on
Alpine 3.24, and Nginx 1.30.9 on Alpine 3.24. Fresh gateway package installation
upgraded BusyBox/ssl_client to 1.37.0-r35. No application, role, API, database
migration or ministry configuration changes were needed. Existing engineering
patterns suffice; no standards adaptation was introduced.

Sources: [pypdf changelog](https://pypdf.readthedocs.io/en/stable/meta/CHANGELOG.html),
[official Nginx image tags](https://raw.githubusercontent.com/docker-library/official-images/master/library/nginx),
and [Debian SQLite advisory](https://security-tracker.debian.org/tracker/CVE-2025-7458).

Focused command, from backend (first with a temporary pypdf installation via
PYTHONPATH; then inside the built backend image with temporary test tools):

```sh
python -m pytest tests/reports/test_activity_fiche_pdf.py tests/execution/test_documents.py::test_pdf_validation_rejects_encoded_active_actions tests/auth/test_keycloak_contract.py tests/auth/test_keycloak_oidc.py -q
```

Both runs: **44 passed**, one existing Starlette deprecation warning. The image
run confirmed pypdf 7.4.2 loaded from `/app/.venv`, imported VM/SSL/psycopg offline
and read the unchanged `0065_vm_attachment_limit` schema head. The upgraded
gateway passed `nginx -t` offline with disposable TLS files. Logs:
`/tmp/mjl-security-focused.log`, `/tmp/mjl-security-image-checks.log` and
`/tmp/mjl-security-nginx-check.log`. These are focused compatibility checks, not
ministry integration evidence. Both image builds passed. Final source-labelled
image export and pinned security scans remain required before activation.

The initial trixie candidate `061c3150` cleared the PDF/critical findings but
retained 53 HIGH OS package findings; its gateway passed. It is superseded, not
a deployable package. The backend now uses the official Python Alpine image,
`apk upgrade`, and Alpine account creation preserving UID/GID 10001. Python and
the locked application dependency set remain unchanged. This changes the native
system-library environment and therefore required fresh in-image verification.

The Alpine image passed the same 44 checks (`/tmp/mjl-security-alpine-checks.log`),
including imports of VM/SSL/psycopg and pypdf 7.4.2 from its production virtualenv.
An explicit `Africa/Porto-Novo` timezone lookup passed. The disposable PostgreSQL
connection/migration check uses an internal-only task network and empty test
database, never ministry data. The first probe omitted the password component
required by URL validation and stopped before connecting; the corrected test
URL is used for the final result in `/tmp/mjl-security-alpine-db.log`.
Final disposable database result: upgrade to `0065_vm_attachment_limit`, current
revision inspection and SQL round trip all passed on the Alpine image.

Final replacement artifact: source `a014a1a253e9e4e2cd1e0ba2cde88d48a22d2ee5`,
release `20261228-a014a1a2`. Both exact exported archives passed the unchanged
pinned HIGH/CRITICAL security scan (exit 0 each, no findings at those severities),
without exclusions. Final labels preserve the tested image filesystems/runtime
configuration; Compose validation and all package checksums pass. Independent
artifact inspection verified archive hashes/identities, platform and source labels.
The package and complete commands/evidence are in the original checkout's
`.local/releases/20261228-a014a1a2/` directory. The intermediate `061c3150`
package is marked superseded/blocked and must not be activated. This closes the
local image-security correction; inherited broad-suite repairs stay deferred.
No upload, ministry operation or live SSO test was performed. Next is operator
transfer/load, current VM inventory and controlled ministry-service/SSO checks.
Existing lessons were evaluated; no new durable lesson beyond the existing
candidate-bound verification guidance was needed.
