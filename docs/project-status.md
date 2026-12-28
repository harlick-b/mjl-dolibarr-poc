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
- External Partner access is disabled (phase 3, `f936eb3b`): invitations,
  sign-in, existing sessions, portal routes and sharing actions are blocked.
  Internal Partner/Project catalogues and historical evidence remain available.
  This is the delivered state; the updated phase 4 target will replace blanket
  denial with read-only PTF access scoped to its Admin-linked Partner.
- Activity and financial attachments accept up to 30 MiB per file with migration
  `0060_attachment_limit`; existing content and access checks remain in force.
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
delivery or external acceptance has completed.

The environment branches `main`, `staging` and `preprod` must carry the same
documentation set. New feature branches start from `main` and update their
documentation with code before promotion. Existing stale branches are not
maintained.

## Client meeting and SSO documentation

The [meeting plan](client-meeting-plan.md) records approved requirements and the
consolidated five-phase plan (0–4). Phases 0–2 are committed in `d1fa4efd`.
Phase 1 is implemented with independent
review complete and no remaining blockers: mobile navigation and content-driven tables. Browser checks
confirm the existing 6 px badge radius; the reported square appearance was not
reproduced on the checked screens. Evidence and limits are in the meeting plan.
Phase 2 now shares the Project/PTA selector presentation, removes redundant financial
dialog sections and internal dotted context, and fixes hidden filters intercepting
Escape and the reviewer creation-link redirect loop. Final verification and both
independent reviews completed on December 28 with no remaining blockers; evidence
and limits are recorded in the meeting plan. Phase 3 (attachments and Partner
controls) is committed in `f936eb3b`, with both independent reviews
complete and no remaining blockers in the slice. Focused checks passed; broader
backend and type-check failures reproduced on the baseline remain documented in
the meeting plan. No deployment was performed. Phase 4 is now authorized and in progress.
Its first step separates application admission from the business role: existing
accounts retain access, Admins can withdraw/restore standard-user admission,
and admitted accounts without a role see the shared waiting screen. This step
has passed focused verification and independent review. The current worktree also
restores guarded assignment of the three existing business roles to eligible standard
accounts, including waiting accounts, through the shared modal. Admission remains
independent; sessions are revoked and the change is audited. Configurable roles, individual
exceptions, GS and the now-approved Observateur/PTF categories remain to be
implemented within phase 4, including the shared Admin Partner-linking modal.
Role/exception management screens stay in scope; no new PTF-specific page,
portal or business action is requested. The
oversight role is **Garde des Sceaux (GS)**, the Minister of Justice. DSI owns
SSO users, access and roles in Keycloak;
permission management there depends on the ministry configuration. SIGRE Admins
retain local management for standard accounts only.

The [SSO handoff](sso-keycloak.md) brings the relevant configuration from local
`preprod` commit `566957b293c9c661787f5d64bdae3e3152e0dff0` into `main` documentation.
That branch contains local Keycloak code and migrations absent from `main`.
Its recorded discovery result does not establish live login. On December 28,
client role keys and their correspondence were confirmed and recorded in the
handoff; the client reports them enabled. Observateur now has an approved
submitted-business-only read scope; PTF has a Partner-scoped approved read scope,
including current documents without explicit sharing. Both remain protected
against writes. These are planned changes, not yet delivered access. The next delivery remains completion
of phase 4, followed by SSO integration and testing with DSI test accounts.
Existing configuration documentation governs that preparation. No code merge,
connection, deployment or fresh runtime test is part of this documentation update.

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


Release preparation (28 December 2026): Partner creation conflicts now refresh the
list while preserving the draft and error. Focused checks pass on main and
preprod (2 passed, 14 excluded by the filter on each). The user deferred inherited
broad-suite repairs until after deployment; those suites are not green.
