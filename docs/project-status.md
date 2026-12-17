# Project status

Updated 2026-12-16. Implemented code is not production acceptance.
[Business rules](business-rules.md), [engineering](engineering.md) and
[security](security.md) own requirements. [README](../README.md) owns setup.

## Current product boundary

- Authentication uses Admin invitations, password credentials and email OTP.
- Planning follows Partner, Project, annual PTA, Activity, Task and Subtask.
- Activities use immutable revisions and two-stage Supervisor/Validator review.
- Execution, financial requests, withdrawals, annual transfers, closure and
  audit history follow `business-rules.md`.
- Admins can invite additional Admins, who use standard password recovery;
  the one-time bootstrap Admin remains protected from application recovery and
  invitation reissue. Admin role changes and deactivation remain disabled.
- Partner access is a separate read-only portal and is excluded from internal
  role workflows.
- Internal reports include the Activity fiche in PDF and Excel formats.
- Reviewer emails use designated-recipient weekday summaries, including older
  pending requests. Returns email one eligible responsible Agent while retaining
  all responsible Agents’ in-app notices. Legacy reviewer mail is suppressed.
- Form validation runs on submit, then displays all detected errors together
  inline in French and preserves the editor after a failed save. Authentication
  errors remain deliberately generic.

## VM delivery boundary

The committed install-only handoff can be copied over VPN/SSH and its versioned
Docker images loaded with services stopped. User screenshots now confirm the
archives were verified and all three images
loaded on the client VM, with no containers running. This establishes installation
only; no live application or client-service verification has completed. See the
[VM guide](../deploy/vm/README.md) and [remaining plan](production-cicd-plan.md).
`preprod` pushes prepare candidates, not VM deployments. Staging keeps
Render/Supabase/Resend and PostgreSQL file storage. Documentation should travel
with changes through branch promotion; this cleanup does not merge branches.

Implemented locally:

- Explicit Vault-shaped settings validation and VM application composition, with
  no application environment fallback; SMTP transport and settings-driven jobs
  and operator functions. Startup fails closed until Vault retrieval exists.
- MinIO adapters for Activity documents, financial attachments and Partner logos,
  immutable version references, fresh read authorization and outage protection.
- Fresh/restored PostgreSQL 17 whole-schema fingerprints; disposable actual-app
  recovery verified seven MinIO references and authorized/denied downloads.
- A locally implemented Keycloak journey with live SSO disabled pending the
  ministry claim contract; see the integration boundary below.

The client manages Vault, MinIO and Keycloak. The Vault procedure specifies
AppRole and KV v2-shaped reads. The isolated AppRole/KV v2 protocol client is now
implemented and tested with disposable HTTP fixtures and local HTTPS certificate
checks, including rejection of environment proxy/CA overrides and compressed
responses before consumption; it is not wired into VM
startup. The user accepts restarting to reload changed settings without
redeployment. On 2026-12-16 the user accepted a protected persistent bootstrap
`.env` and the client-prepared PostgreSQL database. Vault address/path are known,
real bootstrap values are available to the user, and credentials are assumed
non-expiring pending verification. The user filled the ignored bootstrap file and ran
read-only probes on the VM. Screenshots confirm AppRole authentication, the
`secret` KV v2 mount and successful reads of
`pprod/finex/env/{database,keycloak,mail,minio}`. The parent read returned 404;
scoped listing and all child reads succeeded. Only field names/types were shown.
Application settings (environment, origin, auth key and trusted Nginx address)
were not present in those records. The additional application-record contract is
implemented and tested locally; the updated handoff/email provide its exact
configuration and key-generation instructions for client provisioning/read access.
The user will send that email. Live startup still requires that record.
The local Vault mapping adapter and fail-closed VM startup wiring are implemented.
Review corrections enforce PostgreSQL `verify-full` with a read-only CA mount,
explicit SMTP security modes and separate backend outbound/gateway edge networks.
The package contains backend/gateway only. The client handoff and email draft now
describe the proposed application record and remaining database trust/SMTP inputs.
Local disposable verification and artifact identities are recorded in the
[current plan](production-cicd-plan.md); they do not establish client-service
connectivity or production readiness. Client application-record provisioning,
live startup verification and the independent Keycloak login integration,
combined operational backups, Vault-based scheduling and client-connected
SMTP/storage checks remain unfinished. The first Admin recipient is unknown.
Backup targets are 24 hours / 30 days / four hours, on the VM only. Small local
recovery timings do not establish production capacity or recovery time.

## Verification and known gaps

[Verification history](verification-history.md) retains exact scoped results,
artifact identities and limitations. The latest configuration correction passed
53 focused regressions and two disposable database workflow tests; it did not
rerun the broader suite or contact client SMTP.

Earlier broader checks left closure, frontend/browser and monitor email-validation
failures. The full backend and connected planning journey gates remain unverified;
do not claim green CI from focused passes. Reconcile them against the next candidate.

Deadline reminders still email all active assigned Agents. The approved rule is
one eligible recipient (creator, otherwise longest-standing responsible Agent).
This remains separate from corrected return emails and reviewer summaries.

## External readiness

VPN/SSH/sudo access and outbound HTTPS were demonstrated by the user. Domains and
sender have been supplied, but live DNS, TLS, public routing and mail delivery are
unverified. Docker Engine 29.10.2 and Compose 5.8.1 are installed according to
user output. Client service registration,
Vault integration, storage residency, security-log retention, first Admin identity,
alert recipient and backup pause agreement remain unresolved.

Sensitive data and public activation require the relevant hosting/security
approvals, candidate verification and tested combined restore. Existing legacy
operator scripts are not a Vault-compatible production procedure. French API and
schema deliverables retain dated baselines and need refreshing before delivery;
see the [documentation plan](plan-livrables-documentaires.md).

## Keycloak integration — 2026-12-17

The user separated standard and Keycloak login: local accounts remain usable
independently of Keycloak disablement. No five-minute cross-login check or
ministry configuration change is planned. The [Keycloak slice](production-cicd-plan.md#2-integrate-the-existing-ministry-keycloak-service)
now covers existing roles, backend SSO, session renewal and verification.
Keycloak is primary and standard login secondary, with separate account types,
one role per account and unique app email addresses. No linking/conversion or
role-per-login design remains. The target VM has no existing users; staging users
are preserved. Settings and a standalone OIDC protocol client are implemented:
discovery, PKCE authorization URL, signed code exchange and identity-preserving
refresh. The complete protocol/settings test files pass (44 tests); independent
review found no blocking issue in that limited scope.

Account separation is implemented in migration `0062_account_login_types`:
existing users remain standard accounts with unchanged credentials and IDs.
Keycloak accounts are passwordless, cannot acquire local credentials or have
their role edited locally, and share the existing unique email constraint.
Login type cannot be converted.

The local SSO journey is implemented: browser start/callback, passwordless
enrollment by issuer/subject, encrypted server-held refresh credentials, role
renewal and logout. Migration `0063_keycloak_sessions` adds the identity, one-use
login request and SSO session records. The login screen offers ministry access
first and local login separately; staging keeps its existing login screen.
Role/email changes discovered during renewal require a fresh login and clear the
old browser role/cache. Concurrent session checks wait for renewal within the
existing verification deadline.

Live SSO remains unavailable: the production claim adapter is deliberately unset
until the ministry's base role, four business role names, claim location and
email trust are verified. The supplied callback must match the served same-origin
`/api/v1/auth/keycloak/callback`; a mismatch disables SSO and needs an application
routing adjustment, not an assumed ministry configuration change. Local tests use
synthetic identities only. No ministry user, VM action, image rebuild or deployment
was performed. Verification and remaining live checks are recorded in the
[existing integration plan](production-cicd-plan.md#c-verify-and-deliver).
