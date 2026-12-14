# VM deployment and client integration

## Next slice — configuration wiring and SSH installation package (2026-12-14)

Status: implemented on `preprod` and left uncommitted, 2026-12-14. No push or VM
operation was performed. The client confirms its team will
configure Vault, MinIO and Keycloak; service details and SMTP credentials will
be available through Vault. We do not install those services. Hosting topology,
Vault authentication and paths remain unverified; no client questions are needed
to complete this bounded preparation.

Outcome: finish the application-side consumption of validated configuration and
produce a versioned Docker package that the user can copy/load through SSH.
Installation means images/files are present, with services stopped. It does not
mean the application is usable, integrated with Vault or production-ready.
Actual VM transfer/startup is a separate operator step; the assistant does not
connect to the VM. Staging continues to use its current entry points/settings.

### Invariants and boundaries

- All VM application settings and secrets ultimately come from Vault. Reuse
  `VMSettings`, its auth-policy conversion, SMTP transport and MinIO adapters.
  No `.env`, exported secrets, JSON configuration file or `_FILE` workaround.
  Disposable test injection is not a supported production configuration source.
- Keep runtime database credentials separate from migration/owner credentials;
  never put owner access into the web app or scheduled mail jobs. Do not invent
  privileged Vault paths or extend the runtime settings object with owner secrets.
- Preserve password/OTP rules, permissions, immutable evidence, exact XOF and
  private file delivery. Missing VM settings fail before serving requests or
  sending mail; no implicit auth-off, PostgreSQL-file-store or Resend fallback.
- No migrations or first-Admin creation at startup. No public ingress, real data,
  scheduled jobs, service replacement, automatic deployment or backup activation.
  Keycloak login/role/revocation completion, live Vault retrieval and combined
  operational backups remain separate work; no access-control bypass for testing.

### Implementation sequence

1. **Wire validated settings into the existing application seams.** Extend
   `AppMain/asgi.py` so the explicit VM path receives database URL, auth policy,
   SMTP and selected MinIO storage from one validated settings object, without
   calling legacy environment loaders. Preserve the default staging factory.
   Reuse existing helpers; no general configuration/provider framework or mutable
   process-wide settings. VM startup must require MinIO under the agreed VM
   storage policy; PostgreSQL remains available for staging and historical bytes.
2. **Use the same settings in relevant commands.** Wire explicit settings into
   `activity_reminders`, `reviewer_summaries`, `provision_context` and
   `bootstrap_admin`, preserving their existing transactions and manual execution.
   Preserve CLI inputs that are operator actions, not deployment settings.
   Keep the existing staging command behavior. Identify the future migration and
   release-probe entry points, including Alembic's owner connection, but leave
   VM execution of these privileged operations unavailable until their Vault
   credential delivery is implemented. Do not expand this slice into a rewrite
   of backup, migration or release orchestration.
3. **Make the VM image boundary explicit.** Provide a VM startup command that
   cannot silently invoke the old environment-based factory. Until the actual
   Vault adapter exists, invoking that command exits with a sanitized, actionable
   configuration-unavailable message and nonzero status before opening a port.
   Test the configured application through explicit in-process injection; do not
   ship a synthetic settings loader or fake successful Vault connection. Docker
   tooling variables such as PATH are not application configuration.
   Keep the staging image's default command unchanged; select the VM command
   explicitly in the VM-specific image/package.
4. **Prepare an install-only package.** Keep `deploy/` and reuse existing backend
   and frontend/Nginx image builds and release metadata where suitable. Supply
   an explicit image inventory (including PostgreSQL 17), immutable identifiers,
   checksums and an SSH copy/`docker load` procedure for versioned image archives.
   Build/select `linux/amd64` images for the x86_64 VM; record and verify their
   platform, local image IDs and archive checksums. Do not treat archive loading
   as compatibility with the older registry-pull deployment flow.
   The user must be able to transfer the package without VM registry credentials.
   No secrets, test certificates or disposable setup in the package. Leave the
   older environment-based Compose/operator path clearly marked as incompatible
   with the new Vault target; do not instruct the user to run it. Include only
   an explicitly inactive deployment template for the new target, without legacy
   environment injection or executable placeholder credentials. No automatic
   `compose up`, migration, database initialization, firewall edit or service start.
5. **Write the handoff in README and existing deployment docs.** Describe exactly
   the prerequisites: check Docker Engine and Compose availability before loading
   images. The last VM evidence showed Docker absent; installation, if still
   needed, is a separate operator preparation step, not an automatic package action.
   Describe what was installed versus what is waiting: Vault bootstrap/retrieval, owner
   credentials/PostgreSQL initialization, TLS/public routing, Keycloak enforcement
   and combined backups. Document the existing normalized settings fields without
   choosing the client's secret paths, authentication mechanism or file injection.
   The next client handoff explains that the images are available and which
   integration remains; it must not claim DevOps configuration alone finishes SSO.

### Verification and completion

- With disposable PostgreSQL, exercise the explicitly configured app's auth/mail
  policy and MinIO selection, both scheduled mail command paths, and explicit
  `provision_context`/`bootstrap_admin` execution. Verify the latter preserve their
  operator actions and staging paths, and never run during startup. Check that
  missing/invalid settings fail with no secrets in errors and that conflicting
  environment values cannot influence the VM path. Reuse meaningful existing
  guard/storage/SMTP coverage; no exhaustive duplicate suite.
- Build the images and run the VM command with no Vault configuration: require a
  clear failure, no listener and no database/mail side effects. Check that staged
  images can be saved, checksummed and loaded with unchanged identities in an
  isolated local rehearsal. Check package contents for accidental credentials.
  Successful local injections are not evidence of a working production bootstrap.
- Run focused staging startup/policy/job regressions, changed-code lint/type checks,
  package/template validation and `git diff --check`. Record exact source/image
  identities, commands, outcomes and any unavailable Docker verification. Keep
  one-off service setup, credentials and test harnesses outside the repository as
  requested; no client service connections. This plan-only turn uses doc checks.
- Update this plan and project status with actual progress and remaining gates.
  No commit/push without a new user request. A later SSH installation reports
  images/files present and services stopped; it does not report application health.
- End with a separate review-only agent inspecting requirements, actual diff,
  surrounding code and verification evidence. Resolve blocking findings and return
  corrections to the reviewer before declaring this slice complete.

Implementation: `create_app(vm_settings=...)` now uses one explicit validated
settings object for the VM database, auth policy, SMTP policy and MinIO adapters;
the legacy staging factory remains unchanged. `AppMain.vm` is an explicit VM
entry point and exits with a sanitized configuration-unavailable message until
the client Vault adapter is supplied. The four operator/job modules expose
settings-driven entry points without changing their existing staging commands.
The inactive handoff template and instructions are in `deploy/vm/`; no secrets,
certificates or environment configuration are included.
Review corrections: VM security logging explicitly retains the existing bound
of 120 events per minute instead of reading the legacy environment setting.
The real authentication runtime is now exercised by the settings tests; the
argument-forwarding-only test was removed.

Verification on 2026-12-14:

```text
ruff check / format --check: nine changed production Python files and settings tests passed
mypy: same nine production files passed
From backend/, with TEST_DATABASE_URL pointing only to disposable local PostgreSQL 17:
PYTHONPATH=. .venv/bin/python -m pytest -q tests/core/test_vm_settings.py tests/auth/test_auth_policy.py tests/auth/test_mail_smtp.py tests/auth/test_security_logging.py tests/tasks/test_reviewer_summaries.py tests/execution/test_reminders.py::test_exact_due_cycle_is_deduplicated_and_recipient_only tests/tasks/test_reviewer_summary_workflows.py::test_old_pending_without_notification_is_sent_once_and_stays_pending --tb=short --show-capture=no
  53 passed, no skips/deselections, 1 deprecation warning in 24.62s
PYTHONPATH=. .venv/bin/python -m pytest -q /tmp/test_vm_findings_integration.py --tb=short --show-capture=no
  2 passed, no skips/deselections, 1 deprecation warning in 10.07s
docker compose -f deploy/vm/compose.vm.vault.example.yaml config --quiet
  passed
docker build --platform linux/amd64 -f backend/Dockerfile.vm backend/ passed
docker build --platform linux/amd64 -f frontend/Dockerfile.vm frontend/ passed
offline package (backend, gateway and pinned PostgreSQL 17 archives):
  SHA-256SUMS and image identity/architecture inspection passed; PostgreSQL
  local tag survived remove-and-reload rehearsal
```

Built local image IDs were recorded outside Git; backend, gateway and PostgreSQL
were `linux/amd64`. Running the rebuilt backend image with `python -m AppMain.vm` returned
status 2 with `VM configuration unavailable: Vault adapter is not configured`.
No listener or service was started. The temporary archives and credentials-free
package directory remain outside the repository. The previously unfinished
MinIO lifespan case completed when rerun outside the sandbox; the final focused
regression run above includes the full settings suite. The temporary integration
harness uses a fresh migrated database per test, real runtime/job/operator code,
and captures SMTP only at the external transport boundary. It checks startup has
no provisioning/mail side effects, explicit context/Admin creation and audit,
invitation delivery, engine disposal on success/error, reminders, summaries and
duplicate prevention. The test settings object substitutes the disposable
database's loopback transport after validation; no production loader bypass is
shipped. Fixture setup and teardown create/drop only disposable test databases.
This establishes local workflow behavior, not client SMTP delivery or live MinIO
connectivity. Temporary tests/setup remain outside Git as requested.

Planning specification and standards reviewers found no blocking findings. The
implementation reviewer independently inspected the corrections, temporary
harness and completed logs and closed both the environment-setting finding and
workflow verification gap. The earlier missing disposable database was local
setup work, not a client dependency. No blocking code finding remains.
Remaining gates are the client Vault bootstrap/retrieval method, real MinIO and
SMTP settings, PostgreSQL owner initialization, TLS/public routing, Keycloak
enforcement and combined operational backups. This package is install-only and
does not establish application health or production readiness.

---

## Earlier deployment work and integration plans

Status: repository-side slice implemented and tested, 2026-12-02. The
client-selected VM connection and external activation gates remain pending. This
does not authorize a deployment or change the running staging environment.

## Client integration revision — 2026-12-10

Status: independently reviewed conditional draft; no implementation or VM operation is
approved by this section. This revision supersedes older production assumptions
about Resend-only mail, PostgreSQL-only uploaded files and environment-based
configuration. Existing code and staging still use those mechanisms. The earlier
repository-side deployment implementation is not ready for this revised target.

### Confirmed decisions and observed VM

- Docker Compose remains the deployment mechanism; PostgreSQL 17 remains
  self-hosted. `preprod` is the production-candidate branch; staging must continue
  working. The user publishes/deploys the selected release through their own
  VPN/SSH access. A push prepares a candidate only; it must not deploy to the VM.
  Required checks and compatible rollback remain necessary.
- Add Keycloak SSO for internal users, potentially including Admins. Partner users
  are excluded from SSO for now. Keep standard application password/email-OTP
  login as well. Keycloak controls business-user login eligibility: disabling a
  business user there must block both login routes, not only SSO. App permissions
  remain separate. Do not silently replace account management or grant new roles.
- Uploaded files must use private S3-compatible MinIO storage. SMTP replaces
  Resend for application mail in VM preprod/production. SMTP settings come from
  Vault. The app must retrieve its configuration/secrets from Vault, not merely
  receive Vault values exported into environment variables.
- Confirmed: all VM application settings and secrets must come from Vault,
  without environment-variable injection or fallback. Do not assume `_FILE`
  variables or generated `.env` files satisfy the rule. Initial Vault connection
  and identity delivery still need an approved bootstrap mechanism.
- The supplied DSI guide identifies central Keycloak at
  `https://authenticate.justice.bj`, realm `Justice`; plan to use it, not install
  another Keycloak. Availability and app registration are not yet verified.
  Vault and MinIO hosting remain unknown; do not install them by assumption. No Vault connection/authentication
  details are available yet. Existing requirement to keep sensitive files on the
  VM remains; a client-hosted MinIO elsewhere needs explicit residency agreement.
- User-supplied terminal evidence: Ubuntu 24.04.2 x86_64, 8 processors, 15 GiB
  usable RAM, 97 GiB root filesystem with about 85 GiB available; Docker absent.
  SSH to 172.17.57.20 as `apartners` works through VPN and sudo permits all commands.
  Samba already runs; do not remove it. GitHub/Docker HTTPS endpoints respond;
  GHCR HEAD returned 405, proving reachability, not image-pull authorization.
  These are supplied observations, not an independent VM audit or sizing proof.

### Impact found in the actual implementation

| Area | Current implementation | Planned change / risk |
| --- | --- | --- |
| Configuration | `AppMain/settings.py`, `app/auth/policy.py` read environment variables; Compose injects DB/auth/mail secrets | One validated settings loader with direct Vault retrieval for VM runtime; retain existing staging configuration. |
| Operations | `scripts/vm_deploy.py`, backup/restore scripts, provisioning, Alembic and scheduled mail tasks depend on env files/settings | Include every consumer and separate privileges; changing FastAPI alone cannot satisfy the rule. |
| Login | App invitations, password + OTP, opaque cookie sessions | Add a second identity-verification path, preserve app authorization/session controls and ordinary login. |
| Mail | `app/xlib/mail.py` supports Resend and disposable mailbox; VM policy requires Resend | SMTP transport behind the existing mail interface; change VM validation, keep templates/recipients/delivery semantics. |
| Files | `ActivityDocument.content`, financial `attachment_content`, Partner `logo_content` store bytes in PostgreSQL | Inventory every upload/download path, move file bytes to MinIO with DB metadata/references and existing private delivery. |
| Recovery | Current backup scripts protect PostgreSQL | Restore must recover matching DB and objects; DB-only backups no longer cover the application. |

### Proposed implementation order

Each slice needs its own bounded verification and independent review before the
next is authorized. No service installation, dependency changes, schema changes,
production values, branch push or deployment belong to this planning task.

1. **Agree the integration contract and remove contradictory guidance.** Confirm
   service ownership, addresses/trust certificates and versions; agree Vault
   authentication/bootstrap and third-party tooling scope; agree SSO identity
   linking and final role mapping. Implement the approved DSI role ownership below
   only after the integration details are settled; preserve app invitation/eligibility and resource checks.
   Update business/security rules for these decisions;
   do not imply existing staging has adopted them. Fix/record the separate red CI
   baseline before promoting an integration candidate. No migration squashing.
2. **Vault configuration, then SMTP — the first code slice.** Add a small typed
   configuration loader at application composition, reused by operator commands
   and scheduled jobs. VM mode uses a mounted non-secret bootstrap file (address,
   trust CA, namespace/mount/path, selected authentication method) if client policy
   permits it. Retrieve only the application's allowed secret paths directly over
   verified TLS; keep secrets in process memory, never serialize them to env,
   browser configuration, logs, image layers or release descriptors. No root Vault
   token. Authentication is one client-approved method, not a framework supporting
   every Vault method. Model restart, token renewal/re-authentication and credential
   rotation explicitly. If startup cannot obtain valid required configuration,
   fail readiness with a sanitized error; preserve the current deployed release.
   Do not call Vault on every request. Propose startup snapshots for static secrets
   with a coordinated restart on rotation; expiring leases require proper renewal
   and dependency refresh before they may be used. Never use stale credentials past
   their validity or silently fall back to environment secrets.
   Add encrypted SMTP with certificate verification, bounded timeout and one send
   attempt. Preserve templates, exact recipients, audit/delivery distinction and
   uncertain-delivery behavior; SMTP acceptance is not inbox receipt. Standard
   login still needs OTP/reset/invitation email. Keep Resend in existing staging.
   Migrate backup-monitor SMTP configuration too; it currently uses a private file.
   A Vault outage can also prevent email alerts: document an independent operational
   detection route rather than promising an alert the failed dependency cannot send.
3. **Private MinIO uploads.** Keep validation and each upload category's existing
   limits (Activity evidence: 20 MiB; Partner logos: 5 MiB), hash/size, immutable
   evidence, withdrawal history, Partner sharing and fresh backend authorization.
   Use opaque unique immutable object keys and store exact object identity/version
   and SHA-256 in PostgreSQL; do not treat an S3 ETag as the content hash. Browser
   downloads/previews still go through FastAPI with no-store and audit, without
   public buckets or direct reusable links. Include financial evidence and logos;
   generated reports remain generated, not new persisted files. Keep PostgreSQL
   storage available for staging, through the smallest shared file-store interface.
   There is no cross-system transaction: write/verify the immutable object before
   committing its DB reference and audit; authorize again under the mutation lock.
   Failed/uncertain DB commits must never delete an object possibly referenced by
   committed data. Reconcile unreferenced objects through a bounded operator command
   after a grace period. On download, fetch/validate before committing delivery audit
   and returning bytes; an unavailable object must not become a successful response.
   Retain existing size bounds rather than adding an upload queue or multipart system.
   New migrations must support existing staging DB bytes and preserve evidence guards;
   use additive changes, not history rewrites. No production backfill is assumed for
   the fresh DB. If real existing data must move, plan that separately.
4. **Optional Keycloak login.** Use OIDC Authorization Code with PKCE handled by
   FastAPI; browser holds the existing opaque secure session cookie, not bearer
   tokens. Validate state/nonce, issuer, audience, signature, expiry and exact
   redirect URI using a maintained protocol library. Bind identity by issuer and
   subject to an existing app identity; no automatic linking solely by matching
   email, no public signup or automatic Admin/role grant. Propose explicit Admin
   prebinding (or separately approved secure linking), preserving user IDs/history.
   Partner identities cannot use the SSO path. Local password/OTP flow remains;
   SSO must meet the approved MFA/password/attempt-limit requirements at Keycloak
   rather than bypassing them; agree and verify the MFA assurance claims rather
   than assume any successful SSO login proves MFA. Preserve server-side CSRF,
   idle/absolute expiry,
   account deactivation, resource scope and no-self-review. Define Keycloak account
   disable/logout propagation into local sessions (back-channel logout and bounded
   revalidation as required); merely verifying a token once is insufficient.
   Keep app-only logout distinct from an explicitly requested global SSO logout:
   existing PWA updates invoke app logout and should not accidentally log users out
   of other client systems. Handle first Admin and emergency access without a default
   credential or a new unapproved bypass; keeping local login already provides a
   separate existing route for eligible users, not a bypass of Keycloak suspension.
   Keycloak's own email is a separately administered
   setting, not automatically configured by the application's SMTP transport.
5. **Operational integration and rehearsal.** Adapt Compose, DB initialization,
   migration/runtime-role provisioning, backup/restore, scheduler, monitoring and
   deployment probes to the agreed Vault/files configuration. Preserve owner/runtime
   DB separation. Third-party containers may need private credential files provided
   by an approved Vault bootstrap mechanism; the application cannot bootstrap its
   own unavailable database or Vault server. Do not use an env-export workaround.
   If services are supplied, connect to them; if hosting is assigned to us, agree
   their persistence, recovery/unseal, administrator ownership, updates, resource
   needs and image support first. No Kubernetes or HA cluster is proposed.
   Rehearse coherent DB + object-store backup/restore on disposable data with a
   short write freeze, manifest and object checksums/version references. Retain
   24-hour loss tolerance, 30-day retention and four-hour recovery target. Keep
   on-VM backup restriction, but count both stores, retained object versions,
   images/logs and backups in capacity; no claim 85 GiB is sufficient without file
   volume/retention measurement. A matching restore must recover file authorization
   metadata and bytes. Restoring a database alone is unsafe. Credentials needed for
   recovery and any client-owned Vault/Keycloak recovery must have defined owners.
   Preserve rollback only for a demonstrated compatible schema/configuration and
   object format. Test Vault/MinIO/Keycloak outages and failed candidate readiness;
   a bad candidate must not replace the running application. Public/sensitive use
   waits for SSO, mail, storage, restore and external approvals to be verified.
6. **Independent review-only agent.** Inspect the approved requirements, actual
   diff, surrounding code and fresh evidence; report severity, location, impact
   and smallest correction. Implementer fixes accepted blockers and returns the
   candidate to the same reviewer. Review is not production acceptance.

### Focused acceptance checks

- Vault: no permissions beyond assigned paths; wrong CA/identity/path, expired
  credentials, unavailable/sealed service, restart and rotation; no secret leaks
  through Docker inspection, logs, errors, Compose rendering or subprocess argv.
  Use disposable credentials and prove staging remains independently usable.
- SMTP: TLS, sender/recipient correctness, rejected and uncertain delivery,
  notification semantics and local-login mail; external mailbox receipt remains
  a separate live acceptance check. Check host monitoring and scheduled tasks.
- MinIO: internal/Partner isolation, withdrawal/replacement, file validation,
  idempotent reconciliation, interrupted upload/DB failure, missing/corrupt objects,
  audit rollback and no cache/public URL. Verify staged DB bytes remain readable.
- SSO: authorized internal/Admin success, Partner denial, unknown/unlinked identity
  denial, email collision, forged/replayed callback, wrong issuer/audience, MFA,
  local login preservation, role/deactivation enforcement and logout/expiry.
- Rehearsal: fresh install and upgrade compatibility with real disposable
  PostgreSQL and objects; matched restore within the four-hour target; image pull,
  readiness and failed-release safety; existing staging and required CI checks.

### Questions to send the client

1. Are Vault and MinIO already operated by your team? If yes, provide
   their addresses and the responsible contacts. If not, which must we host?
   For MinIO, confirm the exact supported product/version and where files live.
2. For Vault, how should the application identify itself initially (for example,
   a client certificate or an application identity such as AppRole)? Who provides,
   renews and replaces that initial credential, including after a VM restart?
   We need the TLS trust certificate, namespace if used, secret engine/mount/path,
   field names and a read-only application policy. Values travel via an approved
   secure channel, not Git or chat. SMTP host/port/encryption/auth/from/reply-to,
   DB credentials, application signing key, Keycloak client secret and MinIO access
   credentials must have agreed owners and paths. Do not request all privileges.
3. All VM application settings and secrets will come from Vault (confirmed).
   May its initial address/trust settings and protected access identity be supplied
   through mounted files? Does the restriction also cover third-party server
   bootstrap and CI tooling? Confirm the Vault product/version/edition.
4. For the documented central Keycloak/Justice realm, provide application
   registration, exact issuer/discovery confirmation, approved callback/logout URLs
   and test users. Who manages MFA, password strength and login lockout? Agree
   DSI role mappings/assignment ownership and explicit identity linking, with
   local login retained and Partners excluded. If a
   business user is disabled in Keycloak, their standard app login must also be blocked
   (confirmed). Agree the status-check/event mechanism to meet the approved
   maximum five-minute revocation delay for existing sessions; do not treat logout
   alone as a guaranteed disable event.
   Business-user login must fail closed when authoritative eligibility cannot be
   established. Admin participation remains optional; clarify whether any standalone
   Admin is outside this business-user rule, without inventing an exemption.
5. Where are the SMTP settings stored in Vault, and may this VM send mail through
   that server as `noreply-finex@justice.bj`? Confirm the SMTP authentication method
   (password or another mechanism), test recipient and alert recipient.

Missing real values block client-connected integration/rehearsal, not all code
preparation. Proceed with the independent work below while bootstrap details are
pending; do not guess the client authentication method. Disposable contract tests
do not require production credentials. Public routing/certificates and the
operator release procedure remain separate work. The user will deploy through
their established VPN/SSH access; GitHub-to-VM access is no longer required.

### DSI Keycloak guide and approved role ownership

Source: [DSI integration guide v1.0](../ressources/guide-sso-keycloak.pdf), sections
2.2, 3.1–3.5, 4–7, read from its text on 2026-12-10. It documents central Keycloak
and requires DSI application registration, a mandatory base application role,
application-role naming, security checks and DSI approval before production use.
Do not treat the guide as evidence that our client registration already exists.
Submit the application name, exact callback/logout URLs and role codes/descriptions
to DSI. Obtain the assigned client ID, server-side secret where applicable, test
identities and the final role names/claim location; placeholders are not real values.

Approved VM model (not yet implemented):

- DSI-authorized administrators assign business roles in Keycloak (directly or
  through controlled groups). Keycloak supplies the base app-access role and
  Agent/Supervisor/Validator/Admin role information; it does not choose roles
  autonomously. The app displays these roles but does not assign or edit them for
  governed users. Use app-specific roles, not Keycloak server-administrator roles.
- The app validates identity/role information and enforces the mapped permissions
  on the server. It retains project/activity assignments, Partner isolation,
  approval rules, no-self-validation and immutable history. Role mapping preserves
  existing role-based visibility and resource checks; assignments continue to govern
  the actions they currently restrict, without new project restrictions. Optional
  jurisdiction roles in the guide do not authorize changing current visibility.
- Require the base app role for governed users even if another app role exists;
  show the guide's clear access-denied page when it is absent. Preserve existing
  linked identity IDs; do not auto-create/link users or grant Admin by email/name.
- Have one authority for governed role assignment, not two competing edit screens.
  Agree changes to local invitation/role-edit flows and account lifecycle before
  implementation, including protected bootstrap Admin and optional Admin SSO.
  Partners remain outside SSO; do not extend this model to them silently.
- Exactly one business role per person. The mandatory base-access role and any
  non-business grouping metadata do not count as additional business roles. Reject
  missing or multiple mapped business roles; never union permissions or choose
  the most powerful role. Unknown/unmapped roles grant no permissions.
  Role/base-role removal must affect both SSO and retained standard login, and
  existing sessions within five minutes at most, just like account suspension. Define
  authoritative status/role retrieval for local login rather than trusting an old
  token. Keep an audit of effective changes without rewriting historical actions.

Keycloak supports role assignment through its administration console and group
membership ([official administration guide](https://www.keycloak.org/docs/latest/server_admin/)).
Use DSI's existing administration interface first; building an in-app Keycloak
administration console or giving the API broad role-writing permissions is not
part of this scope.

The five-minute limit is a requirement, not verified capability. DSI must supply
an account/role status or event mechanism that can meet it. Test both login routes,
active sessions, missed events and outages; after the allowed freshness window,
fail closed rather than accepting stale eligibility. This check must protect
server requests, not merely hide UI actions. Do not assume an unexpired login
token alone proves current access.

First Admin handoff: no production recipient email has been agreed. The current
operator bootstrap requires explicit `--email` and `--name`; there is no default
Admin email. `noreply-finex@justice.bj` is the mail sender, not the Admin recipient.
Obtain the designated administrator's name/mailbox and, for Keycloak-governed
access, the preassigned base/Admin role and explicit identity binding. Reconcile
the protected bootstrap procedure with this authority before implementation; do
not invent a local exemption, default account or self-service role grant. Do not
run bootstrap or send invitations as part of this planning update.

Guide adaptations to agree with DSI: our proposed backend-managed code/PKCE flow
and server-held tokens versus its SPA examples; server-side renewal versus silent
browser SSO; retained local login/Partner exclusion; final role mapping and session
revocation. Review its header/CSP/rate-limit requirements against current policy
rather than copying sample configuration blindly. The latest Vault-only instruction
supersedes its `.env` examples. Keep exact approved redirect URLs and environment
separation; no frontend secret or browser token persistence. DSI compliance review
and final authorization remain required before real production use.

Keep `deploy/`: Compose, release packaging and operating scripts reference its
SQL provisioning, configuration examples and scheduled-job definitions. SSH
changes who starts deployment, not the need for these files. Adapt existing env
references for Vault in the appropriate implementation slices; do not delete the
folder or add a second deployment framework.

Guide update review: independent review of the two-file planning diff found no
remaining blockers after correcting wording to preserve existing visibility.
`git diff --check` and local reference checks passed. No runtime tests were run
for this documentation-only change; no VM operation or role change occurred.

Approved-decisions update: independent four-file documentation review found no
blocking findings. Updated stale ownership wording to distinguish approved policy
from pending integration details. `git diff --check` passed; bootstrap CLI requires
explicit recipient/name. No runtime tests, email or VM actions were performed.

### Work possible before client configuration arrives

#### Next slice — private MinIO Activity documents and Partner logos (proposed, 2026-12-11)

Outcome: prove that internal users can upload, download and preview Activity
documents and manage Partner organization logos through FastAPI while bytes live
in a private disposable MinIO service. PostgreSQL retains file references,
metadata, permissions and audit. This is
local integration preparation, not activation on the client VM. Implementation
requires approval of this slice; no application changes are made by this plan.

The user confirms there are no existing files in preprod: no file transfer or
backfill is needed there. Preserve PostgreSQL storage/schema compatibility for
staging; an empty preprod database does not authorize rewriting migration history.

Partner user portal features are deferred by the user; internal management of
Partner organizations and their logos is included. The two known Partner annual-PTA
visibility failures remain recorded, not waived or fixed here: the affected tests
return three years, including a draft-only year, where only approved years should
be visible. Before enabling Partner access, resolve that finding and verify scope.
Deferral is not evidence that existing Partner routes/accounts are disabled.
Shared document changes must preserve existing Partner authorization; do not
expand the Partner portal or include its visibility repair in this slice.

Invariants and implementation:

1. Preserve PDF/JPEG/PNG validation, the 20-MiB limit, immutable original bytes,
   withdrawal history, protected previews, no-store responses and atomic database
   metadata/audit. No public buckets, browser-to-storage uploads or signed download
   links; existing API payloads and UI stay the same.
2. Extend the existing Activity document storage seam with one S3-compatible
   adapter, reusing its byte IO for logos while keeping each use case's rules
   separate. No generic provider framework. Use typed, injected settings
   (endpoint, bucket, region if required,
   credentials and TLS trust); no application environment-variable settings or
   committed secrets. Production selection remains disconnected until Vault
   wiring exists. Tests explicitly inject disposable settings. Keep PostgreSQL
   as the existing runtime/staging default; never silently fall back to it after
   a MinIO error. Use bounded requests, reads and retries; redact provider errors.
3. Add an additive migration identifying exactly one storage location per present file:
   existing database bytes or a private bucket/key and exact object version.
   Retain size and SHA-256 independently of the S3 ETag. Preserve existing rows
   and database immutability guards, updating schema verification as required.
   A Partner without a logo has neither bytes nor an object reference; extend
   logo metadata consistency checks accordingly. No migration-history rewrite
   or automatic copying/deletion of stored files. Reads follow each file's saved
   location, independently of the provider selected for new uploads.
4. Upload: authorize and validate first, write to a unique opaque key in a
   versioned private test bucket, verify the stored bytes, then reauthorize under
   the existing mutation lock and commit the reference with its upload audit.
   Remote IO must occur outside long-held database transactions/locks. A failed
   storage operation must not create a successful document record. A failed or
   uncertain database commit must not trigger deletion of a possibly referenced
   object. Document that unreferenced objects can remain; a tested operator
   reconciliation procedure is required before real activation. Automatic cleanup
   is outside this slice and is not a prerequisite in itself.
5. Delivery: authorize and capture immutable reference metadata, fetch and check
   bounded bytes/size/hash outside the database transaction, then recheck current
   session/resource/withdrawal permissions under the existing lock before recording
   delivery audit and returning bytes. Missing, corrupt or unavailable objects
   produce the existing safe storage error without successful delivery audit.
   Withdrawal revokes access without deleting the original object.
   The existing Partner reader shares this storage seam: apply the same safe IO
   sequence there, including final Partner binding, Activity visibility and current
   sharing checks. This is adjacent access protection, not new Partner functionality
   or the deferred annual-PTA repair. Test unsharing during a remote read as well.
6. Logos: preserve PNG/JPEG validation, the 5-MiB limit and image-dimension guard,
   Validator-only changes, required expected-version conflict checks, identical
   upload no-op behavior, existing business audit and private no-store delivery.
   Unlike Activity evidence, the current logo can be replaced or removed. Upload
   a new unique object outside the transaction, then reauthorize and check the
   expected version before atomically replacing its DB reference and audit.
   Failed replacement leaves the old logo usable. Removal clears the current
   reference/metadata with its version increment and audit; it does not delete
   remote bytes in the request. Superseded/unreferenced objects belong to the
   later operator reconciliation procedure, not an invented logo history feature.
   For internal and existing own-Partner reads, check authorization before IO,
   verify bytes, then recheck permission and the current logo reference/version
   under the lock. If replaced/removed meanwhile, do not deliver the stale logo;
   return a controlled conflict/not-found response without an unbounded retry.
   Keep existing successful API shapes and update logo error contracts as needed.

Verification uses disposable PostgreSQL 17 and a real disposable MinIO service,
with no client VM connection or real data. Record the exact server source/image
and digest used; verify provenance and availability before selecting it. The
older version discussion below is not an approved image pin. If a suitable test
artifact cannot be obtained, report the integration verification blocked rather
than treating mocked S3 tests as a MinIO pass.

- Exercise upload, byte-identical download, image preview, withdrawal and existing
  validation; anonymous/direct bucket access must fail.
- Verify denial before storage access and revocation/withdrawal during remote IO;
  no bytes or successful delivery audit may escape after the final denial.
- Cover missing/corrupt objects, service outage, and failed/uncertain DB commits;
  verify no dangling successful document and no unsafe object deletion.
- Exercise logo upload/read, identical-upload no-op, replacement, removal, stale
  writes and replacement/removal during reads; test existing role/Partner isolation,
  size/type/image validation and truthful business audit on success and failure.
- Run migration/guard checks on fresh and existing PostgreSQL-backed document
  and logo fixtures, plus the affected document/logo/API regression tests. Include
  mixed PostgreSQL/MinIO rows with MinIO selected for new uploads to establish
  reads follow persisted locations. These are disposable compatibility fixtures,
  not a preprod backfill. Preserve staging's database-backed workflow and report
  deferred Partner failures separately.
- Record exact commands, candidate and results; perform focused lint/type checks.
  End implementation with a separate review-only agent inspecting requirements,
  actual diff, surrounding code and evidence. Fix blocking findings and return
  the candidate to that reviewer before committing the slice on `preprod`.

Excluded: financial attachments, live Vault retrieval, SMTP/SSO,
client-service installation, VM configuration, deployment, real-file migration,
generic storage frameworks, queues and automatic cleanup. Financial attachments
remain a subsequent internal-user storage slice, not a deferred Partner feature.
Production activation also requires client-approved MinIO hosting/version/access,
private versioned bucket policy, orphan reconciliation, and coordinated database
plus object backup/restore evidence against the accepted 24-hour loss window,
30-day retention and four-hour recovery target. A PostgreSQL-only backup will
not recover MinIO file bytes. No public/sensitive use is enabled by this slice.

#### Next slice — MinIO configuration wiring (planned)

Outcome: prepare the existing Activity-document and Partner-logo adapters to
consume validated, in-memory configuration supplied by the future Vault loader.
This is application preparation, not live Vault integration or deployment.
Staging retains PostgreSQL storage. VM configuration must explicitly select
MinIO; missing or invalid required values must fail configuration validation,
never silently select PostgreSQL. Reads continue following persisted locations.

Implementation boundaries:

1. Extend `app/core/vm_settings.py` with the normalized storage contract: backend,
   endpoint, bucket, access key, secret key, TLS trust configuration where needed,
   and bounded connection/read timeout and retry settings. Reuse or adapt the
   existing `MinioSettings` instead of creating competing configuration models.
   Require HTTPS and certificate verification for VM settings; any disposable
   local HTTP fixture is test-only. Hide credentials in representations and
   validation errors. No environment, generated file or hard-coded-secret fallback.
2. Add a small explicit application-construction hook for validated storage
   settings and use the existing dependencies for both document readers and both
   logo readers/writers. Construct/reuse the clients per application, not per
   request. Preserve the current construction path for staging. Do not invent a
   generic provider registry or a Vault authentication method.
3. Set finite connection/read timeouts and a bounded retry policy in the MinIO
   transport. Keep uncertain writes safe: no application-level upload replay or
   object deletion after an uncertain outcome. Document that socket timeouts are
   not a guaranteed total request deadline. Preserve controlled storage errors.
4. Document the normalized values and placeholder-only example in README. These
   are the values the future Vault adapter must supply, not a VM configuration
   file. Missing configuration is a construction failure; live service readiness,
   versioning/private-bucket verification and Vault startup wiring remain later
   integration work. Do not claim the current readiness endpoint proves MinIO.

Prerequisite verification: the preceding slice remains incomplete in runtime
evidence. Re-establish disposable PostgreSQL and check the tightened migration
against the exact runtime schema manifest (the guard still contains the hash
recorded before the constraint correction). If mismatched, correct the guard
with measured evidence before treating this candidate as usable. Exercise the
MinIO path through the real controllers, including session closure and logo
media-type persistence; adapter-only tests cannot establish these outcomes.
Record discovered prerequisite defects explicitly and fix bounded corrections
needed for this wiring; stop if a major contract/architecture change is needed.

Focused checks:

- Valid/invalid settings, HTTPS/trust and secret-safe errors/representations;
  invalid MinIO settings never fall back to PostgreSQL.
- Application dependency wiring selects the intended adapters across internal
  and existing Partner routes; unchanged staging setup still uses PostgreSQL.
- Transport timeout/retry settings and safe failure conversion using controlled
  doubles. These checks do not count as a real MinIO integration pass.
- Disposable PostgreSQL tests for fresh migration/guard, PostgreSQL compatibility,
  mixed-location delivery, and permission/reference changes during simulated
  remote reads; verify denied delivery produces no success audit.
- Focused Ruff/mypy, configuration/API regressions and `git diff --check`; record
  actual commands, candidate and results. An unavailable test service remains an
  open gate rather than evidence of success.

External inputs remain: Vault address, authentication/bootstrap delivery method,
  mount/path/field mapping, MinIO operator/endpoint/bucket/credentials and CA trust.
  No client question blocks this preparation. Live activation additionally needs
  private versioned storage, real-service tests, coordinated object/database
  restore evidence and the existing hosting/security approvals.

Excluded: live Vault calls, SMTP/Keycloak changes, financial attachments, file
migration, VM installation/deployment, public access and backup implementation.
Work stays on `preprod`; no automatic VM delivery. Update this plan with actual
progress and unresolved evidence. End implementation with a separate review-only
agent inspecting requirements, diff, surrounding code and results; fix blocking
findings and return the candidate to that reviewer before declaring completion.

#### Combined recovery rehearsal (application restore blocked, 2026-12-11)

Historical failure record: the local application blocker below was subsequently
resolved by the restore-compatible schema verification slice below. Operational
activation and client-service recovery remain unverified.

Outcome: prove on disposable PostgreSQL 17 and MinIO that one recovery point
restores records and private files together. The user agreed on 2026-12-11 to
the local pause-and-measure approach. The service-level feasibility check passed;
the subsequent actual-application restore failed its schema integrity guard.
Keep temporary tests, service setup and credentials outside commits; record
results here. No VM access, deployment, live schedule, application/schema change
or staging change belongs to this slice.

Current gap: `scripts/vm-backup.sh` saves only PostgreSQL, publishes after dump
validation/checksum and applies 30-day retention. `scripts/vm-restore.sh` requires
a separate empty database. Both still depend on the older environment-file
configuration. Neither establishes recovery of MinIO files under the approved
Vault-only VM configuration contract.

Invariants: recover exact object versions, sizes and hashes referenced by the
restored database, including Activity documents, Partner logos and all three
financial attachment types. Preserve permissions, sharing/withdrawal state,
financial immutability and readability of historical PostgreSQL bytes. Treat
database and objects as one recovery point: missing/corrupt objects invalidate
it. Failed captures must not prune previous valid points. Preserve every version
needed by any recovery point retained during the agreed 30 days. Restore into
isolated empty targets only; no automatic live switch or reference rewriting.

Execution plan:

1. Inventory persisted references and backup/restore, monitor and release consumers.
   Reuse the PostgreSQL dump/restore seam and disposable MinIO artifact; record
   exact source/image versions. Keep backup bytes and metadata private.
2. Prove version-preserving recovery first. Do not assume ordinary copying or
   re-uploading keeps MinIO version IDs. Evaluate a supported recovery method
   against the exact disposable service. Any filesystem capture must stop that
   disposable MinIO, include all required storage/configuration and restore using
   a compatible image; success proves only that topology. If recovery requires
   client-managed facilities or changing application references, stop and present
   that dependency instead of adding remapping or bypassing immutable triggers.
3. For this local rehearsal, pause application writers and scheduled jobs and drain
   in-flight work before the matched capture; keep sources unchanged until it
   completes. Measure the full interruption, from blocking new work until the
   local app is usable again, separately from capture and restore durations.
   Present the measured pause, test data volume and limits to the user before
   proposing a production window. No client VM interruption is authorized.
4. Restore into a fresh disposable database and separate private MinIO target.
   Validate every referenced version against stored size/hash, then check protected
   downloads through the app: original versions despite newer versions, replaced
   logos, withdrawn/shared document permissions, all three financial types and
   legacy database bytes. Exercise missing/corrupt objects and interrupted capture:
   reject incomplete recovery sets and preserve existing recovery points.
5. Record capture, restore and verification times, data sizes, temporary space and
   estimated 30-day footprint. Targets remain at most 24 hours of lost work and
   four hours to recover. Tiny test data cannot certify production timing/capacity;
   the eventual schedule must account for completion time and failed runs.
6. Update this plan with evidence and the smallest operational follow-up for
   combined publication, retention, monitor/release checks and operator guidance.
   Do not make the current database-only monitor report complete MinIO protection.
   Vault-backed operator configuration and backup encryption/key recovery remain
   activation dependencies; no environment-secret workaround is authorized.
7. End with a separate review-only agent inspecting requirements, actual artifacts
   and evidence. Resolve blocking findings and return corrections for review.

Questions/dependencies (not blockers to disposable verification):

- Settled for local testing: use the simple pause-and-capture approach and measure
  its interruption. Production daily downtime remains undecided; return with
  measured results and a concrete choice rather than asking for approval now.
- Client: who operates MinIO and its backups, and can their recovery method restore
  the exact historical file versions referenced by the app? If we operate it,
  confirm storage topology and backup permissions; do not assume filesystem access
  to a client-managed service.
- Before real-data activation: approved Vault bootstrap/operator access, backup
  encryption and recovery-key custody, and a restore procedure usable during a
  service outage. Backups stay on the VM as requested; loss of the VM also loses
  those backups. No external storage or alternative S3 provider is proposed.

Initial feasibility evidence only (not completion): a PostgreSQL 17 database
containing a stand-in attachment-reference table and a versioned MinIO object was
dumped, and MinIO data was captured with its service stopped, then restored into a new database
and a separate MinIO data directory using the same reviewed disposable image
(`mjl-minio-test:9e49d5e7`). The exact object version ID, database reference,
size and SHA-256 were preserved; a newer version remained separately readable.
The capture took 0.335 seconds and restore plus verification took 0.980 seconds
for tiny test data. Deleting the restored referenced version caused the required
read to fail, so a missing object was detected rather than accepted. This is
service-level evidence only: it does not measure the application maintenance
window, production capacity, encryption, client MinIO recovery or the four-hour
target. The stopped-data-directory method is topology-specific and must not be
assumed for a client-managed MinIO service.

Correction to the earlier cleanup/completion report: the old harness and data
archives remained in `/tmp`; only its containers were removed. The three old
data directories and the first application-test run's root-owned MinIO leftovers
were explicitly removed during this follow-up. Temporary harnesses and redacted
diagnostic evidence remain outside the repository for reproducibility; none are
committed. No real client data or credentials were used.

Application follow-up, tested against `64ba1d57a0e6d828fc6ba3bdea01db5c3b894217`:

- Used the actual migrated schema and API-created records: Activity documents
  (shared, private, withdrawn), replaced Partner logo, all three financial
  attachment types, and legacy PostgreSQL document/financial bytes. Source-side
  protected downloads and permission denials passed before capture. Restored
  database references exactly matched all seven referenced MinIO versions and
  every byte count/SHA-256 checked through the production object-store adapter.
  Newer versions at the same keys did not replace the referenced bytes.
- A temporary local ASGI maintenance wrapper rejected new requests with 503;
  there were no in-flight requests or scheduler jobs in this sequential fixture.
  It stayed closed through the database/object capture and MinIO restart. The
  measured pause until source PostgreSQL and MinIO downloads worked again was
  **1.123 seconds**, including **0.226 seconds** of capture/checksum work. This
  does not exercise Nginx/Compose drain or a loaded VM.
- The temporary bundle checker rejected missing archives, changed archive bytes
  and an interrupted set lacking its completion manifest, while the previous
  complete set still verified. This is rehearsal logic, not an implemented
  operational backup/retention guarantee. The seven referenced files totalled
  1,105 bytes; the database occupied 11,179,699 bytes; the complete compressed-DB
  plus uncompressed-object bundle occupied 400,242 bytes. Thirty identical copies
  would be 12,007,260 bytes, an illustration only, excluding production growth,
  filesystem overhead and other VM storage. Temporary files before restore used
  1,529,723 bytes; peak restore disk use was not measured.
- **P1 blocker:** after `pg_dump -Fc` / `pg_restore --single-transaction`, the
  first restored protected download returned **409 `eligibility_unverified`**.
  `AuthService.environment_verified` rejects the restored schema's fingerprint.
  A minimal fresh-schema dump/restore reproduces this without application data:
  PostgreSQL renders some CHECK constraints and partial indexes differently
  (array-level casts become per-element casts, and parentheses regroup). The
  guard hashes exact definition text, so the restored representation fails the
  fixed hash at `backend/app/controllers/authentication.py:392`.
- Time to the failed restored-app probe was 1.812 seconds; this is **not** recovery
  time. Restored-route success, restored permission/withdrawal/legacy delivery,
  missing/corrupt restored-object API checks and the four-hour target remain
  unverified. No guard bypass or schema/reference rewriting was performed.

Commands/results (from `backend`, with `PYTHONPATH=.` and the disposable owner
`TEST_DATABASE_URL` at loopback port 55442; no client connection):

```text
.venv/bin/python -m pytest -q /tmp/mjl-app-recovery-dU78Zg/test_recovery.py --tb=short --show-capture=no
  final run: 1 failed, 5 warnings in 18.25s (schema guard rejection)
.venv/bin/python -m pytest -q /tmp/mjl-app-recovery-dU78Zg/test_schema_restore.py --tb=short --show-capture=no
  diagnostic run: 1 failed, 4 warnings in 1.86s (fresh/restored manifest mismatch)
```

Earlier attempts failed on disposable setup (shared TestClient IP throttle,
root-owned cleanup, and diagnostic AST parsing); they are not passing evidence.
The fixture alone uses a 1,000-request bound for its shared address; application
policies are unchanged. Warnings were the existing TestClient deprecation, tar
extraction deprecation, and cleanup warnings for now-removed root-owned files.
MinIO image: `sha256:62853895a66a18a63602cff086ffc5ba6dbf573eb8a818b9cabf01ecb11e1e14`.
PostgreSQL image: `sha256:ab20e934b27ba3ff927c1b4c9ff8cf6c32f315f743efe68dd3441182a87fb085`.
Owner-role restore, synthetic authentication and loopback HTTP MinIO do not verify
production grants, Vault bootstrap, TLS or restricted service credentials.

Next correction proposed: make schema verification accept verified equivalent
fresh/restored definitions while retaining fail-closed checks for changed rules,
then rerun these actual-app recovery checks. This requires a separately reviewed
application/security change; no such change is included here. Client MinIO
topology and approved recovery method remain later activation dependencies.
The independent reviewer confirmed the exact-text fingerprint blocker and the
limits of partial evidence. Recovery remains blocked, not complete; this slice
does not authorize operational activation.

#### Restore-compatible schema verification (implemented, 2026-12-11)

Outcome: a legitimate PostgreSQL 17 restore passes the existing application
schema guard and protected recovery checks, while altered database rules remain
rejected. Plan reviewed; implementation authorized on 2026-12-11. Changes
belong on `preprod`; no push, VM deployment or staging configuration change.

Chosen approach: first evaluate a small, explicit allowlist of **whole-schema
fingerprints** for this migration head: the current fresh-migration fingerprint
and a reviewed, reproducible dump/restore fingerprint. This retains exact matching
over the entire existing manifest. It does not infer SQL equivalence at runtime,
remove casts/parentheses with regexes, or accept a fingerprint supplied by a live
database/operator. Prefer this bounded correction over a SQL normalization layer.
The second fingerprint is conditional on the verification below; it must not be
added merely because a failed restore produced it.

Invariants and impact:

- Keep schema inventory, migration head, search-path, ownership-context and
  required-constraint checks. Preserve the existing column/default, constraint,
  index, trigger and function definitions included in the manifest.
- Both complete fingerprints are source-controlled expectations tied to the
  same reviewed migrations. Any unrecognized schema still fails closed. Never
  auto-learn hashes or select individual permitted object definitions to assemble
  an otherwise unreviewed schema.
- No migrations, stored data, financial references, permissions, API contracts,
  file storage or backup schedule change. The only intended behavior change is
  accepting the verified restored representation. Fresh staging databases must
  continue to pass the existing provider-compatibility rules.
- Main risk: accepting a hash whose differences have not been fully inspected,
  or assuming one restore representation stays stable. Review the complete
  manifest diff and repeated restores before deciding the implementation.

Implementation sequence:

1. Reuse the temporary failing restore harness and produce manifests from a clean
   migration at the candidate head, its first PostgreSQL 17 dump/restore, and a
   second dump/restore of that restored database. Independently compare every
   difference, including casts and regrouped boolean expressions; do not classify
   every textual difference as harmless automatically. Record exact server/tool
   versions and hashes. Confirm the same restored manifest for the API-populated
   database so user data cannot affect the acceptance decision.
2. If the fresh/restored variants are equivalent and repeatable, replace the
   single expected fingerprint with the bounded pair in the existing guard seam.
   Document which variant each hash represents and that migration changes require
   revalidation of both. Reuse existing code; no new abstraction unless needed for
   clear ownership. If repeated restores produce new variants or any difference
   is not understood, stop with evidence and revise this plan before introducing
   normalization or broadening the allowlist.
3. Verify fresh and restored acceptance and explicit rejection after controlled
   tampering on disposable copies: changed CHECK rule under the same name,
   altered partial-index predicate, disabled/replaced immutability trigger or
   changed function body, and changed column/default. Reuse existing lifecycle,
   migration-head and provider/search-path tests; exercise the modified guard
   through affected recovery/business routes. Do not weaken failure assertions.
4. Rerun the actual-app PostgreSQL/MinIO rehearsal: exact version/size/hash checks,
   protected downloads for Activity files, replaced logos, all three financial
   types and legacy PostgreSQL bytes; shared/private/withdrawn and denied reads.
   Finish the previously unreached missing/corrupt restored-object checks and
   incomplete/corrupt bundle cases. Measure local source pause and successful
   restore-to-app-use separately. Keep the Nginx/drain, production-volume,
   grants/Vault/TLS and four-hour-target limitations explicit.
5. Run focused existing guard/staging compatibility checks, lint/type checks for
   touched Python and `git diff --check`. Record exact candidate and actual
   results, including failures/skips. Keep temporary tests, fixtures, data and
   setup outside commits as requested. Update this existing plan, project status
   and the standards adoption record if the guard implementation changes.
6. Finish with a separate review-only agent inspecting the actual implementation,
   both manifest variants, complete diff and test evidence. Fix blocking findings
   and return corrections to the reviewer. Leave reviewed implementation/docs on
   `preprod` uncommitted until the user asks for a commit; keep temporary tooling
   outside the repository. No production readiness
   claim follows solely from these checks.

No new client input is required for this correction. Live MinIO recovery method,
Vault configuration and production interruption approval remain later gates.
Progress: implemented with the existing guard, without new helpers or SQL
normalization. Both complete manifest expectations retain the same 974 entries.
Independent review of all 54 changed entries found 48 CHECK constraints and five
partial indexes with equivalent array/per-element casts, plus one CHECK with
equivalent AND grouping. No column, function or trigger definition changed.
The first restore, second successive restore and API-populated restore all use
the same restored fingerprint:

- Fresh: `b1a8d3f852a5fe4679051de49f89aa48652bb3fe8c049374d40536b6c5a97423`.
- Restored: `79cdcac4a81d15a06cf470a34192de80e4240875f5679aced972aaf71e125c9b`.

Candidate: uncommitted changes on `preprod`, based on
`12fd97cecda706643350448bc053ccf0d90963c2`, migration head
`0061_financial_storage`. Final `backend/app/controllers/authentication.py`
SHA-256: `a05eb1bf5ad1d37560a0b4435244a462e1741e02803c765def542ac6b0d5b72a`.
PostgreSQL server, pg_dump and pg_restore are **17.11**; PostgreSQL and MinIO
image IDs are those recorded in the historical rehearsal above. The only source
edit after runtime verification was moving fingerprint comments onto separate
lines to satisfy lint/format; behavior and hashes were unchanged.

Verification commands from `backend`, with `PYTHONPATH=.` and disposable
`TEST_DATABASE_URL` on loopback port 55442:

```text
.venv/bin/python -m pytest -q /tmp/mjl-app-recovery-dU78Zg/test_schema_restore.py /tmp/mjl-app-recovery-dU78Zg/test_guard_tamper.py --tb=short --show-capture=no
  15 passed, 1 warning in 27.15s
.venv/bin/python -m pytest -q /tmp/mjl-app-recovery-dU78Zg/test_recovery.py --tb=short --show-capture=no
  1 passed, 1 warning in 22.97s
.venv/bin/python -m pytest -q tests/auth/test_lifecycle.py tests/auth/test_recovery.py -k 'local_database_allows_provider_metadata or local_provider_support_rejects or synthetic_database_still_rejects or eligibility_requires_verified_database or guard_rejects_unknown_schema or delivery_and_inspection_fail_closed_on_provenance_or_schema or valid_recovery_preserves_identity' --tb=short --show-capture=no
  18 passed, 114 deselected, 1 warning in 31.36s
.venv/bin/ruff check app/controllers/authentication.py
  passed
.venv/bin/ruff format --check app/controllers/authentication.py
  passed
.venv/bin/mypy app/controllers/authentication.py
  passed (one source file)
```

Before the implementation, the same restore-acceptance test failed on the
restored guard: 1 failed, 1 warning in 3.88s. Afterward it passed for fresh and
two successive restored databases. Fourteen negative cases rejected changed
CHECKs, partial-index predicates, trigger enablement, function bodies, column
types/defaults and migration heads on fresh/restored databases. Existing focused
tests additionally covered provider metadata, schema shadowing, unknown schema,
context binding and password recovery. The full authentication suite was not
run; the 114 deselections are not passes. Each pytest warning is the existing
Starlette TestClient/httpx deprecation. Initial lint found overlong inline
comments; moving them above the hashes resolved both lint and format checks.

The actual application rehearsal now succeeds: seven exact MinIO references
(1,105 bytes), ten protected downloads (including replaced logo, all three
financial attachment types and legacy PostgreSQL bytes), and twelve denied
downloads. Newer object versions did not replace referenced bytes. Removing a
referenced version and separately corrupting actual restored object bytes both
returned sanitized 503/no-store through the API; unchanged source downloads
still succeeded. Temporary bundle checks rejected missing/corrupt/incomplete
sets and preserved the valid recovery set.

Measured local source pause: **1.180s**, including **0.291s** capture/checksum.
Restore to first protected download: **2.075s**; restore plus all successful and
denied route checks: **3.607s**. Database: 11,179,699 bytes; bundle: 400,292 bytes;
thirty identical copies: 12,008,760 bytes; temporary files before restore:
1,529,923 bytes. This sequential ASGI test had no concurrent writers/jobs and
does not test Nginx/Compose draining, peak disk use, production grants/Vault/TLS,
client MinIO topology or production timing. It cannot certify the four-hour
recovery target or approve a daily interruption. Operational combined backup,
retention and monitoring remain separate work.

Disposable MinIO containers and restore databases were removed; temporary
harnesses and diagnostic evidence remain outside the repository, uncommitted.
No deployment or commit was performed. Separate read-only specification/security
and standards reviewers inspected the complete diff, surrounding guard, manifests,
temporary test sources and recorded results; neither found blocking or actionable
findings. They did not rerun runtime tests. Final `git diff --check` passed.
Future schema migrations must revalidate both fingerprints against
fresh and restored databases; passing migrations alone is insufficient evidence
for recovery compatibility.

#### Financial attachments — MinIO slice (implemented, 2026-12-11)

Outcome: décaissement, virement and reversement attachments use the selected
private storage backend without changing routes, validation, financial facts,
approval rules or permissions. PostgreSQL remains staging's default; existing
PostgreSQL attachments remain readable. No file backfill or client deployment.

Invariants: request attachment bytes and references are immutable; an unavailable
store cannot leave a submitted request or audit behind. Remote operations must
not hold database transactions. Authorize before remote writes and recheck all
submission rules at commit; capture scalar references for reads and reauthorize
before delivery. Unreferenced objects from failed commits remain private; no
automatic deletion or lifecycle policy is introduced.

Implementation: reuse the MinIO object client and validated storage selection;
add backend/key/version columns and database constraints/immutability protection
to the three request records through an additive migration. Keep API/UI payloads
unchanged and preserve no-store delivery and sanitized storage failures.

Verification: temporary local API tests with disposable PostgreSQL/MinIO cover
all three requests, privacy, immutable delivery, outage rollback and legacy reads.
Verify fresh and predecessor migrations, downgrade refusal with remote evidence,
schema guard, focused existing finance checks, Ruff and mypy. Keep temporary
tests/build setup outside commits; record actual results here. Finish with a
separate review-only agent, fix findings and return the candidate for review.
Client TLS/credentials, Vault startup and combined restore remain separate gates.

Implemented the three route/dependency paths, shared financial byte adapter,
preauthorized upload and post-read authorization, plus migration
`0061_financial_storage`. PostgreSQL reads now also verify stored size/hash.
Schema verification retains fail-closed behavior with the measured fingerprint
`b1a8d3f852a5fe4679051de49f89aa48652bb3fe8c049374d40536b6c5a97423`.
An initial revision identifier exceeded Alembic's length limit; it was shortened
before successful migration verification. No production configuration changed.

Temporary verification harnesses are excluded from commits. Historical commands
below ran from `backend/`, with an isolated `TEST_DATABASE_URL`,
`UV_CACHE_DIR=/tmp/mjl-uv-cache`, and the previously recorded local image
`MJL_TEST_MINIO_IMAGE=mjl-minio-test:9e49d5e7` where needed:

- `MJL_TEST_DATABASE_ROLE=runtime uv run pytest -q
  tests/execution/test_local_financial_minio.py -k financial_real
  --tb=short --show-capture=no`: **3 passed, 1 deselected**, 45.12 seconds.
  All three routes verified actual upload/download, absent database file bytes,
  admin denial/unknown-activity rejection, immutable version delivery, rejected reference
  mutation, outage rollback without request/audit, restart, and revocation during
  a remote read. The first single-flow red test failed before implementation;
  its initial implemented décaissement run then passed.
- `MJL_TEST_DATABASE_ROLE=owner uv run pytest -q
  tests/execution/test_local_financial_minio.py tests/test_local_manifest.py
  --tb=short --show-capture=no`: **6 passed**, 57.60 seconds. Adds downgrade refusal
  with actual remote references for each request type, preserved PostgreSQL bytes
  across downgrade/upgrade and during a MinIO outage, fresh/predecessor schema
  fingerprint equality and application backend selection/cleanup. No schema
  source changed after fingerprint measurement.
- `MJL_TEST_DATABASE_ROLE=runtime uv run pytest -q
  tests/execution/test_disbursement.py tests/execution/test_virement.py
  tests/execution/test_reversement_requests.py -k 'bounded_disbursement_details or
  no_greater_than_approved_disbursement or requires_an_agent_entered_amount or
  confirmed_virement_reads_follow_reversement_review or
  transfer_blocks_new_reversement_submission or cancellation_or_return_releases'
  --tb=short --show-capture=no`: **10 passed, 76 deselected**, 99.50 seconds.
  These are focused PostgreSQL-default regressions, not a full backend run.
- `uv run pytest -q tests/core/test_vm_settings.py
  tests/execution/test_document_storage.py --tb=short --show-capture=no`:
  **32 passed, 2 setup errors** (missing disposable database URL), 2.24 seconds.
  An earlier restricted-sandbox run stalled in TestClient and was interrupted;
  it is not passing evidence. With the disposable URL and runtime role supplied,
  `uv run pytest -q tests/execution/test_document_storage.py -k failed_storage
  --tb=short --show-capture=no`: **2 passed, 5 deselected**, 11.06 seconds.
- Ruff checks and formatting passed on all 16 changed/new Python files; mypy
  passed on those same 16 files. `git diff --check` passed.

Runs emitted the existing Starlette TestClient deprecation warning. Real-client
TLS, scoped credentials, file retention/orphan handling and combined restore
remain operational gates; no temporary test/build setup belongs to this commit.

#### Local real-MinIO verification (2026-12-11)

Build the upstream source at `9e49d5e7a648f00e26f2246f4dc28e6b07f8c84a`
(`RELEASE.2025-10-15T17-29-55Z`) for disposable local testing only. Earlier
downloads were inspected before completion; the checkouts now resolve to that
commit. No client credentials, VM changes or replacement storage product are
needed. Use loopback-only MinIO, generated test credentials and a private,
versioned bucket with isolated PostgreSQL fixtures. Exercise actual API upload
and download, denied access, storage failure and persistence across a MinIO
restart; repair bounded defects and rerun affected checks. Keep production
configuration and staging behavior unchanged. Record source/image provenance,
commands, results and cleanup; obtain independent read-only review before commit.
Combined restore, live Vault and client-service acceptance remain separate slices.

The source build succeeded using a temporary local Dockerfile; local image
`mjl-minio-test:9e49d5e7` has ID
`sha256:62853895a66a18a63602cff086ffc5ba6dbf573eb8a818b9cabf01ecb11e1e14`.
The first build was cancelled, then restarted successfully. Two live failing runs
confirmed `DetachedInstanceError`: internal and Partner document readers used an
expired ORM object after their authorization transaction closed. Both now use
the already-captured scalar reference, retaining post-read authorization,
sharing/withdrawal checks, hash verification and audit. No schema changes.
The fixture also refreshes its local client after Docker reassigns an ephemeral
port on container restart. Production configuration is unchanged.

The verification harness and build setup were temporary local artifacts, excluded
from the commit at the user’s request. The following records the command executed
before their removal, not a repository setup instruction.

Final real-service command (from `backend/`, disposable PostgreSQL URL supplied):
`MJL_TEST_MINIO_IMAGE=mjl-minio-test:9e49d5e7 MJL_TEST_DATABASE_ROLE=runtime
UV_CACHE_DIR=/tmp/mjl-uv-cache uv run pytest -q tests/execution/test_real_minio.py
--tb=short --show-capture=no` — **1 passed**, one existing Starlette deprecation
warning, 33.98 seconds. This covers PNG/JPEG/PDF, protected internal and shared
Partner delivery, logo replacement, anonymous object denial, pinned version reads,
outage rollback, PostgreSQL legacy reads and restart persistence. The default
opt-in-disabled run was **1 skipped**, not a service verification pass.
Ruff on both controllers and test files and mypy on both controllers passed.
Independent review corrected fail-fast source verification and partial-start
cleanup; the same reviewer inspected the subsequent controller corrections.
Client TLS, scoped credentials, Vault startup and combined restore are unverified.

Affected regression evidence (same candidate, no migration changes):

- `MJL_TEST_DATABASE_ROLE=runtime uv run pytest -q
  tests/execution/test_documents.py tests/partner_portal/test_partner_documents.py
  --tb=short --show-capture=no`: **35 passed, 7 failed**, 227.74 seconds. All seven
  failures were explicit test DDL denied to the runtime role (three schema guards
  and four migration tests), not application request failures.
- With the same disposable PostgreSQL URL, `MJL_TEST_DATABASE_ROLE=owner` and
  the same paths/options plus `-k 'unexpected_document_schema or
  unexpected_withdrawal_schema or document_migration_round_trip or
  predecessor_documents or used_withdrawal_migration or used_document_migration
  or sharing_after_closure'`: **7 passed, 35 deselected**, 29.35 seconds.
  This is a focused rerun, not a replacement full-suite pass. Both runs emitted
  the existing Starlette warning. The application workflow run retained the
  restricted role; only intentional schema-manipulation tests used the owner.
- Final container inventory found no remaining disposable MinIO test containers;
  the clean source checkout still matched the pinned commit. Build inputs/image
  remain local for reruns. No client VM or production credentials were used.

#### Review correction — MinIO configuration wiring (2026-12-11)

Plan: fix the reviewed session-lifetime regression in both logo readers using
captured object references, retaining fresh authorization/reference checks after
remote reads. Require explicit storage selection and nonempty credentials; hide
credentials in converted adapter representations. Verify configuration rejection
and redaction, real disposable-PostgreSQL logo delivery through both routes with
a controlled object store, and application dependency selection. Keep staging's
default and public API unchanged. No live Vault/MinIO or VM deployment is included.
Finish with a separate review-only agent; resolve findings before committing.

#### Progress — MinIO configuration wiring (corrected, 2026-12-11)

The candidate now validates a Vault-shaped `storage` mapping, including HTTPS,
private bucket credentials, secret-safe representations and bounded transport
values. Application construction can select shared MinIO adapters from validated
settings while preserving the PostgreSQL default for staging. MinIO transport
requests now use finite connect/read timeouts and bounded retries. Focused
configuration, storage and adapter checks pass. A subsequent review overturned
the earlier clean review: passing expired ORM instances outside the logo read
transaction broke MinIO delivery; missing backend values defaulted silently and
converted settings exposed secrets in their representations. These are corrected.
Request-level regression tests also exposed missing media-type persistence on
MinIO logo upload; that bounded prerequisite correction is included.

Verification of the correction against parent `06be97bb`: configuration regressions
first failed (4 failures), then passed. Both logo endpoint regressions first failed
on upload and, after media-type correction, failed on delivery. After fixing reads,
the combined command below passed all 37 tests with no deselections, using isolated
databases created and dropped by fixtures on disposable PostgreSQL 17. It includes
fresh migrations and ordinary authentication guards, both internal/Partner logo
delivery paths and removal during remote reads, plus PostgreSQL document/logo
regressions and app-lifespan storage selection. External object IO uses a controlled
double; this is not a real MinIO integration test. A single existing Starlette
TestClient deprecation warning remains.

```sh
MJL_TEST_DATABASE_ROLE=runtime TEST_DATABASE_URL='<disposable PostgreSQL URL>' \
UV_CACHE_DIR=/tmp/mjl-uv-cache uv run pytest -q \
  tests/core/test_vm_settings.py tests/planning/test_partner_logo.py \
  tests/execution/test_document_storage.py --tb=short --show-capture=no
```

Focused Ruff check/format checks passed for all five touched Python files; mypy
passed for the three changed implementation files. `git diff --check` passed.
The separate migration/schema-manipulation suite has not been rerun; earlier
ownership-related failures remain distinct from this successful focused run.
Live MinIO/Vault integration, transport fault testing and combined restore remain
open gates. The separate read-only reviewer found no remaining blockers in the
corrected code, tests and documentation. Their additional sandbox test invocation
was interrupted after stalling at TestClient startup (exit 130); it is not counted
as a pass. The completed 37-test run above supplies the runtime evidence.

#### Progress — Activity document storage preparation

#### Progress — MinIO adapter and file references (implemented, 2026-12-11)

The candidate now has additive storage references for Activity documents and
Partner logos, a pinned MinIO Python client, and injected MinIO adapters. The
existing PostgreSQL implementation remains the default dependency, so staging
continues to store bytes in PostgreSQL. The runtime schema guard and manifest
were updated for migration `0060_object_storage_references`; no preprod file
backfill is performed. MinIO remote writes are prepared before the final database
transaction for new Activity uploads and logo replacements, then references are
reattached only after fresh authorization/version checks. Reads verify bytes and
recheck the current logo reference before delivery.

Focused PostgreSQL document/logo regressions previously passed (6 tests), and adapter integrity
tests pass (5 tests). A later broader run reached 43 passing tests but seven
schema-manipulation tests failed because the disposable database user did not
own tables; a subsequent rerun could not connect after that disposable
container became unavailable. The proposed MinIO server image could not be
pulled from the public registries checked, so real MinIO integration and mixed-
location race tests remain verification gates. No client VM or real data was
used. Independent review found no blocking code defect after the corrections;
these verification limits remain explicit and are not a production-readiness
claim.

#### Review correction — MinIO storage safeguards (2026-12-11)

The follow-up review correction now maps MinIO and urllib3 transport failures to
the controlled storage error, rechecks all captured Partner-logo metadata after
remote reads, and tightens the migration constraint so empty, PostgreSQL and
MinIO logo rows cannot omit their required backend, media type or digest fields.
Ruff, mypy and the focused adapter tests pass. Real MinIO integration remains
unverified because no usable server image was available; runtime MinIO selection
also remains gated on the later Vault configuration slice.

This slice routes Activity upload and internal/Partner download/preview through
one PostgreSQL storage implementation with two operations: write and read. It
owns bytes, size and SHA-256 consistency; existing use cases retain authorization,
locks, withdrawal/sharing rules, transactions and audit. Reads fetch the content
column only after authorization and verify its size/hash before delivery audit.
Unavailable or inconsistent bytes produce a safe, non-cacheable 503 response;
failed writes roll back document metadata and upload audit together.

No schema/migration, successful document payload, file limit, staging provider or
frontend change is needed. Failures use the existing error shape with code
`document_storage_unavailable` and status 503. No backend registry, object cleanup job, MinIO client,
credential setting or VM action is added. Finance attachments and Partner logos
remain outside this bounded slice. The concrete PostgreSQL implementation is
injected at the existing routes; no speculative provider framework is needed.

Checks cover upload/download, validation, withdrawal/replacement, Partner sharing,
denied access before storage, storage failures and absence of false success audit.
Use disposable PostgreSQL 17 and the existing document workflow tests; finish
with separate review-only inspection. The later MinIO slice still requires
additive storage references and DB guards, an approved client/service contract,
and external IO outside long-held transactions with reauthorization before
commit/delivery. This preparation is not a drop-in activation of remote storage.

Verification candidate is based on `51edfc70`. The Partner approval test helper
needed one prerequisite correction: create the 2028 PTA required by its existing
2027–2028 plan before submitting (the failure was `409 pta_required`). This changes
test setup only and retains the approved business rule. Against this candidate,
`uv run pytest -q tests/execution/test_document_storage.py tests/execution/test_documents.py tests/partner_portal/test_partner_documents.py tests/webapi/activity_documents/test_contract.py tests/webapi/partner_activity_documents/test_contract.py --tb=short`
from `backend` with `TEST_DATABASE_URL` pointing to isolated local PostgreSQL 17
passed all 49 tests in 220.09s, with no skips. This includes the existing migration
guards against the current candidate, with no schema changes. The sole warning
is the existing Starlette/httpx test-client deprecation. Ruff check and formatting
on all nine touched Python files, mypy on the six touched app modules, and
`git diff --check` pass. Independent review inspected the diff, surrounding code
and final test log and closed the evidence gate with no blocking findings.
No client VM or real-service action occurred.

#### Progress — disabled Keycloak role contract

Implemented a pure, disabled-by-default contract helper for already-verified
Keycloak claims. It requires the configured issuer and application base role,
maps exactly one business role to the existing app roles, rejects missing or
conflicting business roles, rejects English/French Partner-labelled roles, and never
changes project/activity authorization. It does not fetch or decode tokens, call
Keycloak, assign roles or enable login. Review correction: require a JSON list
of role strings; an object with false-valued role keys must never grant a role.
The regression failed before the correction; all 12 focused tests, Ruff and
mypy pass afterward, including base-role-to-Admin misconfiguration coverage.
Independent re-review confirmed the correction with 12 passing tests and no
remaining blockers for the disabled helper.
Exact DSI client registration, role names and claim location remain required for
the later OIDC slice. The Partner-name check is only a conservative temporary
guard: live integration must exclude actual linked Partner accounts, irrespective
of role spelling, and reconcile the guard with the final DSI claim contract.

#### Progress — settings and SMTP transport preparation

Implemented in the current candidate: a typed SMTP transport now supports
STARTTLS or implicit TLS, optional authentication, validated sender/reply-to
addresses, bounded timeouts and the existing uncertain-delivery behavior. The
existing mail interface and templates are reused. Staging Resend and disposable
VM rehearsal mailboxes remain unchanged. VM preprod/production now fail closed
instead of reading Resend credentials from environment variables; they remain
unstartable until the Vault loader supplies the SMTP settings. Focused SMTP,
staging/rehearsal policy tests, Ruff and mypy pass. PostgreSQL-dependent tests
were not run because no `TEST_DATABASE_URL` is configured. Independent review
found no blocking findings. No VM operation or real email was performed.

#### Progress — validated settings boundary

Implemented a bounded settings slice that validates one mapping from the future Vault
adapter: environment, private Compose database URL, HTTPS app origin, signing
key, trusted Nginx address and SMTP settings. It adapts those values to the
existing auth/mail policy; it does not fetch Vault data or wire startup. SMTP
requires TLS, a valid port/sender and paired credentials when authentication is
used. Missing/invalid/unknown fields fail without environment or file fallback;
validation errors and settings representations must not reveal secret values.
The existing policy representation also hides keys and SMTP passwords. Startup,
CLI, workers and Compose remain outside this slice; a successful validation is
not deployment readiness. MinIO and Keycloak settings belong to their later
integration slices, not guessed optional fields here.

Focused verification covers policy/mail selection, trusted proxy compatibility,
malformed/missing values, safe errors, and existing staging/rehearsal behavior.
Candidate based on `e7d643e5`: from `backend`,
`UV_CACHE_DIR=/tmp/mjl-uv-cache uv run pytest -q tests/core/test_vm_settings.py tests/auth/test_keycloak_contract.py tests/auth/test_mail_smtp.py tests/auth/test_auth_policy.py tests/auth/test_client_address.py -k 'not real_identity and not migration_preserves'`
passed 46 tests; the two database migration tests were deliberately deselected
because this slice changes no database behavior. Ruff on the settings/policy
modules and new tests, mypy on both app modules, and `git diff --check` passed.
Separate read-only review inspected the actual diff and surrounding auth/mail
code, independently reproduced the 46 passes and static checks, and found no
blocking findings. No live service, database, email or VM operation was performed.
Client Vault retrieval/authentication and full startup wiring remain pending.
Fixtures must not become a VM runtime bypass or an alternative production
settings source. The field contract is in README; Vault mount/path and source
field names remain client inputs, mapped by the later adapter.

Define the small boundary supplying validated settings from Vault and document
proposed fields. Defer client authentication, secret-engine mapping and bootstrap
wiring until the client supplies those inputs. Do not implement multiple guessed
Vault authentication methods. Fake-provider checks cannot prove Vault integration.
Prepare non-secret examples, operator instructions and focused checks for missing
settings; do not invent real endpoints or passwords. Incomplete required runtime
configuration must fail readiness. Service installation/ownership, live Vault
connection, SMTP delivery and full VM wiring remain dependent work. MinIO and
Keycloak remain separate slices with their existing decisions/gates. Each
implementation slice ends with the independent review specified above.

Deployment has three distinct meanings:

- Build and test Docker images with disposable local services: possible without
  client configuration once the relevant code exists and checks pass.
- Prepare or rehearse an isolated VM stack: a separately authorized operation
  with disposable data and explicitly approved test configuration, not authorized
  by this plan update. The current scaffold uses environment configuration and
  must not be presented as compliant with the new VM policy.
- Open the app for real client use: blocked until Vault/bootstrap, SMTP, required
  MinIO/Keycloak integration, HTTPS, restore and existing acceptance gates are
  verified. Never bypass authentication or configuration to make a deployment
  appear healthy. Missing required settings leave the candidate unready.

The GitHub workflow currently publishes candidate images/artifacts from `preprod`;
it does not deliver them to the VM. This now matches the chosen separation:
GitHub prepares candidates; the user selects and deploys one through VPN/SSH.
Do not add a GitHub SSH key, VPN integration or self-hosted runner for delivery.

The operator procedure must identify the exact checked commit/image digests,
transfer its matching descriptor/operator files, verify them and invoke the
deployment command on the VM. The VM may pull the images from GHCR with scoped
read access; GitHub needs no inbound access to the VM. If image download is
unavailable, a versioned image archive transferred over SSH can be planned
separately; do not add both delivery paths now. Before an upgrade, bind migration
and rollback compatibility to the actually installed predecessor. Do not replace
this with a bare `docker compose up` that skips backup/migration/health checks.
The safe operator procedure still needs adaptation to Vault and rehearsal; this
requirement change does not make the existing tooling production-ready.

Review of the SSH requirement update: independent review of the four-file documentation diff
found no blocking findings. `git diff --check` passed; local document references
were checked. No runtime tests were needed because application behavior did not
change. No VM connection, installation, merge, push or deployment was performed.

### Branch ownership

Keep production preparation on `preprod` under the user's current instruction.
Shared integration code, tests, non-secret templates and documentation should
ultimately reach `main` through deliberate reviewed integration, then travel with
future feature promotions. This does not authorize a merge or push now. Keep VM
integrations explicitly selected so staging retains its current settings, Resend
and PostgreSQL file storage. Preserve existing data/migration compatibility.

Actual client application settings and secrets belong in Vault, not Git. Keep
`preprod` as the production release branch; no additional `prod` branch is needed.
No GitHub workflow change is required for this planning update: it already only
publishes candidates. Render continues to follow `staging`.

### Clarifications and precise Vault handoff

We can inspect this VM's installed services, packages and listening ports. The
supplied output shows no Docker and no usual Vault/MinIO/Keycloak listening ports;
that does not prove absence (stopped services, alternative ports or remote shared
services remain possible). The supplied service-name search and
`command -v vault minio kc.sh` returned no matches: no matching service units or
commands on PATH were found. This cannot discover the client's complete service
catalog or establish authorization to use a remote service. Do not scan the
client network. The user currently operates the terminal; no agent connection.

An environment variable is a named setting handed to a running program, such as
`SMTP_PASSWORD` or `APP_BASE_URL`. Both secret and ordinary values can be supplied
that way. Confirmed VM target: no app configuration in environment variables;
Vault contains runtime values, while an approved mounted bootstrap file tells the
app where Vault is and how to identify itself. The initial credential cannot be
locked inside the same Vault it is required to open. The bootstrap-file proposal
still needs client approval. Basic OS/container variables are distinct from app
configuration; clarify third-party container/CI scope rather than promise an
entire operating system with literally no environment.

Request this concrete handoff from the Vault administrator:

| Needed | What the client should provide |
| --- | --- |
| Service identity | Vault product/version, HTTPS address, private CA chain if needed, network permission from this VM, namespace if used. |
| App authentication | One approved machine-auth method and mount; for AppRole, RoleID and secure SecretID/response-wrapped delivery; for certificate auth, certificate/key provisioning and renewal. No root token. |
| Restart and expiry | Token/credential lifetimes, renewal/re-auth rules, who replaces bootstrap credentials, and how unattended reboot recovers access. |
| Secret layout | KV engine version (v1/v2 or another agreed engine), mount and paths, field names/types; separate runtime and privileged operator access. |
| Minimum permissions | App can authenticate and read only its settings; operator DB/provisioning credentials are inaccessible to normal API runtime. |
| Values and ownership | SMTP host/port/TLS mode/auth method/login/password/from/reply-to; DB runtime credentials; app signing key; Keycloak client secret; MinIO bucket-scoped credentials. Application public endpoints/bucket/realm settings also belong in Vault. |
| Test handoff | Disposable credentials/test paths, administrator contact, approved rotation procedure and a permitted SMTP test recipient. |

We can agree field names and settings contracts without real secret values.
Actual connection tests require a test endpoint and bootstrap identity. Do not
invent a Vault host, AppRole name or secret path in production configuration.

MinIO source-version proposal for disposable evaluation only:
`RELEASE.2025-10-15T17-29-55Z`, the latest upstream release listed when checked
2026-12-10; its notes include a service-account/STS privilege-escalation fix.
[Release notes](https://github.com/minio/minio/releases/tag/RELEASE.2025-10-15T17-29-55Z).
The upstream README now describes source-only distribution and building your own
container. A source release tag is not evidence that an official registry image
with that tag exists or is maintained. No image reference/digest is selected.
If evaluating community MinIO, build the exact reviewed source into our registry,
scan and test the resulting image and pin its digest; do not use `latest` or fall
back to a pre-fix image. The archived project's ongoing maintenance still needs
an owner; a client-supplied supported service/distribution is preferred for
production. This is a version proposal, not authorization to build or deploy.

### Source checks and review status

- [Keycloak OIDC documentation](https://www.keycloak.org/securing-apps/oidc-layers)
  describes discovery, code exchange and standard logout; these support the
  proposed backend OIDC path, not proof of our implementation.
- [Vault AppRole guidance](https://developer.hashicorp.com/vault/docs/auth/approle/approle-pattern)
  documents initial identity delivery and limited credentials. AppRole is an
  example for discussion, not a client-approved selection.
- [MinIO upstream](https://github.com/minio/minio), checked 2026-12-10, is marked
  archived/read-only since 2026-04-25. Therefore require a client-approved supported
  service/distribution and image provenance; do not silently deploy an old public
  image or substitute another storage product.

Documentation checks: inspected `git status --short`, `git diff --stat`, the
full four-file diff, new plan text and local references; `git diff --check` passes.
Independent review inspected the plan and actual configuration/auth/mail/file
code: no blocking findings; clarified category-specific upload limits after its
minor finding. External source checks above were performed by the plan author.
No runtime tests or VM operations were performed for this documentation-only task.
Known existing CI failures remain recorded below. This is a conditional reviewed
plan, not implementation readiness or production acceptance.

Incremental clarification review against `60774566`: inspected the three-file
documentation diff and ran `git diff --check`; both independent review and author
checks found no blocking issue. Clarified business-user scope after review. No
runtime test, VM connection or installation was performed.

## Historical automatic-delivery plan — superseded

The following original plan and its implementation history are retained as
evidence. Its push-to-deploy trigger, GitHub-to-VM delivery adapter and old secret
placement are superseded by the client integration revision above. They are not
current requirements. Reuse applicable release verification, migration and
compatible rollback safeguards in the operator-driven SSH procedure.

### Original outcome and exclusions

Every pushed commit on GitHub's `preprod` branch must first pass the required
checks, then publish immutable Docker images to the private GitHub Container
Registry (GHCR) and automatically deploy that exact release to the production VM.
There is no manual release approval. A failed check must prevent deployment, and a
failed post-deployment health check must restore the preceding application release
when its database compatibility has been demonstrated.

The existing Render service continues to follow only `staging`; this slice must not
change `render.yaml`, the staging database, staging secrets or staging deployment.
The second client VM intended for a future preproduction environment is outside
this production pipeline: its branch trigger, data and promotion policy have not
been agreed. This plan does not silently make one `preprod` push deploy two VMs.
It does not supply the VM, domain, certificate, production mail settings or client
firewall rules. It does not automatically restore a production database after a
failed release.

## Settled decisions

- GitHub hosts the repository and GitHub Actions runs the pipeline.
- A push to `preprod` is the production release action. No GitHub Environment
  reviewer or other manual approval is added.
- Only the currently authorized maintainer may update `preprod`. Configure a GitHub
  ruleset that blocks force-push and branch deletion and restricts updates to that
  maintainer. Pipeline checks gate deployment after the push.
- GHCR stores private `backend` and `gateway` images. A release uses image digests
  tied to the Git commit; production never deploys a floating `latest` tag.
- A short single-VM interruption is accepted.
- Application rollback is automatic after a failed health check. Database restore
  remains a controlled recovery action using the existing backup procedure.
- Production secrets remain in GitHub protected secrets or root-owned VM files,
  never in the repository, release archive, image or workflow log.

## Remaining external decision

The client must choose how the deployment job reaches the VM:

1. **Restricted SSH account — preferred.** GitHub transfers the versioned release
   descriptor and invokes one root-controlled deployment command through a narrowly
   authorized deploy account. The client must provide a reachable address, firewall
   route and pinned SSH host key.
2. **Self-hosted GitHub runner on the VM.** The VM makes the outbound connection to
   GitHub and deploys locally. This avoids inbound access but lets a GitHub job run
   code near production, so the runner must be dedicated to this private repository,
   production environment and deployment label. It must not accept pull-request or
   other-branch jobs.

Both adapters must consume the same release descriptor and call the same VM-side
deployment command. Do not implement both. Building and publishing can be completed
and tested before this choice; automatic VM deployment cannot be enabled until one
adapter and its client-owned network inputs are selected.

## Release interface

Keep one small interface between GitHub and the VM: a checksummed release
descriptor delivered only through the selected authenticated adapter. With SSH,
the restricted deploy key/account proves which caller supplied it; the pinned host
key proves that GitHub reached the intended VM. With a self-hosted runner, the
dedicated runner downloads it only from the trusted production job for that commit.
The checksum detects corruption and GHCR digests bind the named images. The
descriptor contains only:

- Git commit, release timestamp and monotonic branch sequence;
- exact GHCR repository names and image digests for `backend` and `gateway`;
- expected Alembic head and approved PostgreSQL 17 image digest;
- compatibility evidence identifying the tested predecessor application digests,
  predecessor schema and candidate schema (explicitly absent for first install);
- compatible Compose and deployment-package version;
- checksum of the non-secret operator files.

The descriptor contains no passwords, tokens, certificate material, email values or
client data. The VM stores the active and preceding successful descriptors so a
rollback selects a known release rather than rebuilding source.

## Implementation slices

### 1. Make the production images publishable and immutable

- Add image references to `compose.vm.yaml` for `gateway`, `backend` and the
  operator-only migration job. Preserve local disposable builds; production uses
  the supplied digest references with service-scoped pulls and `up --no-build`.
- Pin PostgreSQL and `database-provision` to the approved PostgreSQL 17 digest.
  Record that digest in release evidence. Ordinary application deployments must
  not pull, recreate or upgrade PostgreSQL implicitly: start application services
  without recreating dependencies. PostgreSQL upgrades are a separate tested
  operation, outside this slice.
- Ensure the migration job runs the same backend image as the application. Keep the
  PostgreSQL owner credential only in the migration/provisioning commands and the
  runtime credential only in the backend.
- Build both images once for the commit and push commit tags plus their immutable
  digests to private GHCR packages. Grant the workflow only `contents: read` and
  `packages: write`; the VM receives only package-read access.
- Generate the release descriptor from the published digests. Fail if an image,
  expected migration head or required operator file is absent.
- Scan the final Python dependencies and both published container images. A high or
  critical unresolved vulnerability blocks deployment; record any accepted lower
  finding with its concrete impact and owner rather than silently ignoring it.

### 2. Turn the existing checks into the production gate

- Preserve `.github/workflows/foundation.yml` for pushes and pull requests. Correct
  its disposable password policy from 8 to the approved 12 characters.
- Add a `preprod`-only build/publish/deploy chain that depends on the complete
  foundation job succeeding for the same commit. Do not deploy from pull requests,
  workflow dispatch, tags, `main`, `staging` or a rerun for a different SHA.
- Give package publishing and deployment separate jobs and least-privilege
  permissions. Do not expose production secrets to the test or image-build jobs.
- Serialize the production release chain with one `production-release`
  concurrency group and `cancel-in-progress: false`. A running release is never
  cancelled by a newer push. GitHub keeps at most one pending run in a concurrency
  group and replaces an older pending run with the newest one, so report a
  superseded run rather than claiming it deployed. Every push still runs the
  foundation checks; the newest eligible commit continues release processing.
  Under the VM lock reject an older candidate after a newer commit is active and
  treat an identical successful descriptor replay as a no-op. See
  [GitHub concurrency behavior](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency).
- Use a GitHub `production` Environment restricted to `preprod`, with protected
  secrets but no required reviewer, wait timer or manual approval.

### 3. Add one root-controlled VM deployment command

The command accepts only a verified release descriptor and environment name.
Two paths share the deployment lock and configuration checks:

- **First installation:** require no successful release descriptor and a verified
  new, empty database target. A missing descriptor alone is never proof of an empty
  installation; an existing populated or ambiguous target stops for operator
  recovery. Keep public traffic closed, start only the pinned PostgreSQL service,
  verify the empty application schema, then migrate, provision and start the
  candidate. After internal checks pass, create and verify the first backup and
  establish healthy monitoring before opening traffic or recording success. A
  partial bootstrap is not retried through the empty-target exception.
- **Existing installation:** require a healthy backup monitor and a fresh verified
  backup before any schema change. A stopped backend or broken backup must stop
  the release; it must not trigger the first-install exception.

For an existing installation the command:

1. acquires the deployment lock; validates release identity, ordering, checksums,
   disk space, Docker/Compose, root-owned configuration, certificate
   lifetime/hostname/key match and GHCR;
2. compares the actual active descriptor/schema with the tested predecessor in the
   compatibility evidence. A mismatch stops before mutation and requires new
   compatibility evidence for that baseline; no evidence is silently reused;
3. pulls only the required exact application/operator image digests and records
   the preceding descriptor and compatible operator package;
4. enables a persistent Nginx maintenance gate returning uncached HTTP 503 for
   public app/API traffic, including readiness, and drains in-flight application
   work before backup and migration. The gate survives container replacement and
   deployment-command interruption; it is removed only after successful checks;
5. verifies backup health, creates a fresh backup and verifies its checksum;
6. runs `alembic upgrade head` with the owner account, then `database-provision`
   so the runtime role receives grants while migration history remains read-only;
7. starts only the candidate gateway/backend with `--no-build`, without recreating
   PostgreSQL, and with bounded logs;
8. checks the actual Alembic head, read-only application-schema queries using the
   runtime role, internal readiness and the HTTPS shell. The current readiness
   endpoint's `SELECT 1` and an anonymous API 401 are insufficient evidence of
   working schema/access. Use a private operator probe, not a public auth bypass;
9. opens the gate for the final external HTTPS/API check and records success only
   after it passes. A failure closes the gate again and invokes the bounded
   rollback procedure. Internal probes use a private route during maintenance;
   they must not allow public callers to bypass the gate.

Give all deployment stages finite timeouts. On failure before schema/application
mutation, reopen only the verified unchanged release. After mutation, reopen only
when the candidate or a permitted rollback has passed its checks. Otherwise keep
maintenance active and report the failed stage for operator recovery.

The command logs the commit, image digests, stage, duration and outcome without
printing secrets. GitHub Actions reports failure; the configured operational email
destination can be added when the client supplies it.

### 4. Bound automatic rollback

- Before deploying an upgrade, bind compatibility evidence to the exact active
  predecessor digests/schema, candidate schema and PostgreSQL digest. Test the
  preceding application against a disposable database upgraded to that schema,
  including runtime-role access. Recheck the baseline under the VM lock; if another
  release has changed it, stop and regenerate evidence before retrying. Production
  migrations must be backward-compatible for the rollback window.
- If startup or health checks fail and that compatibility check passed, restart the
  preceding image digests against the upgraded database and verify health again.
- On the first production installation there is no preceding release to restore.
  If its health checks fail, leave readiness failed and stop for operator recovery.
  Do not claim automatic rollback until a rehearsed, healthy baseline release has
  been recorded on that VM.
- Never run an Alembic downgrade or automatically replace the database from backup.
  If the preceding application is incompatible, or rollback health also fails, stop
  the pipeline, preserve the new backup and diagnostics, keep public readiness
  failed through the maintenance gate, and require the documented restore/incident
  procedure. Check the actual schema after a migration error; do not assume it
  fully rolled back or matches the tested candidate schema.
- Retain a bounded number of release descriptors and images sufficient for the
  agreed rollback window; database backups retain their separate 30-day policy.

### 5. Enable the approved public HTTPS ingress

- Preserve the loopback-only gateway bind for disposable rehearsal. Add the
  production bind only after the client supplies the approved VM interface, domain,
  certificate paths and firewall rules.
- Publish only the Nginx gateway on the approved HTTPS port. Keep FastAPI and
  PostgreSQL on private Compose networks. If HTTP is exposed, use it only for the
  agreed certificate challenge and redirect to HTTPS.
- Preserve the canonical production `APP_BASE_URL`, certificate chain, HSTS and
  cache rules. Verify certificate renewal and check the application through the
  real public hostname from outside the VM; local container health alone is not a
  production reachability check.
- Verify that FastAPI receives each visitor's real address through Nginx and accepts
  the protected address header only from that gateway. Do not activate production
  if different visitors collapse to one address or a caller can spoof it.
- Permit only the approved web and deployment traffic in the client firewall. Do
  not publish PostgreSQL, FastAPI, backup files or the Docker socket.

### 6. Connect the selected deployment adapter

- For SSH, pin the VM host key, use a dedicated deploy key/account and authorize only
  the release transfer and root-controlled deployment command. Disable interactive
  shell access when the client platform permits it.
- For a self-hosted runner, dedicate its user, labels and working directory; allow
  only `preprod` production jobs, prevent fork/pull-request use and keep application
  secrets outside the runner workspace.
- In either case, validate that the exact pushed commit reaches the VM and that no
  staging push or failed production check can invoke deployment.

## Focused verification

Use disposable data and an isolated deployment target. Record the exact commit and
published digests.

- Validate workflow syntax, permissions, branch/event conditions and GHCR package
  privacy. Prove a pull request and pushes to `main` or `staging` cannot deploy.
- Reuse the complete foundation checks, then build and scan the final images. Pull
  them by digest and reproduce the release checksum.
- Exercise a successful installation from the preceding release, including fresh
  backup, migration, role provisioning, health checks and release recording.
- Exercise a clean installation through initial backup and monitor establishment.
  Prove a populated target without a descriptor and a partially failed bootstrap
  cannot use the empty-target exception.
- Exercise a first installation with a forced health failure and prove it fails
  closed without attempting a nonexistent rollback. Seed a healthy baseline before
  testing or promising automatic rollback.
- Force image-pull, migration, startup and health-check failures one at a time.
  Prove changes stop safely and the permitted application rollback selects the
  preceding digests. Prove no automatic database restore or downgrade occurs.
- Send at least three disposable `preprod` releases close together. Verify explicit
  queuing, no overlap or cancellation of an active deployment, and rejection of a
  stale candidate when checks finish out of order. Repeat a successful commit and
  prove it is a no-op.
- Change the active baseline after compatibility testing and prove deployment
  stops before mutation until evidence covers the new predecessor.
- With PostgreSQL still reachable, force schema, migration and rollback failures;
  prove public requests receive uncached 503 until recovery passes. Interrupt the
  deploy command and replace the gateway to verify the maintenance gate persists.
- Verify an ordinary application release leaves the PostgreSQL container, image
  digest and volume unchanged and does not pull a floating PostgreSQL tag.
- Inspect logs and artifacts for passwords, tokens, cookies, certificate keys,
  database URLs and client data.
- From outside the VM, verify the real production hostname, certificate and API
  readiness. Confirm only Nginx is public and distinct visitor addresses cannot be
  spoofed or collapsed by the proxy path.
- Confirm the existing Render staging definition and staging workflow remain
  unchanged and functional.

End implementation with a separate review-only agent that inspects requirements,
the actual diff, workflow permissions, secret paths, failure behavior and evidence.
Resolve blocking findings and return the corrected candidate to the same reviewer.

## External activation gates

Do not enable the final deploy job until the client provides the selected VM access
method, VM address/runner identity, firewall route, pinned host identity, private
GHCR pull credential, production configuration, certificate paths and incident
owner. The production domain, approved email provider, representative four-hour
restore rehearsal, installed-systemd backup-monitor exercise, final image scan and
required hosting/security approvals remain gates before sensitive data or public
production use.

Because a push to `preprod` deploys without a human release confirmation, activation
must first use a disposable VM/rehearsal environment. Only after the complete
success/failure/rollback rehearsal may the GitHub production Environment point at
the client production VM.

## Review progress

2026-12-02: corrected the review findings for empty-install bootstrap, exact
rollback baseline evidence, enforceable maintenance/readiness behavior, pinned
PostgreSQL and explicit release queuing. VM access selection and the external
activation gates above remain unresolved.

2026-12-02 implementation: `preprod` CI now keeps the full foundation suite as its
gate, corrects the 12-character test policy, publishes immutable private backend
and gateway candidates, creates a checksummed descriptor/operator bundle and
blocks every high or critical final-image finding, including findings without an
available upstream fix. Compose accepts digest-pinned app images, pins
PostgreSQL 17, keeps database/application networks private and adds a host-owned
maintenance gate. The root-owned deployment command implements locking, sequence
and real-schema baseline checks, a bounded graceful request drain, the guarded
empty first install, pre-upgrade backup, explicit migration/provisioning,
meaningful runtime/schema probes, public HTTPS checks and bounded application
rollback without database downgrade/restore. The published descriptor has no
predecessor and is therefore a first-install candidate; the future VM adapter must
test the installed release and finalize this field before any upgrade. The real
domain, client firewall/certificates and production rehearsal remain unresolved,
so CI publishes candidates but does not yet contact a VM.

The final local candidate passed the 16 deployment-command tests, the complete
VM package shell checks, focused health/OpenAPI and runtime-probe tests against
disposable PostgreSQL, and a real VM-style Compose rehearsal covering HTTPS,
deep links, cache policy and persistent maintenance 503 behavior. A focused real
Compose rerun also verified the corrected sequence against disposable PostgreSQL:
the backend environment was read while live, the backend was stopped, and the
deployment-only backup produced and validated a non-empty custom-format dump.
Trivy 0.77.0 reported zero fixable high or critical findings in both rebuilt final
images after current Debian/Alpine security updates and removal of unused Python
installer tooling and unused Nginx modules. After review removed the unfixed-finding
exclusion, the same scanner correctly blocked the Debian backend on 38 high and
two critical inherited OS findings. The stricter gate remains in place. Changing
the backend operating-system family is a separate impact-reviewed slice; this
release path must remain blocked until that work or upstream Debian fixes clear
the scan. The disposable containers, networks and database volumes were removed
after verification.

The broader existing foundation gate is not currently green. Its backend static
checks passed and twelve missing test-package markers were repaired, but the
database suite still stops on an older authentication migration test that attempts
to downgrade through the deliberately irreversible reviewer-eligibility migration
(32 tests passed before that failure). The frontend lint, formatting, CSS lint and
production build passed, while the unit run had 415 passes, four skips and seven
failures in three unchanged execution/planning files; a focused sequential rerun
confirmed date-sensitive and asynchronous screen failures. These failures precede
and are outside the deployment mechanisms, but the new job correctly refuses to
publish production candidates while the foundation job is red. Do not describe
the push pipeline as operational until a separately reviewed correction makes the
foundation gate pass.

The npm metadata audit has no remaining high or critical finding after updating
the transitive `cross-spawn` lock entry. Seven moderate and one low finding remain
in build/test tooling (`eslint`, glob matching, PWA build tooling, Terser and
serialization); none is copied into the static gateway image, and the final image
scan is clean. The frontend maintainer owns their next compatible dependency
updates; do not force the audit tool's proposed PWA downgrade. The complete
GitHub-hosted run, three-release queue exercise and external VM/domain checks still
remain before activation.

Review lesson: a scanner result that excludes findings without an available fix
does not satisfy a policy that blocks every unresolved high or critical issue.
Future evidence must state that distinction explicitly.

2026-12-02 correction: the deployment command now retains one verified preceding
descriptor/operator package before enabling maintenance. If that preflight is
missing or damaged, the release stops while the current production application
remains open. A successful application rollback records the restored application
images with the candidate schema and sequence that remain active, and the focused
regression continues with a later release to prove stale bookkeeping no longer
blocks deployment. This is one bounded recovery copy, not a general release
archive.

The follow-up availability review moved all candidate image pulls ahead of
maintenance and backend drain. Registry, credential and missing-image failures
therefore leave the current site serving. If the host filesystem cannot persist a
verified rollback's bookkeeping, the rollback remains available, the release is
reported incomplete, and later deployment preflight stops before maintenance
until the state is repaired. Rollback startup and health failures use a separate
failure outcome and keep maintenance enabled. Twenty-one focused command tests now
cover these paths.

## Main integration — 2026-12-10

The local merge combines `main` at `a17c8a3a` with `preprod` at `4fa25e71`.
It retains current product features and the VM security, backup and release
configuration. The operator commands follow the new `app.tasks` locations;
structured form errors coexist with `Retry-After`, PDF validation survives the
module moves, and grouped history shares the existing private-response and
request-limit policy. Canonical main migration 0042 is retained with the current
0059 head and schema fingerprint. Main and staging branch references are unchanged.
No push, VM access or deployment is part of this merge.

Verification is against the merged working tree using an isolated PostgreSQL 17
container and disposable databases, not client data. The full foundation pipeline
and image/VM release rehearsal are not claimed. Main's existing 14 migration lint
errors and 85 mypy errors were reproduced in an untouched `git archive main`
snapshot; the merged mypy error messages match exactly after removing line numbers.
These remain CI blockers for a later correction, not a production-ready verdict.

Checks used (all backend pytest commands run from `backend` with
`TEST_DATABASE_URL` pointing only to the disposable `mjl_test_merge` database;
the fixture creates/removes a separate database per case):

```sh
.venv/bin/ruff check AppMain app tests
.venv/bin/ruff format --check AppMain/asgi.py app/controllers/authentication.py app/planning/operations/documents.py app/query/activity_fiche.py tests/auth/test_auth.py tests/auth/test_recovery.py tests/auth/test_auth_security.py tests/execution/test_documents.py tests/reports/test_annual_export.py tests/reports/test_fiche.py
.venv/bin/mypy AppMain app
.venv/bin/pytest -q tests/auth/test_access.py::test_admin_invites_and_activates_another_admin tests/core/test_health.py tests/core/test_frontend.py tests/execution/test_closure.py::test_zero_spending_closure_migration_round_trips_clean_predecessor tests/reports/test_fiche.py::test_failed_render_rolls_back_generation_audit
.venv/bin/pytest -q --tb=short tests/auth/test_recovery.py tests/auth/test_auth_security.py tests/auth/test_access.py::test_admin_invites_and_activates_another_admin
.venv/bin/pytest -q --tb=short tests/execution/test_documents.py tests/reports/test_annual_export.py tests/reports/test_fiche.py
```

The 11-case health/migration/report selection passed. Frontend commands
`npm run test:unit -- --run src/pages/Auth/index.test.jsx` (16 passed),
`npm run build`, and Prettier/ESLint on the three resolved Auth files passed.
The build retains its large-bundle warning. `python3 -m unittest discover -s
scripts/tests -p 'test_vm*.py'` ran 42 checks with one sandbox socket skip; the
initial operator-file permission failure passed after removing group/other write
permission from the local checkout's deployment script. No permission check was
relaxed in code. Compose validation with disposable placeholder settings,
`bash -n scripts/vm-backup.sh scripts/vm-restore.sh` and `git diff --check` passed.

Earlier broad authentication selection was interrupted (21 passed, one invitation
failure), and a 176-case selection stopped after 65 passes at the Admin-recovery
fixture's OTP cooldown. An intermediate recovery rerun was interrupted during
teardown and has no usable completion summary. These are not full-suite passes.
The latest-message helper had sorted random UUID filenames; it now uses write
order. The recovery fixture advances the fresh authentication service's injected
clock past the existing cooldown. Document fixtures provision the second PTA year
required by main's cross-year rules. Fiche error tests retain rollback assertions
while checking the preserved sanitized HTTP error response. None changes product
rules. Intermediate fail-fast reruns exposed these fixture issues; final affected
results follow below.

Independent review also caught a conflicted concurrency test that deactivated the
Validator but downloaded as the Agent. The caller now matches the deactivated
principal. The affected command
`pytest -q --tb=short tests/execution/test_documents.py::test_deactivation_serializes_before_document_delivery`
passed both download and preview cases. VM security/database-role package checks
(`bash scripts/tests/test-vm-security-package.sh` and
`bash scripts/tests/test-vm-database-roles-package.sh`) also passed.

The final authentication selection completed with **95 passed, 2 skipped**.
Both skips concern the disabled Admin role-change API in recovery race tests;
they are not counted as passes. The shared limiter (including grouped history), OTP retry
headers, Admin invitation/recovery and fixture corrections are covered by this
completed run. Both independent reviewers cleared their concrete corrections;
the standards reviewer independently inspected the final race-test pass.

The document/report selection completed with **48 passed, 16 failed** before
its final two corrections. Two failures were the delivery race above (focused
rerun: 2 passed). Thirteen others reproduced on untouched `main`: two closed-
Activity document cases, six annual-export cases and five Fiche cases. Their
fixtures encounter required reversement approvals, assignment/cross-year checks
or a retired route. They remain explicitly unresolved outside the merge scope.
Baseline commands selected those same failed test IDs in
`tests/execution/test_documents.py` and `tests/reports/test_fiche.py`, plus the
whole `tests/reports/test_annual_export.py`; baseline results were 8 failed/4
passed, then 2 failed, then 3 failed. No full backend pass is claimed.

The remaining failure exposed the 0042 conflict's lost preprod downgrade guard.
The main upgrade/function implementation is retained, with preprod's exact
used-zero-spending downgrade refusal restored. The integration test invokes that
specific migration through Alembic Operations on real persisted closed-Activity
records: main's newer 0058 refuses all downgrades before a full-chain test could
reach 0042. It still verifies both refusal and preservation of the closed record.
The affected verification command is:

```sh
.venv/bin/pytest -q --tb=short tests/reports/test_annual_export.py::test_used_zero_spending_closure_refuses_destructive_downgrade tests/execution/test_closure.py::test_zero_spending_closure_migration_round_trips_clean_predecessor
```

Both final migration checks passed. The independent specification reviewer
compared the restored guard against the original preprod code, inspected the
final test logs and cleared the local merge with no remaining merge-specific
blocker. Standards review cleared the limiter and race corrections. This does
not clear the inherited failing checks or authorize pushing/deploying the branch.

## Next slice: repair inherited verification failures

In progress on `preprod` 2026-12-10. Work remains a verification repair; it does
not enable deployment. Outcome: correct
and verify the inherited failures without changing agreed product rules, enabling
VM deployment, pushing the branch, or changing main/staging. The starting evidence
is the merge record above, not a claim that these are the only possible failures.

1. Reproduce and group the failures against the implementation candidate. Keep
   the current check strictness and use disposable PostgreSQL. Preserve unrelated
   work and record the tested commit/tree and actual commands/results.
2. Corrected the 14 migration lint findings with import ordering/formatting only;
   preserve SQL, revision identifiers, parent links and upgrade/downgrade behavior.
3. Corrected the 85 type findings at their owners: explicit function inputs/outputs,
   typed query results and proper narrowing of optional or loosely typed values.
   Reuse existing contracts; do not silence errors with blanket ignores, broad
   `Any`, disabled checks or speculative abstractions. Preserve HTTP/data shapes.
4. Repaired document/report fixture setup using disposable PostgreSQL:
   required reversement approval before declaration/closure; responsible-Agent
   assignment; PTA years covering the Activity period; and canonical routes.
   Check failed HTTP responses before reading IDs from them. Update stale fixture
   setup while retaining workflow, access, audit, exact-XOF and report assertions.
   Change application code only for a demonstrated violation of approved rules.
   A contradictory rule or major behavior change requires clarification.
5. Backend lint, format and mypy pass. Disposable PostgreSQL is now configured;
   document/report checks pass; wider failures remain below. Run affected checks
   while iterating, then the required foundation checks on
   the final candidate: backend lint/format/types and real PostgreSQL tests;
   frontend lint/format/CSS/unit/build and required browser journeys. Retain the
   existing VM package/release checks. Record skips, failures and incomplete runs
   separately. Passing these checks does not activate deployment or establish
   production acceptance. If broader checks expose unrelated work, record its
   scope rather than silently expanding this slice or claiming all checks pass.
6. Update this plan and project status with corrections, remaining issues and
   exact final evidence. End with a separate review-only agent inspecting the
   actual diff, requirements and verification; resolve merge/slice blocking
   findings and return corrections to that reviewer before completion.

Verification repair evidence (2026-12-10, uncommitted working tree above
`3bd38f07`; not a completed foundation gate). Backend diff SHA-256:
`b8f6ad5d05ff8b7300c704317cb717d33b7319a79f24912d3ad506f310d8b7fc`
(`git diff -- backend | sha256sum`, run from the repository root):

- Final static checks passed: `cd backend && .venv/bin/ruff check . &&
  .venv/bin/ruff format --check . && .venv/bin/mypy AppMain app`
  (444 formatted files; 212 type-checked source files). AST comparison against
  HEAD confirmed all three edited migrations retain identical non-import code.
- Disposable PostgreSQL 17 runs locally with a unique database per test. Earlier
  missing-URL/password setup errors were local setup issues, not an external
  dependency. Interrupted diagnostic runs are not passing evidence.
- With disposable `TEST_DATABASE_URL`, ran `cd backend && .venv/bin/pytest -q
  --tb=short --show-capture=no tests/execution/test_documents.py
  tests/reports/test_fiche.py tests/reports/test_annual_export.py
  tests/execution/test_closure.py tests/execution/test_reversement_requests.py`:
  **103 passed, 6 failed** in 760.83 seconds. All 64 document/report tests passed.
  Fresh migrations execute for each isolated test database. Date-correction
  reports retain old-to-new assertions using an advancing UTC test clock.
- One failure was an adjacent concurrency fixture still using an old return date.
  After updating only that test's dates, reran
  `tests/execution/test_closure.py::test_closure_serializes_before_adjacent_mutations[reversement]`:
  **1 passed** in 8.67 seconds. Final backend diff SHA-256:
  `a1c3d5aef2e9fc740a33ad416f9aef275e64ed23fe1f436466a5acde9b80e36e`.
  This focused pass does not make the earlier combined run a passing run.
- Five remaining closure failures are recorded for follow-up: partial-virement
  declaration, post-closure declaration and removed-Agent declaration tests omit
  required approval; the downgrade test expects an older guard/head; the audit
  rollback test expects an exception rather than the handled response. The full
  backend suite has not been run; these broader gates remain open.
- Frontend `npm run lint`, `npm run format:check`, `npm run lint:css` passed
  (one existing AccessProvider hook warning); `npm run test:unit`: **10 failed,
  459 passed, 5 skipped**. `npm run build` passed separately after unit failure.
  No frontend code was changed in this repair.
- `npm run test:e2e -- --grep-invert 'assigned Agent submits an Activity for
  Supervisor review'`: **46 failed, 90 passed, 7 skipped**. The connected planning
  journey has not been run. Neither counts as a passing gate.
- VM Python package checks (`test_vm_deploy.py`, `test_vm_backup_monitor.py`,
  `test_install_reviewer_summaries.py`): **1 failed, 43 passed, 1 skipped**;
  malformed email validation raises Python 3.13 `HeaderParseError` in the monitor.
  `bash scripts/tests/test-vm-security-package.sh`: passed. No VM script change.
- Independent correction review confirmed the broad `Any` issue resolved and
  identified lost date-correction report coverage; that coverage was restored.
  Both independent reviewers inspected the final diff and evidence and found no
  remaining blocker to this bounded correction commit. The overall verification
  gate remains incomplete; this is not CI or deployment clearance.

The disposable PostgreSQL container and its test data were removed after checks.
Broader closure/frontend/monitor failures remain separate follow-up work. No deployment,
branch push or migration-history rewrite was performed. CI is not green and this
slice is not complete until its required verification and review are resolved.

## Following slice proposal: a fresh-database baseline

The proposed production database is empty. Consolidation would mean creating the
final schema directly rather than replaying every historical intermediate change.
There are currently 61 migration files. This may simplify installation history;
it does not by itself make the running application faster, and file count alone
is not a reason to change a working migration path. Applying the existing chain
to an empty database remains a valid installation route.

Recommendation: finish the verification repair first. Do not replace migration
history only on preprod while main/staging continue extending the old graph.
Staging already has its own database history, and future main-to-preprod merges
would reintroduce old revisions or incompatible parent links. The current
engineering guide also requires revision IDs/parent links to remain immutable.
A deliberate baseline replacement is a separate shared-history decision, not an
ordinary migration-file tidy-up. No reset or data deletion is authorized here.

Before proposing that replacement for implementation:

- Inventory the databases that must retain an upgrade path, including staging
  and developer databases; a fresh production database does not imply those are
  disposable. Establish how future changes remain compatible across branches.
- Use a clean, passing candidate as the reference. Compare its fully migrated
  PostgreSQL schema with the proposed baseline, including constraints, indexes,
  functions/triggers, defaults/sequences, permissions and required reference
  values. ORM table definitions alone omit important integrity protections.
- Preserve exact XOF, immutable approvals/audit, reviewer separation and access
  isolation. Reconcile the exact migration-head check and integrity manifest in
  authentication, release probes, migration tests and operator/restore guidance.
- Verify fresh installation and the supported existing-database transition on
  disposable copies. Keep migration-history tests until their replacement has
  equivalent integrity coverage. Never mark a database at a baseline revision
  without establishing that its real schema matches it.
- Present the concrete transition and cross-branch coordination before changing
  the shared migration history. Avoid a permanent second migration framework or
  production-only schema. End any implementation with independent review-only
  inspection and correction of blocking findings.

This baseline section is an assessment proposal, not authorization to rewrite
migrations or reset staging. No live database operation is needed for this plan.
