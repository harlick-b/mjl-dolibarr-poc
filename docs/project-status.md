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
- A disabled Keycloak claim-contract helper. This is not working SSO or revocation.

The client manages Vault, MinIO and Keycloak. The Vault procedure specifies
AppRole and KV v2-shaped reads. The isolated AppRole/KV v2 protocol client is now
implemented and tested with disposable HTTP fixtures and local HTTPS certificate
checks, including rejection of environment proxy/CA overrides and compressed
responses before consumption; it is not wired into VM
startup. The user accepts restarting to reload changed settings without
redeployment. On 2026-12-16 the user accepted a protected persistent bootstrap
`.env` and the client-prepared PostgreSQL database. Vault address/path are known,
real bootstrap values are available to the user, and credentials are assumed
non-expiring pending verification. The user reports the ignored bootstrap file is
filled. A temporary field-only discovery probe and VM commands are prepared and
eight disposable local checks pass; no client connection has been made by this
work. Live field discovery, startup wiring and replacement of the
local-database restriction remain pending; see the updated remaining plan. Live
Vault settings retrieval, Keycloak enforcement for both login
paths, combined operational backups, Vault-based scheduling and client-connected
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
