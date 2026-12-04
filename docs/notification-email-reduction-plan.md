# Targeted notification emails — implementation plan

Date: 2026-12-03
Status: Reviewer summary delivery implemented on main; production scheduling and
live delivery acceptance remain pending.

## Outcome and invariants

Send fewer business emails to fewer people. Preserve existing in-app notification
creation, recipients, read/handled states and history. Project Supervisor membership
and email designation do not change Activity assignments, visibility, reviewer eligibility
or permissions. Preserve
no-self-review, frozen contributor exclusions, exact amounts and existing workflows.
Account invitations, OTP, recovery and password-change notices remain unchanged.
No bulk historical email replay, generic notification framework, preference centre,
queue, automatic retry, provider change or backup reviewer is included.

This plan records the user's agreed changes to the current email policy in
[business rules](business-rules.md). Update that guide alongside implementation;
its existing per-event reviewer/per-assignee email rules describe the old behavior.
Follow [engineering](engineering.md), [security](security.md), [design](design.md)
and the accepted [API](engineering-standards-api.md) / [UI](engineering-standards-ui.md)
standards and [adaptations](engineering-standards-adoption-plan.md).

## Agreed recipient and timing contract

| Email | Recipient | Timing |
| --- | --- | --- |
| Review summary | Project's designated active Supervisor, for requests they can review | One combined email per person, weekdays at 08:00 Africa/Porto-Novo |
| Final-review summary | One designated active Validator across all Projects, for requests they can review | Same schedule; one combined email |
| Return requiring correction | Submitter of that particular Activity revision or financial request, if an active assigned Agent; otherwise fallback below | Immediate, one recipient |
| New assignment | Each newly assigned Agent, under existing assignment rules | Immediate; existing self-creation and unchanged-assignment exclusions |
| Deadline reminder | Activity creator, if an active currently assigned Agent; otherwise fallback below | Existing one-time reminder window; one recipient |
| Final approval | No email | Existing in-app only |

Fallback means the active Agent with the longest continuous current assignment.
Order by assignment timestamp, then a stable identifier for ties. Removal and
re-addition starts a new assignment period. Supervisor/Validator-created Activities
use this fallback for deadline emails. No eligible Agent means no email; record
why, without widening the audience. Temporary leave is not tracked: 'absent' means
inactive or no longer assigned, not offline or on holiday.

A Validator manages Project Supervisor assignments, the Project's one Supervisor
email recipient and the single shared Validator recipient. Several Supervisors may
be assigned to one Project, and each Supervisor may cover several Projects. The
Validator explicitly selects one of the assigned Supervisors as email recipient;
there is no automatic choice or replacement. Select eligible
application accounts, not free-text email addresses. There are no backup recipients.
Supervisor selection is optional: zero assigned Supervisors and no Supervisor
email recipient must not prevent Project creation, saving or existing workflow
submission. Show the missing email configuration without making it a required field.
Missing, inactive or ineligible reviewers receive no email for the affected items;
existing eligible reviewers retain their unchanged in-app work queues. Surface
missing configuration or eligibility problems to the Validator without generating
another broadcast email or changing the notification inbox.

## Summary behavior and readable content

- Include Activity initial submission, amendment, withdrawal and annual transfer,
  and funding, disbursement, virement and zero-spending review requests.
- Query current actionable work using existing workflow eligibility rules. Do not
  derive pending work from unread notifications. Include work pending before rollout
  in the first summary; never replay its old individual notification emails.
- Resolve current designations, account state and review eligibility at dispatch.
  Exclude handled, cancelled, withdrawn, superseded or otherwise no-longer-actionable
  requests. Reassigned Projects appear only for their current designated Supervisor.
- Group by Project. Combine all eligible Projects/request types for each recipient.
  Repeat unfinished requests on subsequent eligible days. No pending work means
  no email. Weekend submissions wait until Monday; public holidays are not excluded.
- Reuse approved SIGRE HTML/plain-text templates, typography and colors. Use natural
  French, Activity name/reference, request type and a useful link to the existing
  destination. Include exact XOF amounts only where useful for financial review.
  No internal IDs, delivery diagnostics, invented urgency or decorative filler.
- Show an accurate total and a bounded readable list, with links to existing work
  queues for the rest. Do not invent a filtered route that the application lacks.
  A pending item is new to this recipient if its request/stage identity has not
  appeared individually in a prior summary accepted by the mail provider. Failed,
  skipped or uncertain attempts do not mark it as previously presented. Items
  omitted from the bounded list are not marked as individually shown merely
  because they contributed to a total. Persist the identities actually listed;
  do not infer newness from a 24-hour interval. Provider acceptance does not prove
  inbox delivery or reading. An uncertain prior attempt may therefore be followed
  by the same item labelled new in the next scheduled recap, never a same-day retry.
- Authorization is checked again when a link is opened. An action can be completed
  between email preparation and reading; the destination must show current state.

The recap template is implemented in the existing SIGRE email shell. Before
enabling delivery, review
rendered examples with one request, several Projects and an overflow list, on
narrow and desktop widths. Check natural French wording, accurate totals, useful
links and readable grouping; automated rendering alone does not establish visual
acceptance.

## Delivery and historical integrity

Use a focused operational command under `backend/app/tasks`, the existing Resend
adapter and bounded delivery helper. Set `MJL_REVIEWER_SUMMARY_ENABLED=true` in the
same deployment change that starts the scheduler; both the command and legacy
review-email suppression remain disabled until this flag is enabled. A scheduler invokes the command; do not attach
it to web-worker startup or rely on an open browser. Production scheduler setup is
a separate authorized operation, not part of drafting or local implementation.

Persist a durable per-recipient/local-date claim before external delivery. Concurrent
or repeated invocations cannot create a second summary attempt for that date.
A change of designation does not reset this limit: a recipient already attempted
today receives newly allocated pending work in their next eligible daily summary.
A newly designated recipient with no attempt today may receive that day's summary
if the command runs again within the eligible period.
Record included request/stage identities and delivery outcome with minimal metadata.
Keep mail network calls outside transactions. Distinguish accepted, failed, skipped
and uncertain outcomes; a crash after claiming or provider timeout must not trigger
blind retry. The next scheduled day builds a fresh summary of current pending work.

Proposed operational default: invocation before 08:00 or on weekends does nothing;
a delayed invocation after 08:00 may send that day's unattempted summary. Do not
backfill missed calendar days. Confirm this default when scheduling is configured.

Deadline emails need an Activity/approved-end-date delivery claim independent of
per-Agent in-app reminder cycles. Assignment changes must not produce extra emails
for an already attempted date cycle; a changed approved end date creates its normal
new cycle. During migration, existing accepted, failed or uncertain attempts count
as attempted; never resend them to a newly selected Agent. In particular, legacy
`email_status="unconfirmed"` with non-null `email_completed_at` means delivery was
already claimed and may have occurred before a crash: treat it as uncertain,
without rewriting the historical row. Do not infer an unattempted cycle from
status alone. Skipped/non-attempted cycles require current eligibility evaluation.
Preserve all original evidence.
Correction delivery likewise selects/claims one recipient per returned request/stage,
while retaining all existing in-app recipients. Recheck eligibility before claiming;
after an uncertain attempt do not try a different recipient.

## Ordered implementation slices

Each row is one complete slice. Update this table and its evidence after completion;
do not silently subdivide or begin the next slice without authorization. Changes
may be developed in order, but activate the email policy only when the complete
rollout checks below pass. A local intermediate commit is not rollout readiness.

| Order | Slice and changed seams | Focused verification | Status |
| --- | --- | --- | --- |
| 1 | Recipient configuration: multiple Project Supervisors, one explicit Supervisor email recipient per Project and one shared Validator recipient; Validator-only creation/editing, optimistic conflict handling and atomic audit. | Assignment preservation, search/selection, role/state checks, concurrent edits, readable audit, migration compatibility and final-candidate tests. | Findings corrected; isolated 0057 verified; combined 0058 check pending |
| 2 | Immediate Agent emails: correction submitter selection/fallback and single-recipient deadline delivery; preserve assignment emails and all in-app records. Adapt `workflow_notifications.py`, `financial_notifications.py`, `activity_reminders.py` and existing delivery seams. | Specific request submitter vs Activity creator, active/unassigned fallback, reviewer-created Activity, tied/re-added assignments, no recipient, unchanged in-app recipient counts, date/closure exclusions, legacy cycles including a claimed unconfirmed attempt, and repeated/concurrent dispatch. | Pending |
| 3 | Daily reviewer summaries: current pending-work query, durable claims/item records, scheduled command and human-readable HTML/plain-text template. Replace individual reviewer email attempts without suppressing in-app creation. | Combined Projects/types, both stages, no-self-review, changed designations, no eligible recipient, handled items, weekend/08:00 boundary, empty summary, concurrent commands, failed/uncertain delivery, next-day pending work, same-day designation changes, new labels after failed/uncertain attempts or overflow omission, bounded content and escaped values. | Implemented on `main`; focused checks pass |
| 4 | Integration and rollout preparation: configure/validate recipients, verify all workflows together, reconcile docs and provide scheduler invocation/operating instructions in README. Preserve old records and disable legacy reviewer delivery at the same cutover that enables summaries. | Fresh/upgrade migrations and final schema hash, no duplicate old/new delivery, historical attempts not replayed, unchanged authentication/assignment/in-app behavior, rendered mail review, full changed-workflow checks and independent final review. | Pending |

Use existing controller/query/serializer/API ownership and RestClient/useAPI,
Query, localization, Sonner and approved UI controls. Reuse current permission and
workflow calculations; do not duplicate them into a competing review authority.
Choose precise fields/routes only after inspecting those seams at implementation.
Any necessary standards adaptation belongs in the existing adoption guide.

## Slice 1 correction and extension plan

The user's latest decision supersedes the single-Supervisor model. This is one
coherent correction slice; it does not start immediate-email or recap delivery.
The implementation now covers Project creation and editing, searchable multiple
assignment, explicit recipient selection, preservation safeguards and audit registration.

### 1. Preserve saved data and form drafts

- Background reads, reconnects, searches, pagination, missing search results and
  account deactivation must never remove or replace saved assignments or recipients.
  Only an explicit authorized save of a deliberate change may alter them; audit
  preserves the previous facts. Apply this invariant to the touched configuration
  flows without claiming a whole-application background-job audit.
- Keep selected people as explicit draft state, independently of search results
  and disabled HTML options. Retain inactive or role-changed existing assignees
  with a warning. Validate active Supervisor eligibility for new assignments;
  permit retaining unavailable existing assignments during unrelated edits.
- Capture field values and their Project/shared-recipient version tokens together.
  A refetch must not substitute a newer token into an older draft. On conflict,
  preserve the draft, show the conflict and let the Validator deliberately reload
  and reconcile; never resubmit automatically. Disable editing while saving.

### 2. Support multiple Supervisors without losing existing selections

- Store unique Project–Supervisor memberships. Keep the single Project email
  recipient separately and require it to be a member when newly designated.
  The shared Validator recipient remains a separate global setting.
- Accept zero Supervisor memberships on creation and editing. Missing membership
  or email designation must not block submission or saving; do not introduce a
  required-selection rule in either the UI or API.
- Preserve every existing non-null single Supervisor as both an assigned
  Supervisor and the existing email recipient, including unavailable accounts.
  Preserve null settings and historical audit records; do not invent contacts.
- Inspect whether migration 0055 has been applied outside disposable verification.
  Preserve any applied migration identity and use a forward migration for the
  extension when needed. Verify both existing-record upgrade and fresh installation,
  then update the exact schema guard for the final candidate.
- Extend Project create/edit/read contracts together. Omitted assignment fields
  preserve saved configuration; an explicitly supplied empty selection is a
  deliberate removal. Save name, assignments and any explicitly edited recipient
  atomically. Consolidate duplicated mutation logic so both existing update paths
  enforce identical preservation, eligibility and conflict rules.
- If the chosen email recipient is removed from membership, require an explicit
  replacement or explicit clearing before saving. Never silently select another
  Supervisor. Missing configuration stays permitted and visibly flagged so it
  does not block existing Project workflows. Do not add assignment emails.

### 3. Add searchable assignment to Project creation and editing

- Reuse the approved Activity-detail Agent assignment interaction: search by name,
  click a result to add it, display selected people, explicitly remove a selection.
  Support several Supervisors, avoid duplicates and keep selections across searches
  and pages. Clicking changes the draft; Save commits it, Cancel discards it.
- Reuse existing search-panel, modal, button and pagination components. Provide
  role-filtered, authorized cursor search with the standard default 60/max 100;
  do not download all accounts or copy Agent-specific permission rules.
- Add a clearly labelled single email-recipient choice among assigned Supervisors.
  Keep the shared Validator email setting clearly labelled as applying to all
  Projects; ordinary Project creation must not reset that global setting.
- Show missing/unavailable Supervisor email configuration on Project rows and
  the shared Validator configuration warning to Validators. Show loading, empty
  results and retryable failures explicitly. Unrelated Project edits remain
  available when search fails, using preserved selections.
- Use French localization and the existing approved design. Preserve Activity
  Agent assignment behavior when reusing its components.

### 4. Make assignment changes visible in History

- Register the reviewer/assignment audit actions in the existing vocabulary,
  authorized History filters and export presentation. Record added/removed
  memberships and old/new email recipient facts in the same transaction as changes.
- Do not emit assignment-change events or advance configuration versions for a
  rename-only save. Keep Project membership changes and shared Validator changes
  under their corresponding conflict tokens; unrelated Projects must not acquire
  artificial conflicts solely from another Project's Supervisor update.

### 5. Verify the final candidate and correct completion evidence

- Disposable PostgreSQL: fresh/upgrade migrations and guard; retained old single
  assignments; many-to-many membership; Validator-only mutation/search; invalid
  new recipients rejected; retained inactive selections; duplicate prevention;
  missing configuration; atomic failure and audit list/export visibility.
- Check a stale shared-recipient token with a current Project version: the entire
  attempted edit must fail without changing the name or assignments. Exercise
  concurrent updates and rename-only saves without configuration-version churn.
- Frontend: create/edit multiple selection, search/page retention, cancellation,
  successful creation and saving with no Supervisor selected,
  explicit removal of the recipient, unavailable selections, load failure/retry,
  configuration warnings, refetch during an open draft and conflict recovery.
  Include a real-browser regression for disabled-option submission: JSDOM did
  not reproduce the browser omission found during review.
- Rerun affected backend/frontend checks on the final source, plus lint, format
  and diff checks. Resolve the reported modal-focus failure or prove it exists
  on the baseline; record exact commands, counts, skips and limitations. Earlier
  backend passes do not validate later edits. Update this plan/project status only
  with actual evidence; do not mark the slice complete with required checks pending.
- Finish with a separate review-only agent inspecting requirements, actual diff,
  adjacent behavior and fresh evidence. Fix accepted findings and return to that
  reviewer. Stop after this correction slice; subsequent email slices remain pending.

## Rollout dependencies and completion evidence

Before switching delivery, the Validator must configure the shared recipient and
Supervisors for applicable Projects. Verify eligibility gaps; no automatic choice,
backup or old broadcast fallback is allowed. Existing workflows must not become
blocked just because email configuration is incomplete.

Scheduler host, operator and invocation mechanism remain external deployment inputs.
No production schedule, credentials, resource or real bulk email is changed by this
plan. Local tests use disposable data and captured mail. Live delivery/rendering
checks require an explicitly selected recipient, not the production user list.

Record actual commands, source commit, migration head/hash, test counts, skips and
known limitations. Use disposable PostgreSQL for claims, constraints, transactions
and concurrency; focused frontend tests for configuration and existing inbox
regressions; HTML/plain-text render checks for all changed emails. Do not present
provider acceptance, passing tests or local previews as inbox or production acceptance.
Update project status when implementation changes capabilities, and evaluate durable
lessons without adding generic process notes.

Each slice ends with a separate review-only agent that did not implement it. The
reviewer inspects the requirements, actual diff, surrounding code and fresh evidence;
it reports severity, file/line, impact and smallest correction without editing.
The implementer resolves accepted findings and returns the candidate to that same
reviewer. Blocking findings and verification gaps must be resolved before completion.
The final integration review explicitly checks that only email behavior changed.

Plan review (2026-12-03): a separate review-only agent checked the agreed decisions,
current business rules and existing delivery/reminder seams; no blocking findings.
Local documentation references and `git diff --check` passed. Runtime tests were
not run because this task changed only this plan.

Implementation evidence (2026-12-03): Slice 1 added migration `0055_notification_reviewer_settings`,
Validator-only reviewer options/settings endpoints, atomic reviewer fields on the existing
Project edit transaction, optimistic project/context version checks, audit records and
localized inactive-assignment warnings. `ruff format`, scoped `ruff check`, frontend lint
and `git diff --check` passed. The focused frontend Planning test ran 21 tests with 16
passing, 4 skipped and one existing modal-focus failure. Backend runtime tests were
attempted but the disposable PostgreSQL instance stopped and could not be restarted in
the restricted environment; migration and earlier focused backend checks had passed
before that instance stopped. Independent review found and the implementation resolved
atomicity, assignment retention, stale-option refresh, unavailable-assignment visibility,
rename-only reviewer-version churn and mutation-response consistency. Slice 2 remains the
next ordered slice, not authorized by this correction plan. The later review
supersedes the completion claim above: inactive-assignment submission, draft/version
consistency, configuration visibility, audit visibility and final verification
require the correction steps recorded here.

Review corrections (2026-12-03): clarified interrupted historical reminder claims,
new-item labels and overflow accounting, and the daily cap after designation
changes. Added an explicit recap-template deliverable and rendered-preview check.
No application code, delivery configuration or runtime behavior changed.

Implementation progress (2026-12-03): the correction candidate now includes the
Project–Supervisor membership migration, optional searchable assignment controls in
Project creation/editing, explicit Project email-recipient selection, preserved draft
and version snapshots, role-filtered Supervisor search, and History vocabulary support.
Frontend build/lint and backend formatting/compile checks pass; the focused frontend
planning suite retains one baseline modal-focus failure. Disposable PostgreSQL runtime
verification remains incomplete because the temporary server does not persist between
restricted command sessions. Slice 1 remains open until the correction tests, schema
guard hash and independent final review are complete.

Correction verification (2026-12-03, supersedes the earlier completion claims):
fixed the RestClient array contract, restored shared Validator editing, preserved
membership when changing only a recipient, separated Project/shared conflict
tokens, rejected explicit null membership input, recorded initial/previous
recipient audit facts, retained readable selected names, and corrected closure
responses and unavailable-recipient warnings. Shared Validator values are sent
only after deliberate editing; refetches do not replace the draft's version.

The frozen source copy `/tmp/sigre-recipient-candidate` contains this slice through
`0057_project_supervisors`. Concurrent migration `0058_reversement_requests` and
its two new relation/head guard entries were excluded **only in that copy**; the
shared worktree was preserved. PostgreSQL 14 fresh migration fingerprint:
`f52fcb5f2f47b2b59b5ae6ad5fc7aa2ed1cb0a3f228483504c047a57cb9fe7f9`.
The real schema guard passed both fresh and 0055-to-0057 upgrade verification,
including preservation of an inactive legacy Supervisor.

Commands/evidence for that candidate:

- `pytest -q --tb=short tests/webapi/projects/test_reviewer_settings.py tests/webapi/projects/test_reviewer_migration.py`: **5 passed**, one dependency deprecation warning. Covers multiple assignment retention, explicit empty selections, null rejection, inactive retention, shared-recipient persistence and stale shared-edit atomic rejection.
- `npx vitest run src/pages/Planning/pages/sections/Projects.test.jsx src/hooks/useAssignmentAgents.test.jsx`: **4 passed**. Uses the actual Select control and checks search, retained labels, selection and the frozen shared-recipient version during refetch.
- Scoped Ruff, ESLint, `mypy --follow-imports=silent` on the three changed recipient controller/serializer files, and `git diff --check` passed. Frontend production build passed with the existing chunk-size warning.
- The strengthened nonempty-assignment closure regression passed separately: `pytest -q --tb=short tests/webapi/projects/test_reviewer_settings.py -k multiple_assignments` (**1 passed, 3 deselected**).
- Final API rerun after the explicit missing-context guards: `pytest -q --tb=short tests/webapi/projects/test_reviewer_settings.py` (**4 passed**, one dependency warning). Tested `projects.py` SHA-256: `48ec1368f064c48cb5693d4fac66f0e60f892f799d179e9831eef066baa7b1f5`; isolated authentication guard SHA-256: `1d30948110c879d39d96b2cfecf5c0e59d6ebb1221e6ef5378e1e3f2e5e2659a`.
- Separate specification and standards reviewers rechecked the corrected source and found no remaining blocking finding. Their final closure/warning corrections were incorporated.

Whole-worktree backend attempts failed when concurrent 0058 additions changed the
expected schema during verification. Those failures are not passes and the isolated
results do not certify the combined worktree. Complete combined migration/guard
verification after the other implementation stabilizes; no production migration,
email dispatch, commit or next slice was performed by this correction.

Combined-candidate follow-up: the 0058 migration/schema guard now passes on
disposable PostgreSQL 17. The final focused twelve-test backend run includes all
four reviewer-settings tests and the predecessor-upgrade preservation test,
alongside transfer/reversement integration checks. This supersedes the combined
schema blocker above, without claiming email-delivery or production acceptance.
Exact candidate hashes and commands are in `reversement-request-plan.md`.

## Reviewer summary review corrections - 2026-12-04

The summary now reads current Activity revisions and financial requests directly,
independently of historical notification rows or their old recipient lists. It
reuses workflow review permissions and frozen financial reviewer exclusions.
Closed Activities remain eligible for reversement review; financial work paused
by a transfer is excluded until it becomes actionable again. Activity request
labels distinguish withdrawal, transfer and amendment; financial labels include
exact XOF amounts.

The daily claim stores only the request/stage identities actually displayed.
Only provider-accepted summaries mark those identities as previously presented;
overflow, failed and uncertain attempts remain new on a later eligible day.
New items receive priority within the twenty-item limit. Failed or uncertain
attempts retain their daily claim, preventing same-day retries.

The command loads policy with its database URL and refuses disabled authentication
cleanly. A type-only dependency on the web routing layer was replaced with the
existing AuthService type so the standalone command can import financial rules.
No migration, schema fingerprint, new environment setting, delivery provider or
scheduler configuration was changed by these corrections.

Verification candidate: uncommitted correction on `main` at base `e522599d`, in
`/tmp/sigre-summary-fix`. Tests use disposable PostgreSQL 14 databases and the
synthetic mailbox, with the real fresh-0059 schema guard. The command regression
also downgrades an empty delivery table to 0058, upgrades to 0059 and dispatches
in a separate Python process. No shared database or real recipient was used.

Regression coverage exercises enabled weekday delivery, pre-cutoff/weekend skips,
old requests without notification rows, concurrent daily claims, subsequent-day
pending work, overflow, both review stages, failed/uncertain delivery, closed and
transfer-paused reversements, escaped template values and command policy loading.
The existing CI `pytest -q` command discovers these tests automatically.

Final checks from the correction worktree (backend commands run in `backend/`):

- `TEST_DATABASE_URL=<disposable PostgreSQL URL> pytest tests/tasks -q --tb=short --show-capture=no`: **11 passed in 48.41s**, no skips; one existing Starlette/httpx deprecation warning. This is the final run after typing fixes, not the earlier 90.46s run.
- `mypy --follow-imports=silent app/tasks/reviewer_summaries.py app/planning/notifications/reviewer_summary_items.py`: passed, two files.
- Scoped `ruff check`, `ruff format --check` (five Python files) and `git diff --check`: passed.
- Independent specification and standards reviews inspected the actual diff and new files; no blocking findings remained. No full backend or frontend suite was run for this focused backend correction.

Tested SHA-256 identities: task `f1448815d34861f8c553d6e9e390ff7490741b0bc6e08fef896bedde80c370e6`; current-work query `a97c781bda386bcf703cb35db4b4657f936b6841b0060007b0bc2c9b89f1d3cf`; unchanged migration 0059 `dccc3bebbdb8ffafc34370fb95cbae36f0229997548766a6d755c7f80c926a62`.

Production scheduling, live delivery acceptance and rendered email-client checks
at narrow/desktop widths remain deployment gates; this correction does not
complete the separate Agent outcome/deadline email slice.

### Follow-up review corrections - 2026-12-04

Expense-correction summaries and approval now share the frozen execution-author
exclusion predicate. A regression creates a real expense correction and changes
its execution author's role/designation: neither the Supervisor nor Validator
receives an unactionable summary. Both cases reproduced the failure before fixing.

Summary selection loads pending revisions and financial requests by type, with
batched decisions, rather than issuing financial queries for every historical
Activity. Recipients already attempted today skip queue construction. Regression
checks reproduced additional queries from nonpending history (20 to 30) and the
unnecessary repeated scan before the fix; both now pass. SQL-count assertions
avoid timing assumptions and do not require a benchmark or production data.
Shared eligibility helpers still perform the necessary checks for actual pending
requests. The global lock and durable daily claim continue to protect consistency.

This supersedes the prior source hashes and eleven-test count for the current
candidate. Final follow-up verification is recorded below. No schema or deployment
configuration changed; rollout gates above still apply.

Static follow-up checks: scoped Ruff and format checks pass for all seven changed
Python files; `git diff --check` passes. `mypy --follow-imports=silent` passes for
`app/tasks/reviewer_summaries.py`,
`app/planning/notifications/reviewer_summary_items.py` and
`app/planning/finance/reviewer_eligibility.py`. Checking the changed approval
controller reports seven existing errors in untouched financial cancellation
loops; checking its exact `HEAD` baseline reproduces the same seven errors.
Independent standards review confirmed this comparison. This is a recorded
baseline limitation, not a claim that the controller or full project passes typing.

Final source SHA-256 identities: task
`64a6b2cc0dc9f2531c2654077030a9888703916c640c1e787f2e3ad4c4d0fb21`;
query `db6ca8e22157bffc11741e231776ed507affbb5ce061c83d51936bdf85ee5f18`;
shared exclusion `82adb02f509666dfddb8e3d0196890b5b96bdcdb6ed29ef397522adb52e2bdea`;
approval controller `3bec67b66d5c625d288a3e25ad4818429db08cb6ee042b9755fd2a61003fd7f9`.
Migration 0059 retains the hash above. Independent specification and standards
reviewers found no remaining finding in this follow-up candidate.

Final runtime verification (disposable PostgreSQL 14, synthetic mailbox):

- From `backend/`, `TEST_DATABASE_URL=<disposable URL> pytest tests/tasks tests/execution/test_expense_correction.py -q --tb=short --show-capture=no`: **23 passed, 2 failed in 227.05s**, no skips. All **15 summary tests passed**, including both-role exclusions, query growth, same-day skip, concurrency and the CLI/migration guard. Eight adjacent expense-correction cases passed.
- The two failures are the normal/legacy variants of `test_reviewed_itemized_correction_updates_current_spending_not_old_approval`, line 330. The test attempts a reversement without approval and receives `reversement_approval_required` (409 instead of its expected 201).
- Independently exported unchanged `HEAD` (`e522599d`) into `/tmp/sigre-summary-head-baseline` and ran `pytest tests/execution/test_expense_correction.py -k reviewed_itemized -q --tb=short --show-capture=no` there: **the same 2 failures**, 8 deselected, in 37.51s. These pre-existing test/workflow mismatches are outside this notification correction; the combined run is not reported as passing.
- Earlier combined execution was interrupted when the local test processes/database stopped; its final result was unavailable. A subsequent setup attempt failed with connection refused. The complete saved-output rerun above supersedes those incomplete attempts. No shared database was used.

The actionable review findings are resolved. The remaining baseline test/type
limitations and production rollout gates are explicitly retained; no commit or
deployment was performed.
