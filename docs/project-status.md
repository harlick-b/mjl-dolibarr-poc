# Project status

Updated 2026-12-11. SIGRE is under development. Implemented code is not, by
itself, production acceptance. [Business rules](business-rules.md) define
product behavior; [engineering](engineering.md), [security](security.md) and
[design](design.md) own their subjects. [README](../README.md) owns setup.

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

## Delivery boundary

Staging uses the Render-based image and non-sensitive demonstration data. The
intended production topology is the Nginx, FastAPI and PostgreSQL VM described
in [the technical architecture](document-technique-architecture.md). The
`preprod` branch carries the production candidate configuration, but repository
configuration is not evidence that a live deployment, client access, email
delivery or external acceptance has completed. The main-to-preprod integration
retains VM security, backup and release-preparation tooling alongside current
features; integration evidence and outstanding checks are recorded in the
[production deployment plan](production-cicd-plan.md).

The environment branches `main`, `staging` and `preprod` must carry the same
documentation set. New feature branches start from `main` and update their
documentation with code before promotion. Existing stale branches are not
maintained.

The client has now requested Vault, SMTP, MinIO and optional internal Keycloak SSO
while retaining standard login and excluding Partners from SSO. This is a planning
revision, not implemented capability; see the
[integration plan](production-cicd-plan.md#client-integration-revision--2026-12-10).
All VM application settings and secrets must come from Vault, without environment
variables. The DSI guide identifies central Keycloak (`authenticate.justice.bj`,
realm `Justice`); registration/access are unverified. Vault/MinIO hosting, Vault
bootstrap and third-party tooling scope remain unresolved. Keycloak-managed
business roles with app-managed resource access are approved: DSI assigns one
business role per governed user, and the app displays it without editing. The
disabled claim-contract helper is implemented and tested, but live OIDC login,
session revocation and role assignment are not. Access removal must take effect
within five minutes for both login routes and existing sessions. The first Admin
recipient is unset.
SMTP transport and a typed database/auth/SMTP settings boundary are implemented
with disposable tests. The VM factory now consumes one explicit validated
settings object, and scheduled/operator entry points expose settings-driven
execution without changing staging commands. The VM image fails closed until a
client Vault adapter is supplied. Client-connected verification and real-use
deployment remain gated.
Local VM correction checks now pass against disposable PostgreSQL: explicit
context/Admin operations, both mail jobs, cleanup and focused staging regressions.
VM security logging uses its fixed policy bound without environment fallback;
SMTP was captured at the transport boundary, not sent through the client service.
Activity documents and Partner logos now have additive MinIO reference fields and
injected adapters; validated VM storage settings can select those adapters while
PostgreSQL remains the default staging implementation.
Logo controller regressions now cover real disposable-PostgreSQL session closure,
media-type persistence and removal during remote reads using an object-store
double; configuration rejects missing selection/empty credentials and protects
converted credential representations. Local real-MinIO verification now covers
private document/logo delivery, shared Partner downloads, immutable versions,
outage rollback and restart persistence with disposable PostgreSQL. It exposed
and corrected closed-session reads in both document download controllers.
Décaissement, virement and reversement attachments also support the selected
MinIO backend, with immutable version references and fresh authorization before
delivery. Disposable real-service checks cover outage rollback, revocation during
reads and migration preservation; PostgreSQL remains staging's default.
Client-service verification, live Vault retrieval and operational combined
backup/restore remain pending; no preprod files were migrated. The schema guard
now accepts the independently reviewed fresh/restored PostgreSQL 17 fingerprints
while rejecting altered rules. Disposable actual-app recovery passed seven exact
MinIO references, ten authorized downloads, twelve denied downloads and safe
failure for missing/corrupt restored objects. The measured 1.180s local pause
uses tiny sequential test data; it does not establish client-VM downtime or the
four-hour recovery target. See the
[recovery evidence](production-cicd-plan.md#restore-compatible-schema-verification-implemented-2026-12-11).
No operational backup change has been activated.
User-supplied evidence confirms VPN/SSH/admin access to the VM and
outbound HTTPS connectivity. The user will deploy through their own VPN/SSH
access; pushes to `preprod` prepare candidates only. The operator procedure still
needs Vault adaptation and rehearsal. An inactive install-only Docker handoff is
documented under `deploy/vm/`; local linux/amd64 image builds passed, but this
does not establish public HTTPS routing, SMTP delivery or a successful client VM
image load.

## Known implementation gaps

The main-to-preprod merge checks originally reproduced existing migration
lint/type errors and thirteen document/report test failures on main. The lint and
strict mypy errors are corrected on `preprod`. Disposable PostgreSQL now runs
the document/report checks: all 64 passed in a combined run (103 passed, 6 failed).
One adjacent date failure then passed its focused rerun; five older closure
failures remain, along with frontend unit/browser failures and a VM monitor email
validation failure. The full backend and connected planning journey gates remain
unverified. The
[deployment plan](production-cicd-plan.md#main-integration--2026-12-10) records
the scope and results; CI is not green and deployment remains gated.

Deadline reminders still email all active assigned Agents. The business rule
requires one eligible recipient (the creator, otherwise the longest-standing
responsible Agent). This remains separate from the corrected return emails and
reviewer summaries.

## Open operational decisions

- Confirm the production domain, certificate, client VM access and live email
  provider before deployment.
- Confirm security-log retention and the provider, plan and region that will
  host production data.
- Rehearse the VM release, backup monitoring and restore procedure with
  disposable data using the [VM operations runbook](vm-operations-runbook.md),
  then record the evidence separately from this status page.
- Activate and verify the provided Render cron job and VM systemd timer after
  deployment. Reviewer summaries are standard behavior, with no opt-in flag;
  live scheduled execution and mailbox receipt still require external evidence.

These are operational gates, not missing product rules. Do not mark production
ready until the relevant external evidence exists.
