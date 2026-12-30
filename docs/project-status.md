# Project status

Updated 2026-12-30. SIGRE is under development. Implemented code is not, by
itself, production acceptance. [Business rules](business-rules.md) define
product behavior; [engineering](engineering.md), [security](security.md) and
[design](design.md) own their subjects. [README](../README.md) owns setup.

## Latest target change

SSO-only is now requested for all accounts. The current implementation is still
hybrid across branches; local login/account actions must be retired as described
in the [impact plan](client-meeting-plan.md#passage-au-sso-unique--impact-et-plan-30-décembre).
Permissions, role administration and PTF scope remain in SIGRE. Correction lot 1
now removes obsolete account controls and the authentication filter/column from
Users, corrects its table states/layout and retained capability labels, and hides
`accounts.manage` in permission views without changing runtime grants or APIs.
Lot 2 removes the drawer Authentication section, corrects its composition and
protected Admin view, and preserves exception editing and failure recovery.
This UI work does not implement the SSO-only authentication cutover.
The current session is limited to Users/Roles/Permissions/PTF corrections and
obsolete UI removal. Authentication, professional profile, local-entrypoint
retirement and SSO cutover belong to the separate `preprod` session. No new
visuals are required; removed controls will not receive further visual polish.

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
the meeting plan. No deployment was performed. Phase 4 resumed with S1, followed by the separately authorized S2 programming slice.
Its first step separates application admission from the business role: existing
accounts retain access, Admins can withdraw/restore standard-user admission,
and admitted accounts without a role see the shared waiting screen. This step
has passed focused verification and independent review. Commit `cfb1977c` also
restores guarded assignment of the three existing business roles to eligible standard
accounts, including waiting accounts, through the shared modal. Admission remains
independent; sessions are revoked and the change is audited. Configurable roles, individual
exceptions, GS and the now-approved Observateur/PTF categories remain to be
implemented within phase 4, including the shared Admin Partner-linking modal.
Role/exception management screens stay in scope; no new PTF-specific page,
portal or business action is requested. The
oversight role is **Garde des Sceaux (GS)**, the Minister of Justice. DSI owns
SSO users, access and roles in Keycloak;
the revised target gives SIGRE a shared role catalogue, role permissions and
individual exceptions for both standard and SSO accounts. SIGRE Admins cannot
override external identity, admission, role assignment or lifecycle. Admin is
immutable; other protected profiles retain their ceilings. No standard-to-SSO
conversion is needed. Operational reference profiles may receive any existing
business action, subject to assignment, authorship and workflow safeguards.

The [SSO handoff](sso-keycloak.md) brings the relevant configuration from local
`preprod` commit `566957b293c9c661787f5d64bdae3e3152e0dff0` into `main` documentation.
That branch contains local Keycloak code and migrations absent from `main`.
Its recorded discovery result does not establish live login. On December 28,
client role keys and their correspondence were confirmed and recorded in the
handoff; the client reports them enabled. Observateur now has an approved
submitted-business-only read scope; PTF has a Partner-scoped approved read scope,
including current documents without explicit sharing. Both remain protected
against writes. These are planned changes, not yet delivered access. The remaining roadmap has six slices: shared foundation with a real read
journey; programming/assignment/review enforcement; execution/finance enforcement;
protected consultation and document scope; role/exception administration after
all enforcement is verified; then SSO and integrated acceptance. New configurable
rights and reader assignments stay unavailable publicly until the administration
slice. Visual validation precedes its screens and the Partner-link modal. Each
slice carries its tests, documentation and independent review. The revised
[meeting plan](client-meeting-plan.md) owns the details. S1 now provides the code-owned catalogue, persisted native grants and individual
exceptions, and the shared evaluator on PTA list/detail reads. New role assignment
and permission administration were deferred to S5 (delivered below). Same-session denial/recovery
and migration checks passed on disposable data; the meeting plan records the exact
checks and the independently reproduced preexisting global ORM discrepancy.
S2 (programming, assignments and review) is implemented and independently reviewed.
Focused verification is complete; the meeting plan records mixed broader runs,
passing corrected-case reruns and independently reproduced baseline failures. It adds current action checks to catalogue, planning,
assignment/review candidates, commands, UI actions and related notifications.
S2 is committed as `39bceefe`. S3 (execution/finance/closure) is implemented and independently reviewed,
with no remaining blocking findings; it is committed as `ab716788`. Focused
verification and disclosed broader-run limitations are recorded in the meeting plan. It
separates progress and expense actions, applies current rights to financial
commands/reviews and notifications, and preserves actual historical actor roles
with migration `0064_financial_permissions`. S4 protected reads, document publication/permissions and the nonpublic first PTF
binding are implemented and independently reviewed; focused verification and its
broader-run limitations are recorded in the meeting plan. Existing screens follow
read/export/upload denials. That S4 implementation is committed as `960ccd41`.
The December 30 supplied visuals now have a prepared PTF-link modal component with
a separate irreversible-action confirmation; focused component/browser checks and
the user-requested visual corrections are verified locally (typography, compact
selected list, actionable error copy and safe search Enter). Both independent
reviews cleared the corrected candidate. The modal was subsequently committed and connected in S5 step 2 to its host page,
CTA and protected API. Active catalogue roles are now available for standard invitations
and assignments; linked PTF standard accounts can sign in within their scope.
Migration 0065 preserves legacy files without making up provenance;
five adjacent test failures reproduce on committed S3 (see the meeting plan).
The following paragraph records the completed prerequisite split. The December 30 planning update in
the meeting plan records the supplied administration references, creation from
scratch without a profile selector, shared confirmations and a proposed action
catalogue split before S5. The user approved that separate 70 → 91 permission
implementation lot. Its migration, action consumers and filtered read projections
were committed in `5beadac6`. The requested follow-up review corrected
revision totals, hidden financial state filters, PTA child-data isolation,
project/PTA navigation/loading and finance-only agent options. Both independent
reviewers closed their findings. The latest focused backend run had 10 passes
and one fixture failure, then the corrected workflow passed its focused rerun;
the final reader-access regression run passed all 6 tests.
The latest UI run has 62 passes, 2 baseline failures and 4 existing skips; the
new restricted project/PTA cases pass. Build and changed-file lint/format checks
pass. Two earlier dashboard fixture failures and the two current project-denial
UI failures reproduce on committed HEAD; mypy still reports 88 baseline errors,
with none introduced by this lot. Full commands, prior runs and candidate hashes
are in the plan; no full-suite success is claimed.
S5 step 1 now implements Roles UI/API: list, empty/copy creation, configuration,
impact confirmation, native restoration and unused-custom activation lifecycle.
Migration 0067 adds names, stable directory keys, creation timestamps and versions.
The role identifier appears only in the permission header. Shared confirmations
also serve the prepared PTF modal. Existing Users actions remain unchanged.
S5 step 2 implements Users source/admission filters, custom-role invitation and
assignment, individual inherited/allow/deny choices with server preview and audit,
and the existing PTF modal’s protected API. Migration 0068 opens custom assignment
and versions exceptions separately from authentication sessions. Protected profile
ceilings and partner bindings remain enforced. Step 2 is committed as `f5f3bb78`.
S5 step 3 integrated review is complete locally, with both independent reviews
cleared. Its tests cover live API permission changes, restoration and concurrent
edits. The initial broad run had failures; every affected case passed a focused
rerun. UI: 37 passing tests, build and native Chromium 200% zoom checked. This is
not connected-browser or external acceptance. S6/SSO and deployment remain separate
on `preprod`. Commands, source fingerprints and limitations are in the plan.
The subsequent Users/permissions visual audit reopened presentation work. Lot 1
now corrects the Users composition, table states and retained capability labels,
and removes obsolete account controls. Lot 2 implements the drawer correction,
read-only Admin presentation and conditional copy, with Roles regression checks
and a scoped PTF modal overflow correction. Both independent reviews cleared;
lot 2 is reviewed and authorized for commit. Final checks: 33 UI tests, then 4 focused PTF tests
after the last style correction; build and browser checks including native 200%
zoom passed. These are simulated-API checks, not connected acceptance. The
[S5 correction plan](client-meeting-plan.md#s5--correction-visuelle-utilisateurs-et-permissions-30-décembre)
records current evidence and limits separately from earlier functional results.
Existing configuration documentation governs SSO preparation; no connection or
deployment occurred.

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
