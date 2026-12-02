# Zero-XOF amounts and whole-number weights/progress

Status: implementation, focused verification and independent review complete.

## Outcome and boundaries

Allow an explicit planned amount of `0` XOF on Activities, Tasks and Subtasks,
including draft saving, submission, returned corrections and amendments. This
supersedes the current positive-planned-amount wording in business-rules.md.
A zero-budget Activity can still represent real work with dates and progress.

- Amounts remain exact integer XOF, from zero to the existing maximum. Blank or
  missing is not zero; retain the existing incomplete Activity draft allowance.
  A saved Task/Subtask still needs a name and an explicit amount.
- Draft child totals cannot exceed the parent. Submission requires exact
  Task-to-Activity and Subtask-to-Task totals, including when the parent is zero.
  A submitted Activity still needs at least one Task.
- Progress weights remain positive at submission and total 100%; zero cost does
  not mean zero work. Existing categories, dates, permissions and approvals apply.
- A reviewer's optional requested planning amount should also accept zero, so
  returning a plan for correction can request the newly valid budget. Missing
  remains no requested amount. Existing return eligibility stays unchanged.
- Actual spending already permits explicit zero. Preserve zero-spending review
  and closure, positive disbursement/virement amounts, and additional-funding
  approval for budget increases. Do not auto-complete or auto-close free work.
- No historical evidence rewrite, route change, visual redesign or general refactor.

### Whole-number weights and physical progress

The user extended this scope and confirmed the compatibility policy: preserve
stored decimal history; require whole numbers throughout an edited planning form
before saving, including unchanged weights; round
calculated progress only for display, never showing 100% before work is complete.

- All supplied Task and Subtask weights in a new or edited planning form must
  be whole percentages, even when a particular weight was not changed. Submission still
  requires each weight to be 1–100 and sibling weights to sum exactly to 100.
  Retain incomplete draft allowances. Do not make Activity progress editable:
  it is derived from Tasks; a Task with Subtasks remains derived from its children.
- Manually entered physical progress is an integer from 0 to 100 inclusive.
  Replace the Subtask execution modal's completion checkbox with the existing
  numeric input component configured for integers, alongside actual expenditure.
  Keep financial confirmation checkboxes unchanged.
- Subtask progress becomes partial, e.g. 25%, rather than only 0/100. Exactly
  100 means physically complete; lower values mean incomplete. The server owns
  that rule and rejects inconsistent completion/progress submissions. Completion
  still requires the existing expenditure/settlement facts before financial
  submission or closure; entering 100 does not approve or close an Activity.
- Preserve weighted calculations at the existing integer basis-point precision,
  including its current aggregation rounding; no calculation-precision redesign.
  Example: equal-weight
  Subtasks at 25% and 50% yield 37.5%, displayed as 38%. Round half up for current
  physical-progress summaries, cap the display at 99% when any required work is
  incomplete, and use exact completion facts for all decisions. Never feed the
  rounded display back into calculation or storage. Financial execution rates
  and other unrelated percentage fields are outside this change.
- Keep historical decimal weights/progress and audit snapshots exact. Existing
  decimal values must remain visible when needed to explain a saved record;
  opening an editor alone never changes storage. Saving the planning form requires
  the user to manually adjust every supplied fractional weight, including
  unchanged values and weights below 1%, to a valid whole number. Validation must
  explain what needs adjustment; do not silently round on opening or saving.
  Retain incomplete draft allowances and exact 100% submission totals. Planning
  edits do not require changing existing execution progress. A separately edited
  execution progress value must be an integer and follows existing correction/
  audit rules. Historical revisions, approvals and audit events remain untouched.
- Retain the existing integer basis-point storage and exact calculation seams
  for Task weights/progress, so historical decimals do not require rewriting.
  Add nullable Subtask numeric progress in the same representation. For legacy
  rows without it, derive 100 from complete and 0 from incomplete without claiming
  those values were entered historically. Untouched history keeps its old shape.
- Legacy unweighted Tasks retain their established completion behavior; do not
  invent weights or silently convert their historical state.

## Findings from source review

| Layer | Current restriction | Required change |
| --- | --- | --- |
| Form | `frontend/src/pages/Planning/lib/activity-submission-validation.js` uses `positiveAmount`; `components/ActivityForm.jsx` uses it for save, submit, totals and remaining balance. | Accept explicit zero and retain parent-total checks even for zero parents; update feedback in `frontend/src/locales/fr/PlanningView.js`. |
| API | `backend/app/serializers/activity_planning.py` rejects zero for all three allocations; `activity_revision.py` does the same for requested planning amounts. | Accept canonical string `"0"` without accepting negatives, fractions or missing required values. |
| Domain | `backend/app/planning/core/service.py::xof` and `task_hierarchy.py::_amount` reject zero. | Align parsing and inspect zero-versus-missing handling in create/edit/submit/review and immutable snapshots. |
| Database | `backend/app/planning/core/models.py` has positive-only checks for Activity, Operation (Task), Subtask and optional decision requested amount. | Add an Alembic migration changing these planning checks to nonnegative; retain financial-request checks. |
| Schema verification | `backend/app/controllers/authentication.py` verifies schema/constraint provenance and explicitly requires migration head `0042_zero_spending_closure`. | Update the required migration head and any changed required-constraint names with the migration; keep accepted definitions aligned without loosening tamper detection. |
| Percentage input | `task_hierarchy.py::percentage` accepts two decimals and also reads historical snapshots; planning inputs and `ExecutionOperations.jsx` use decimal controls. | Separate validation of all weights submitted by planning edits and manual progress inputs from exact historical parsing. Reuse `ExactNumberInput` with integer scale and explicit range validation. |
| Subtask execution | `controllers/activity_execution.py` records only completion; Subtask lacks numeric progress, and `execution_facts` omits it. | Persist progress, derive completion, include progress in fresh responses/audits and retain legacy event compatibility. |
| Derived projections | `planning/operations/execution.py`, `partner_portal/presentation.py` and `query/activity_fiche.py` calculate child progress from a Boolean. | Use the same effective numeric child-progress rule everywhere; update relevant serializers, history labels, UI and report rendering. |

## Implementation sequence — two bounded slices

Keep the original zero-amount work as Slice A and the percentage/progress behavior
as Slice B, so failures and migrations have clear owners. The user authorized
both slices together on 2026-12-02.

### Slice A — zero-XOF planned amounts

1. **Record the rule and establish focused failing coverage.** Update the relevant
   planning paragraphs in `docs/business-rules.md` with the outcome above. Extend
   existing planning hierarchy/API/form tests with an all-zero hierarchy and a
   mixed positive/zero hierarchy. Keep blank, negative and total-mismatch cases.

2. **Align persistence and server validation.** Add a new migration without
   rewriting old revisions, update ORM checks, serializers and existing parsers,
   and inspect all callers before changing shared behavior. Preserve exact XOF
   limits, audit atomicity, immutable revisions and financial freezes. Verify
   clean and predecessor upgrades with disposable PostgreSQL and the schema
   guard. Update head-dependent migration tests, including
   `backend/tests/execution/test_zero_spending.py`'s empty round-trip and blocked
   downgrade scenarios, for each slice's new head while preserving their actual
   history/data protections. A downgrade must refuse if zero values cannot satisfy restored checks;
   it must never delete or transform valid zero-valued records.

3. **Align planning screens.** Update the existing amount validator, Task and
   Subtask editors, Activity save/submission checks, remaining-budget display and
   correction dialog as needed. Explicit `0` must survive saving and reloading;
   blank inputs must not silently become zero. Retain current layouts and controls.

4. **Verify the complete affected workflow.** Reuse existing tests to cover:
   - Creating, reloading, submitting and approving an all-zero hierarchy; mixed
     allocations; Task/Subtask totals exceeding a zero parent; missing values,
     negatives, invalid fractions, overflow and incomplete weights/dates.
   - Returned correction requesting zero and an amendment reducing an eligible
     budget to zero, while preserving approval history and finance restrictions.
   - Execution of zero-cost Tasks/Subtasks with normal weighted progress, explicit
     zero spending, the existing declaration/review chain and closure. Verify
     that a zero-to-positive budget increase retains the funding requirement.
   - Zero amounts in internal/Partner detail, Fiche and exports; zero-denominator
     metrics retain the existing non-calculable facts and display conventions.
   - Positive financial-request minimums and missing-versus-zero spending remain
     enforced. Broaden tests only if these checks reveal shared affected behavior.
   Run focused frontend/backend tests, relevant OpenAPI checks, lint/type checks,
   a production frontend build and one browser create/save/reload/submit journey.
   Record actual commands, results and the exact candidate; do not claim a full
   regression pass from focused checks.

5. **Document and independently review Slice A.** Update this plan, project status and
   standards-adoption notes where needed. A separate review-only agent inspects
   requirements, actual diff, surrounding code, migration and verification
   evidence. Resolve accepted findings and return the candidate to that reviewer
   before completion. Record Slice B as next; proceed only within implementation
   authorization supplied by the user.

### Slice B — integer inputs and partial Subtask progress

1. **Update contracts and focused tests.** Amend the two-decimal/binary-progress
   paragraphs in business rules. Specify historical reads versus planning-form
   save validation (including unchanged weights), separate execution edits,
   0–100 progress, positive submission weights, exact totals, derived parent
   progress and display-only rounding. Extend existing hierarchy, weighted
   execution and modal tests rather than building a new percentage framework.
2. **Persist and validate numeric Subtask progress.** Add a migration after
   Slice A and update the schema head/column/constraint verification. Preserve
   nullable legacy compatibility; enforce bounds and consistency between explicit
   numeric progress and completion. Update execution serializers, controller,
   change detection, correction reasons and atomic audit facts. A first positive
   partial-progress entry must start execution even with blank expenditure and
   observation; keep missing spending unknown and never fabricate a zero expense.
   Check stale revision, assignment, date and financial-freeze guards. During a funding pause,
   a permitted downward-spending correction must not also advance partial progress.
   Reject every fractional weight submitted in a planning save and fractional
   manually entered progress on the server, including unchanged submitted values.
   Preserve exact historical reads and execution progress outside the edited workflow.
   Preserve existing wire types where practical; integer-valued strings do not
   require a wholesale API number-type migration.
3. **Update calculations and consumers.** Use numeric child progress for Task and
   Activity aggregation, Partner projections and Fiche. Verify execution-history
   presentation and the authentication audit validator accept new progress facts
   while continuing to accept legitimate old events. Keep derived progress exact
   and completion independent from rounding. Reuse narrow existing helpers rather
   than copying aggregation logic. Preserve current PTA physical-rate semantics
   (closed Activities / approved Activities); do not substitute weighted progress.
4. **Update inputs and presentation.** Integer-only weight/progress controls and
   feedback, numeric Subtask progress in the execution modal and list, and current
   physical-progress summaries rounded as above. Review legacy decimal form
   initialization explicitly: `ExactNumberInput` at scale zero must not conceal
   or truncate an existing fractional value. Normalize representation without
   losing precision; show validation and require manual adjustment before saving.
   Update affected internal/Partner screens and generated
   progress summaries consistently, preserving exact historical evidence.
5. **Verify and independently review.** Cover saving/reloading Subtask 25%, then
   100%, a first progress-only entry with unknown spending, correction back below
   100 with a reason, and the resulting parent progress and completion/finance
   eligibility. Cover integer validation on direct API and
   UI, negative/out-of-range/fraction rejection, valid mixed/zero-cost hierarchies,
   exact legacy fractional reads; opening/cancelling without mutation; blocked
   planning saves with unchanged decimal weights (including below 1%); successful
   manual adjustment while preserving prior revisions and execution progress;
   integer-only execution edits; exact weight totals; 37.5→38
   display, and near-100 incomplete work remaining below 100 on screen. Verify
   Partner/Fiche/history agreement, funding-pause restrictions and old audit events.
   Use disposable PostgreSQL for migration, constraints and transaction checks;
   downgrade must refuse any loss of recorded partial progress or new audit facts.
   Run focused unit/API/contract checks, relevant lint/types/build and a browser
   Subtask update/reload journey. Record actual candidate-bound evidence and
   remaining gaps, update this plan/status/adoption notes, then obtain a separate
   review-only agent's approval after accepted findings are fixed. Stop here.

## Execution preparation and impact

Start implementation on a new branch from current `main`, preserving unrelated
local controller/test/document work. Deliver frontend, backend and migration
together; apply the migration explicitly before serving the updated backend.
The schema guard accepts a single head, so coordinate each migration and backend
restart in a maintenance window; old and new backends cannot both be assumed
compatible with the migrated schema. Recheck the actual head before implementation.
The principal risks are inconsistent validation across layers, treating zero as
missing, bypassing totals for zero parents, rejecting legacy decimals/events,
incorrect completion after rounding, and outdated schema verification.
Existing positive amounts and historical decimal records require no bulk conversion.
Editing a legacy plan can require manual weight adjustments before any planning
save, even for an otherwise unrelated title change; cancelling preserves it exactly.
All other existing rules remain unchanged except the explicitly scoped changes above.
New Subtask progress is a data/API behavior change, not just a modal substitution.
Implementation preserves the existing basis-point calculation precision and
accepts `.00` wire representations as semantically whole while rejecting true
fractions on edited planning writes. Focused final evidence, known pre-existing
suite failures and the independent implementation review are recorded below once
the candidate is finalized.

## Candidate verification — 2026-12-02

- Frontend: six focused files passed 89 tests, including zero allocations,
  integer validation, legacy fractional-value visibility, partial Subtask
  progress and display rounding. ESLint, Prettier and the production Vite/PWA
  build passed; the build retained its existing large-chunk warning.
- Backend static and pure checks: Ruff formatting/checking and mypy passed; 15
  hierarchy and Fiche-rendering tests passed.
- Disposable PostgreSQL 17: seven workflow tests passed across zero-cost
  creation/submission/approval, return/resubmission, all weighted-Task tests and
  Partner projection. The first migration round-trip assertion exposed
  PostgreSQL's normalized check-constraint spelling; after correcting that exact
  assertion, its focused rerun passed. One dependency deprecation warning remains.
- Playwright: the two required browser journeys passed. A zero-budget Activity
  retained its explicit zero through save, reload and submission; a Subtask's
  25% progress retained its numeric value through save and reload.
- Independent review found two concrete implementation issues: progress-only
  execution events were absent from the generated Activity Fiche chronology,
  and migration `0043` did not restore the predecessor's nullable requested-
  amount check exactly. Both are corrected with focused regression coverage.
  The reviewers also identified the missing browser evidence above. Both same
  reviewers independently rechecked and cleared the corrected candidate with no
  remaining concrete finding.
- An earlier broader selected PostgreSQL run completed with 46 passed and eight
  failed. Five adjacent failures exposed incomplete edit fixtures or head
  expectations affected by this contract; they were corrected, including both
  historical-overspending amendment variants, which now pass. Three unchanged
  failures submit no already-required positive disbursement amount or expect an
  older migration refusal to run before a newer preservation guard. A separate
  Fiche integration selection passed 22 tests and failed only on the unrelated
  older `Opérations et dépenses` wording assertion. These failed selections are
  not reported as passes or as a full regression run.

The final commands were:

```bash
cd frontend && npm run test:unit -- --run \
  src/components/shared/ExactNumberInput.test.jsx \
  src/pages/Planning/lib/activity-submission-validation.test.js \
  src/pages/Planning/pages/planning-activity-detail.test.jsx \
  src/pages/Execution/execution-realization.test.jsx \
  src/pages/PartnerPortal/partner-portal.test.jsx src/helpers/format.test.js
cd frontend && npm run lint -- --quiet && npm run format:check && npm run build
cd backend && .venv/bin/ruff format --check app migrations/versions/0043_zero_planned_amounts.py migrations/versions/0044_subtask_progress.py tests/planning/test_task_hierarchy.py tests/planning/test_planning.py tests/execution/test_weighted_tasks.py tests/execution/test_disbursement.py tests/execution/test_zero_spending.py tests/reports/test_activity_fiche_pdf.py
cd backend && .venv/bin/ruff check app migrations/versions/0043_zero_planned_amounts.py migrations/versions/0044_subtask_progress.py tests/planning/test_task_hierarchy.py tests/planning/test_planning.py tests/execution/test_weighted_tasks.py tests/execution/test_disbursement.py tests/execution/test_zero_spending.py tests/reports/test_activity_fiche_pdf.py
cd backend && .venv/bin/mypy app
cd backend && .venv/bin/pytest -q tests/planning/test_task_hierarchy.py tests/reports/test_activity_fiche_pdf.py
docker compose -p sigre-zero-progress-verify -f compose.rebuild.yaml run --rm --build backend sh -c 'export TEST_DATABASE_URL="$DATABASE_URL"; pytest -q tests/planning/test_planning.py::test_zero_cost_activity_can_be_created_submitted_and_approved tests/planning/test_planning.py::test_v06_v07_returns_allow_unchanged_resubmission_and_require_fresh_prevalidation tests/execution/test_weighted_tasks.py tests/execution/test_zero_spending.py::test_zero_spending_closure_migration_round_trip_when_empty tests/partner_portal/test_partner_portal.py::test_partner_identity_reads_only_its_approved_portfolio'
docker compose -p sigre-zero-progress-verify -f compose.rebuild.yaml run --rm --build backend sh -c 'export TEST_DATABASE_URL="$DATABASE_URL"; pytest -q tests/execution/test_zero_spending.py::test_zero_spending_closure_migration_round_trip_when_empty'
cd frontend && MJL_PLAYWRIGHT_PORT=4297 npm run test:e2e -- e2e/planning/planning-design.spec.js e2e/execution/activity-detail.spec.js --grep 'zero-budget Activity|partial Subtask progress'
```
