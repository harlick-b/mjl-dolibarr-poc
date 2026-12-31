# Project status

Updated 2026-12-31. SIGRE is under development. Implemented code is not, by
itself, production acceptance. [Business rules](business-rules.md) define
product behavior; [engineering](engineering.md), [security](security.md) and
[design](design.md) own their subjects. [README](../README.md) owns setup.

## Activity lifecycle test follow-up — 31 December 2026

The required connected CI submission journey now continues through Supervisor
return, Agent correction/resubmission and distinct Supervisor/Validator approval.
One focused Chromium journey passed against the real API and disposable PostgreSQL,
including unchanged original revision and corrected approved revision checks.
This uses synthetic authentication and direct record URLs; it does not establish
SSO readiness or record discovery. Tests only: the
[meeting plan](client-meeting-plan.md#correction-ciblée-du-parcours-connecté-dactivité--31-décembre-2026)
records the initial selector failure and final run.

Execution/funding/closure test corrections now cover Task progress, completion,
reasoned expense correction, funding reconciliation and terminal closure through
rendered controls. Focused Task/closure, desktop funding and three component
funding checks pass. All three funding journeys at 390px complete their business
interactions but fail document-width assertions (618–620px): diagnosis and an
application fix remain a separate slice. These controlled-API journeys do not
prove real persistence; no all-suite pass is claimed. See the
[execution test evidence](client-meeting-plan.md#correction-ciblée-des-tests-dexécution-financement-et-clôture--31-décembre-2026)
for interrupted runs, focused reruns and the remaining layout finding.

## Role administration follow-up — 31 December 2026

Three UI findings are corrected: uncertain creation cannot
be blindly retried from its draft; transient reload failures preserve unsaved
permissions; invalid dependencies receive visible keyboard focus. No API or
business-rule change. The [meeting plan](client-meeting-plan.md#corrections-de-ladministration-des-rôles--31-décembre-2026)
records the bounded scope and verification. Independent review cleared these
three corrections; desktop and mobile dependency-focus checks passed. No merge,
push or deployment is included.

Local SSO browser checks used actual FastAPI/PostgreSQL and a synthetic provider,
not client Keycloak. Sign-in, renewal, admission-only waiting, admission withdrawal
and clear refusal messages were exercised. The reproduced P1 provider-logout
finding is now corrected: HTTP 204 preserves status/headers
when the caller requests the response envelope; ordinary callers still receive
`null`. Verification: 49 focused frontend tests passed and 9 local SSO browser
scenarios passed, including provider logout and refusal of protected navigation
after logout. Independent review cleared this bounded fix. The provider is
synthetic; this does not establish client Keycloak/VM acceptance.

GS, Observateur, PTF and custom-role SSO sign-in are still rejected by the current
four-role ministry mapper. UI tests confirmed this documented integration limit;
it is not compatible with claiming the full modular-role SSO rollout complete.
Actual client Keycloak/VM acceptance remains unverified.

The subsequent static test audit led to test-only corrections: retired local-account
browser actions are replaced with the current PTF-link journey; role-copy isolation,
refused exception preservation and logout caller contracts have stronger assertions.
SSO waiting/logout now checks the SSO-only landing screen. Focused final checks passed;
the initial browser/backend failures and separate reruns are recorded in the
[meeting plan](client-meeting-plan.md#corrections-ciblées-des-tests-rôlespermissions-et-sso--31-décembre-2026).
These controlled browser checks do not establish real Keycloak integration. No
application behavior changed, and no broad suite was rerun.

## Financial-request UI checks — 31 December 2026

Seven local browser scenarios passed against actual FastAPI/disposable PostgreSQL:
amount/file limits, cancellation, return and resubmission, distinct reviewers,
response-loss recovery without duplicate requests, partial virement and payment
confirmation, and mobile zero-spending approval. No captured JavaScript errors or
confirmed functional defects in these scenarios. The zero-spending modal repeats
its title; this minor UX cleanup remains open. No finance implementation changed.
The [meeting plan](client-meeting-plan.md#recette-ui-des-demandes-financières--31-décembre-2026)
records evidence and limits: reversement, additional funding, full settlement/
closure and valid attachment download remain outside this run. A subsequent
independent test-quality audit found forced reloads/direct navigation, incomplete
visible-outcome assertions and a runner that does not propagate scenario failures.
The recorded seven passes remain focused integration evidence, not a continuous
real-user journey audit. No finance defect is inferred solely from these test gaps.

## Main / preprod integration candidate

The [integration plan](main-preprod-integration-plan.md) records the candidate
based on published main `bbca5fb9` and preprod `9988e525`. Conflicting source
content has been reconciled locally; focused validation and independent review
passed for the prepared candidates. Local squash merges into both branches are authorized on 31 December.
Follow-up CI packaging and formatting findings are fixed and independently
reviewed: the built CI image discovers 1,285 tests and passes Ruff/formatting;
preprod discovers 1,332 tests. These collection checks do not execute the suite.
Push and deployment remain outside this integration step.
The shared migration sequence preserves main through `0068_user_permissions`
and adds storage/SSO migrations through `0072_keycloak_sessions`.

The VM still runs the earlier package `2eedf35b` at `0065_vm_attachment_limit`.
The user authorizes a one-time reset of this unused validation database without
backup. No reset, deployment or account activation has been performed here.
Subsequent releases use ordinary forward migrations, preserving data.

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
Users/Roles/Permissions/PTF corrections and authentication integration have separate
owners. Preprod `9988e525` contains the new SSO-only VM login and failure references;
the local integration candidate now includes that slice. The complete account-administration cutover is
still separate work.

## Main implementation boundary

- Shared authentication supports SSO-only login through an explicit runtime policy.
  Local/staging compatibility retains password and email OTP; account administration
  and expanded SSO role mapping remain separately owned work.
- Planning follows Partner, Project, annual PTA, Activity, Task and Subtask.
- Activities use immutable revisions and two-stage Supervisor/Validator review.
- Execution, financial requests, withdrawals, annual transfers, closure and
  audit history follow `business-rules.md`.
- Admins can invite additional Admins, who use standard password recovery;
  the one-time bootstrap Admin remains protected from application recovery and
  invitation reissue. Admin role changes and deactivation remain disabled.
- Phase 3's blanket Partner denial is historical. Main's S4/S5 work supplies
  protected reader scopes and Partner linkage; this does not establish live SSO
  access for those profiles. Preprod's early four-role release has not integrated
  that permission model yet.
- Activity and financial attachments accept up to 30 MiB per file with migration
  `0060_attachment_limit`; existing content and access checks remain in force.
- Internal reports include the Activity fiche in PDF and Excel formats.
- Reviewer emails use designated-recipient weekday summaries, including older
  pending requests. Returns email one eligible responsible Agent while retaining
  all responsible Agents’ in-app notices. Legacy reviewer mail is suppressed.
- Form validation runs on submit, then displays all detected errors together
  inline in French and preserves the editor after a failed save. Authentication
  failures remain secret-safe; preprod adds bounded explanations and support references.

## Delivery boundary

Staging uses the Render-based image and non-sensitive demonstration data. The
intended production topology is the Nginx, FastAPI and PostgreSQL VM described
in [the technical architecture](document-technique-architecture.md). The
`preprod` branch carries the production candidate configuration, but repository
configuration is not evidence that a live deployment, client access, email
delivery or external acceptance has completed.

Main owns shared product documentation; promoted application changes must keep
those requirements consistent across branches. Preprod additionally owns its
ministry deployment configuration and operational evidence. Do not require
identical deployment documentation or overwrite shared rules with an older
release's restricted scope. New feature branches start from main; stale branches
are not maintained by this integration.

### Preprod evidence retained for integration

The VM runs package `2eedf35b`, migrated through `0065_vm_attachment_limit`.
The user reported both containers healthy and HTTP 200 on port 8080; the ministry
confirmed public HTTPS availability. No successful user login has been reported.
The later source `9988e525` has not been deployed. Its authentication candidate
passed 102 focused backend and 30 frontend tests; those results do not validate
the combined branch or prove live sign-in. The user supplied a failed-login
screenshot and backend callback logs with `invalid` and `denied` outcomes. Their
root cause is not established; a live retry after release remains necessary.
MinIO object operations remain untested
under the user's read-only diagnostic limit. Detailed release procedures and
ministry configuration stay with preprod.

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
independent; sessions are revoked and the change is audited. At that phase, configurable roles, individual
exceptions, GS/Observateur/PTF and the shared Admin Partner-linking modal remained
to be implemented. The subsequent S4/S5 work below supplies those capabilities
on main; integration with preprod SSO remains pending.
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
  disposable data using the VM operations runbook maintained on `preprod`,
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
