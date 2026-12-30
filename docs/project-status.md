# Project status

Updated 2026-12-30. Implemented code is not production acceptance.
[Business rules](business-rules.md), [engineering](engineering.md) and
[security](security.md) own requirements. [README](../README.md) owns setup.

## Current deployment follow-up — 30 December 2026

The ministry confirmed `https://pprod-finex.justice.bj/` is live. The user
reported repeated SSO callback failures from that deployment. Backend logs on
30 December show both `invalid` and `denied` authentication outcomes. `denied`
means the verified identity did not meet the current SIGRE identity contract;
`invalid` is the callback's generic outcome for other authentication errors,
which can include a failed or expired browser-flow check. These records do not
identify the exact cause, and no raw identity tokens were requested or exposed.
The live screenshot still shows the previous dual-login interface. The new
`preprod` source disables local authentication only; permission and role
remodeling remain separate work.

The ministry response is incorporated in the [current deployment strategy](production-cicd-plan.md#current-deployment-strategy--30-december-2026).
It supplied the SMTP host mapping, owns HTTPS and proxy routing, requested HTTP
on port 8080, removed the need for Vault `gateway_address`, confirmed MinIO
read/write access, and specified PostgreSQL's connection mode. VM read-only
checks confirmed SMTP STARTTLS on port 587, Keycloak discovery, PostgreSQL login
with `SELECT 1`, and that port 8080 had no listener. MinIO bucket and versioning
metadata checks returned `AccessDenied`; no object operations were run, and the
ministry's read/write confirmation is recorded separately.

The current Vault `auth_key` is canonical Base64 for 32 bytes; the loaded December
30 image rejected it because it accepted only lowercase hexadecimal. The local
validator now accepts either secure representation and converts Base64 only at
SIGRE's internal policy boundary. The replacement is built and locally checked;
the user later transferred it, started the app, and reported both services healthy
with HTTP 200 on port 8080. The current `preprod` source candidate
is commit `2eedf35b` (full SHA recorded by Git); it includes the ministry Base64
auth-key compatibility on top of the already-built December 30 package source
`970011fb7ae92b96285951cc3592a6e4ce11dd7b`. That initial package implements
SMTP compatibility, the internal HTTP gateway, removal of the Vault gateway
dependency and the ministry-confirmed PostgreSQL mode. A read-only service
diagnostic is included only in the local release package, not committed as
application tooling.
Focused verification passed: 72 host tests (one deselected), 71 container tests
including the host-stalled case, and one disposable gateway integration test.
Independent source reviews found no blocking defects; documentation findings were
corrected. Both initial `linux/amd64` images were built from `970011fb`, checked
locally, and scanned from the exact archives with the pinned Trivy HIGH/CRITICAL
gate; both scans reported zero findings. That initial package is
`/tmp/sigre-release-20261230-970011fb`. The user removed the older December 28
images after loading it. Replacement images built from `2eedf35b` are in
`/tmp/sigre-release-20261230-2eedf35b`; architecture/revision labels, migration
head, a synthetic Base64 key, Compose syntax and gateway Nginx syntax passed
local checks, and both exact archives passed the pinned scan with zero
HIGH/CRITICAL findings. The user later transferred and loaded the package,
applied migrations through `0065_vm_attachment_limit` and started Compose; the
reported result was healthy backend and gateway with HTTP 200 on port 8080.
The ministry confirmed public proxy access. A successful real SSO login and the
first Admin login remain unverified; no first Admin invitation has been sent.
Object-level MinIO operations remain untested.

SIGRE now follows the ministry-confirmed `DB_SSLMODE=disable`; PostgreSQL traffic
is unencrypted, and SIGRE's general verified-TLS recommendation remains
documented. MinIO object writes are not authorized and were not attempted.
Historical evidence below retains its original candidate/date scope. Port 8080
is listening, and public routing is confirmed by the ministry. Successful SSO
and first Admin login remain the live acceptance gates.

The manual ministry-VM release helpers are now in the `preprod` worktree:
`scripts/prepare-vm-release.sh` packages the matching pushed `preprod` or `prod`
branch, and the package includes `deploy-release.sh` to migrate, start and check
the two services on the VM. Neither helper runs on push or starts SSH. The
GitHub candidate build/publication job is separately off unless the repository
Actions variable `SIGRE_RELEASE_CANDIDATE_ENABLED` is exactly `true`; ordinary
CI tests remain enabled. The local helper limits cleanup to its dedicated Buildx
cache and unused images bearing its own release-tag format. Static syntax and
diff checks passed; no release build or VM deployment was run for this review.
Its contract is in the [VM deployment guide](../deploy/vm/README.md).

## Current product boundary

- Local development and staging use Admin invitations, password credentials and
  email OTP. VM login is Ministry SSO only; local login, OTP, invitation
  acceptance and password recovery are disabled there.
- Planning follows Partner, Project, annual PTA, Activity, Task and Subtask.
- Activities use immutable revisions and two-stage Supervisor/Validator review.
- Execution, financial requests, withdrawals, annual transfers, closure and
  audit history follow `business-rules.md`.
- In local development and staging, Admins can invite additional Admins who use
  standard password recovery. VM account and role administration is outside this
  auth-only change; local-password invitations created there cannot be accepted.
  The one-time bootstrap Admin remains protected from application recovery and
  invitation reissue. Admin role changes and deactivation remain disabled.
- Partner entry, invitation and document-sharing actions are disabled; historical
  evidence and internal Partner/Project catalogues remain available.
- Main's mobile/navigation, shared Project/PTA selectors and simplified financial
  dialogs are integrated. The separate consolidated dashboard is excluded.
- Activity/financial attachments accept 30 MiB on PostgreSQL and MinIO through
  forward migration `0065_vm_attachment_limit` after `0064_sso_admission`.
- Admins can withdraw/restore standard-account admission and assign one existing
  business role to eligible standard accounts. SSO identity, roles and lifecycle
  remain ministry-owned; modular permission administration remains deferred.
- Internal reports include the Activity fiche in PDF and Excel formats.
- Reviewer emails use designated-recipient weekday summaries, including older
  pending requests. Returns email one eligible responsible Agent while retaining
  all responsible Agents’ in-app notices. Legacy reviewer mail is suppressed.
- Form validation runs on submit, then displays all detected errors together
  inline in French and preserves the editor after a failed save. Authentication
  errors remain deliberately generic.

## VM delivery boundary

The user transferred the replacement two-image package over VPN/SSH, applied the
database migrations through `0065_vm_attachment_limit`, and started Compose.
Their output showed both services healthy and HTTP 200 on port 8080. Public proxy
routing is confirmed by the ministry; a successful SSO login and first Admin
login remain pending. See the
[VM guide](../deploy/vm/README.md) and [remaining plan](production-cicd-plan.md).
`preprod` pushes do not run the manual release helpers. Staging keeps
Render/Supabase/Resend and PostgreSQL file storage. Documentation should travel
with changes through branch promotion; this cleanup does not merge branches.

Implemented locally:

- Explicit Vault-shaped settings validation and VM application composition, with
  no application environment fallback; SMTP transport and settings-driven jobs
  and operator functions. Startup fails closed if Vault retrieval fails.
- MinIO adapters for Activity documents, financial attachments and Partner logos,
  immutable version references, fresh read authorization and outage protection.
- Fresh/restored PostgreSQL 17 whole-schema fingerprints; disposable actual-app
  recovery verified seven MinIO references and authorized/denied downloads.
- A locally wired Keycloak journey and four-role identity adapter, with waiting
  admission. The VM-only login uses the supplied SSO design, shows clearer
  failure circumstances and a support reference, and records safe failure
  categories; live ministry behavior still needs a new sign-in attempt.

The client manages Vault, MinIO and Keycloak. The Vault procedure specifies
AppRole and KV v2-shaped reads. The isolated AppRole/KV v2 protocol client is now
implemented and tested with disposable HTTP fixtures and local HTTPS certificate
checks, including rejection of environment proxy/CA overrides and compressed
responses before consumption; its adapter is wired into VM startup. The user accepts restarting to reload changed settings without
redeployment. On 2026-12-16 the user accepted a protected persistent bootstrap
`.env` and the client-prepared PostgreSQL database. Vault address/path are known,
real bootstrap values are available to the user, and credentials are assumed
non-expiring pending verification. The user filled the ignored bootstrap file and ran
read-only probes on the VM. Screenshots confirm AppRole authentication, the
`secret` KV v2 mount and successful reads of
`pprod/finex/env/{database,keycloak,mail,minio}`. The parent read returned 404;
scoped listing and all child reads succeeded. Only field names/types were shown.
Application settings (environment, origin, auth key and trusted Nginx address)
were not present in those initial records. On 28 December the user confirmed
that the application record has since been added. The replacement image later
consumed it successfully: the user reported the backend and gateway healthy with
HTTP 200 on port 8080. This confirms internal startup; the ministry later
confirmed public proxy access. Successful end-to-end SSO login remains unverified.
The application-record contract is implemented and
locally tested; the one-off read-only service diagnostic is no longer the current
runbook.
The local Vault mapping adapter and fail-closed VM startup wiring are implemented.
Earlier review corrections enforced PostgreSQL `verify-full`; the current preprod
candidate now follows the ministry-confirmed `disable` mode and no longer requires
a PostgreSQL CA mount. Explicit SMTP security modes and separate backend
gateway/outbound networks remain.
The package contains backend/gateway only. The handoff and email draft reflect
the ministry's confirmed settings; port 8080 is running internally and public
proxy routing is confirmed by the ministry.
Local disposable verification and artifact identities are recorded in the
[current plan](production-cicd-plan.md); they do not establish client-service
connectivity or production readiness. Successful SSO login, SMTP delivery,
MinIO object operations, combined operational backups and Vault-based scheduling
remain unfinished. The first Admin recipient is not yet identified.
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
sender have been supplied. Vault-backed application startup is now demonstrated,
and SIGRE answers internally on port 8080. The ministry confirmed public proxy
routing; successful user login and mail delivery remain unverified. Docker
Engine 29.10.2 and Compose 5.8.1 are installed according to user output. Storage residency, security-log retention,
first Admin identity, alert recipient and backup pause agreement remain
unresolved.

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
at most one role per account and unique app email addresses. No linking/conversion or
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

The production identity adapter is now wired locally for the four approved roles.
It reads verified access-token realm/current-client roles and verified ID-token
identity, trusts ministry email per the user decision and rejects collisions,
unsupported and conflicting SIGRE roles. Migration `0064_sso_admission` permits
admitted accounts without a role; these see the shared waiting screen and logout
only. Ministry names/roles/lifecycle cannot be edited locally. Reader and custom
roles remain unavailable. Standard login stays independent.

The exact ministry claim layout, real login/renewal/logout, registered callback,
Vault origin and VM service/recovery checks still need controlled live evidence.
No VM connection, image publication or activation occurred in this slice. Existing
`/auth/callback` forwarding is preserved. Main's non-modular changes are integrated, preserving preprod's applied migration
history, Vault, MinIO and verified SSO path. Main's independent attachment/admission
migrations are represented by preprod's `0064` and `0065`; no duplicate identity
source is stored. Permission-foundation migrations and consolidated-dashboard code
are excluded. Verification is recorded in the final integration section of the
[existing plan](production-cicd-plan.md): final lifecycle/access checks passed
111 tests, attachment/storage checks passed 50, and VM/SSO protocol checks passed
78. The first four auth/SSO files passed 46 tests before the earlier broader run
was interrupted to correct obsolete lifecycle expectations. Browser checks passed
22 tests plus two focused checks after UI review corrections.
The broader UI suite is not green: baseline comparison identified an inherited
saved-percentage validation problem that can hide Activity submission, alongside
stale document fixtures/selectors and non-reproduced timing failures. The percentage issue is now corrected on main and preprod (see the final
percentage-correction section of the production plan); the other broad-suite
failures and operational release gates remain. No image
publication or ministry deployment has occurred.


Release preparation (28 December 2026): Partner creation conflicts now refresh the
list while preserving the draft and error. Focused checks pass on main and
preprod (2 passed, 14 excluded by the filter on each). The user deferred inherited
broad-suite repairs until after deployment; those suites are not green.
Preprod monitor/deployment tooling checks pass (42 tests, 3 subtests). Local
versioned image preparation is authorized; publication and ministry activation
remain separate. See the release-preparation section of the production plan.

Local candidate `20261228-b4837553` was built from commit `b4837553` and
exported with image IDs, checksums and verification evidence. Offline artifact
checks passed, but the pinned image security gate failed: gateway 6 HIGH findings;
backend 20 HIGH and 2 CRITICAL package findings. Activation is blocked pending
remediation/assessment and a passing gate. No finding was suppressed, and no
publication or VM operation occurred. The package remains in the original
checkout's ignored `.local/releases/20261228-b4837553/` directory.

The authorized image-security correction updates pypdf and the two VM base
images without application behavior changes. Focused PDF/Keycloak checks pass
44 tests both locally and inside the replacement backend image; offline native
imports, schema-head inspection and gateway configuration validation pass.
Final source-labelled image scans/package verification are pending; the previous
candidate remains blocked. See the image-security section of the production plan.

Final image-security correction: candidate `20261228-a014a1a2` passes the pinned
HIGH/CRITICAL scan for both exported images, with no suppressions. The backend
uses Python 3.13 on Alpine 3.24; in-image PDF/Keycloak tests pass 44 checks,
timezone lookup and disposable PostgreSQL migration/round-trip checks pass.
The checksummed replacement package is prepared locally. Preceding blocked
candidates are superseded. Live VM configuration, actual database compatibility
and ministry SSO verification remain pending; no upload or activation occurred.
