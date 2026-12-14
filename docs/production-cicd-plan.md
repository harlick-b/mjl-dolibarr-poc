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
97 GiB root storage (about 85 GiB free at observation). Docker was absent at that
check. Existing services, including Samba, must not be removed without agreement.
Outbound HTTPS reached GitHub and Docker; a GHCR HEAD response establishes
reachability only, not image-pull authorization.

Supplied names are `finex.justice.bj`, `api.finex.justice.bj` and sender
`noreply-finex@justice.bj`. Active DNS, public routing, certificates and delivery
are unverified. Capacity must include database growth, retained object versions,
images and 30 days of backup sets. These observations are not a live VM audit.

## 1. Connect the approved Vault boundary

The explicit settings mapping, application composition, SMTP transport and
settings-driven job/operator functions exist. `AppMain.vm` deliberately exits
until a Vault adapter is provided. Do not bypass it with staging configuration.

Obtain and agree:

- Vault HTTPS endpoint, product/version, namespace if used, trusted CA and network
  permissions; KV version, mount, paths and field names.
- Machine authentication method, mount and identity delivery at boot; renewal,
  expiry and credential rotation ownership. No root token. Protected-file
  bootstrap is a proposal requiring client approval, not an implemented contract.
- Separate runtime and privileged migration/context/Admin permissions. Runtime
  credentials must never initialize or migrate the database.
- Runtime PostgreSQL URL, signing key, SMTP host/port/TLS/auth/sender/reply-to and
  MinIO endpoint/private versioned bucket/bucket-scoped credentials.

Implement the smallest adapter to the existing settings seam. Fail closed on
missing/invalid values or unusable identity; redact secrets, close resources on
failure and verify restart/renewal behavior. Initial access to Vault cannot itself
require a secret obtainable only after authenticating to Vault.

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
