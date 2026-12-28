# Project status

Updated 2026-12-28. SIGRE is under development. Implemented code is not, by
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
- The code includes a separate read-only Partner portal. The client confirms no
  Partner accounts exist and now requires that role and related actions to be
  hidden/disabled; implementation is pending, not completed by this documentation.
- Internal reports include the Activity fiche in PDF and Excel formats.
- Reviewer emails use designated-recipient weekday summaries, including older
  pending requests. Returns email one eligible responsible Agent while retaining
  all responsible Agents’ in-app notices. Legacy reviewer mail is suppressed.
- Form validation runs on submit, then displays all detected errors together
  inline in French and preserves the editor after a failed save. Authentication
  errors remain deliberately generic.

## Consolidated Dashboard feature branch

`feature/consolidated-dashboard` adds cumulative PTA monitoring and independent
dated financial reporting, with actor-authorized totals/options/contributions and
global personal attention. Historical spending remains unavailable; no ledger,
migration, dedicated presentation mode or Dashboard export is introduced. See
[the plan and verification record](dashboard-implementation-plan.md). The branch
is isolated from ongoing access/attachment work and is not merged or deployed.
Partner disablement and future GS/custom permissions retain their separate
integration boundaries. Focused runtime checks and independent review are recorded
in the plan; repository-wide mypy still has pre-existing failures (no new
diagnostics compared with the isolated base). Delivery is by PR only.
PR #2 includes user-review corrections to year selection, partial drawer totals
and reference visual alignment, including removal of the question-mark controls.
The user authorized commit and PR update; merging and deployment remain excluded.

## Delivery boundary

Staging uses the Render-based image and non-sensitive demonstration data. The
intended production topology is the Nginx, FastAPI and PostgreSQL VM described
in [the technical architecture](document-technique-architecture.md). The
`preprod` branch carries the production candidate configuration, but repository
configuration is not evidence that a live deployment, client access, email
delivery or external acceptance has completed.

The environment branches `main`, `staging` and `preprod` must carry the same
documentation set. New feature branches start from `main` and update their
documentation with code before promotion. Existing stale branches are not
maintained.

## Client meeting and SSO documentation

The [meeting plan](client-meeting-plan.md) records approved requirements and the
proposed phases. Phase 1 is implemented in the working tree with independent
review complete and no remaining blockers: mobile navigation and content-driven tables. Browser checks
confirm the existing 6 px badge radius; the reported square appearance was not
reproduced on the checked screens. Evidence and limits are in the meeting plan.
Phase 2 now shares the Project/PTA selector presentation, removes redundant financial
dialog sections and internal dotted context, and fixes hidden filters intercepting
Escape and the reviewer creation-link redirect loop. Final verification and both
independent reviews completed on December 28 with no remaining blockers; evidence
and limits are recorded in the meeting plan. The remaining changes—application
access, modular roles/individual exceptions, oversight access, Partner disablement,
30 MiB attachments—remain pending. Partner portal copy belongs to its planned disablement. The
oversight role is **Garde des Sceaux (GS)**, the Minister of Justice. DSI owns
SSO users, access and roles in Keycloak;
permission management there depends on the ministry configuration. SIGRE Admins
retain local management for standard accounts only.

The [SSO handoff](sso-keycloak.md) brings the relevant configuration from local
`preprod` commit `566957b293c9c661787f5d64bdae3e3152e0dff0` into `main` documentation.
That branch contains local Keycloak code and migrations absent from `main`.
Its recorded discovery result does not establish live login; the ministry role
values for the access and business roles remain to be supplied. Other SSO checks
are deferred integration work, not open requirements questions. No code merge, connection, deployment
or fresh runtime test is part of this documentation update.

## Known implementation gap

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
