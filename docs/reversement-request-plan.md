# Demande de reversement — implementation plan

Status: review corrections implemented; the combined migration/schema guard now
passes on disposable PostgreSQL 17. Final focused regression results are recorded
below; earlier blocked attempts remain historical evidence, not passing runs.

## Outcome and terminology

Separate two facts in the existing Activity workflow:

- **Demande de reversement**: the Agent requests permission to return the remaining
  amount; Supervisor prevalidates, then a distinct eligible Validator approves.
- **Reversement effectué**: after approval, the Agent uses the existing declaration
  modal to record the external repayment date, optional note and optional evidence.
  SIGRE still does not move money.

Before this slice, the declaration was available without a separate repayment approval, once
completed work, approved décaissements and confirmed virements reconcile. The
required amount remains the approved Activity budget minus final spending, not a
new calculation based on cash transferred. Only the full positive balance is
returned, once per Activity, including when several partial payments exist.

## Confirmed decisions

1. **Closure:** Activity/Project closure need not wait
   for reversement. The responsible Agents can request approval
   and record repayment after closure; reviewers can still process that request.
   A closed Activity clearly shows the remaining repayment step.
2. **Existing records:** keep already recorded reversements as valid historical
   facts, with no invented or retrospective approval. An Activity
   awaiting its first repayment declaration follows the new request process.
3. **Date/note corrections:** keep the current reasoned correction of an already
   recorded repayment without another approval, because its
   approved amount cannot change. The new review approves repayment, not later
   administrative corrections to its date/note.

## Approved behavior

1. Once existing settlement prerequisites pass and the balance is positive, show
   **Demander un reversement**. The request modal shows the server-calculated,
   read-only amount, an optional observation and the existing optional supporting
   file pattern. Do not ask for an actual repayment date yet. No saved Draft.
2. Submission freezes the request amount and its Activity/revision/settlement
   basis. One active request per Activity; existing reviewer contribution and
   no-self-validation restrictions apply. Supervisor and Validator each see the
   exact amount, request facts and their normal approve/return actions.
3. While pending, show who must review next. Allow reasoned Agent cancellation
   before final approval. A return ends that request, preserves the reason and
   allows a fresh request through both review stages. Do not edit submitted facts.
4. After final approval show **Enregistrer le reversement** and reuse the current
   modal for date, note and optional proof. Require the exact approved amount and
   an unchanged financial basis server-side, including direct API calls. Approval
   alone never marks money returned. The recorded repayment
   cannot predate final approval (local business date) or the existing transfer
   prerequisite, and cannot be in the future.
5. After recording, show the actual repayment and its request/approval history.
   Preserve the existing reasoned date/note correction and attachment retry path,
   as confirmed in decision 3. No second repayment or amount adjustment.

No new partial-repayment, late-expense, banking, reopening, generic workflow or
retrospective approval mechanism. Zero balance never creates a repayment request.

## Implementation seams

- Extend the existing financial-request conventions with repayment request facts
  and review decisions. Link the declaration to its approved repayment request;
  distinguish this from today's `request_id`, which identifies a virement.
  Keep historical declarations readable without fabricating that new link.
- Preserve Activity-level locking/version checks, exact XOF, atomic audit and
  immutable approvals. Enforce uniqueness and valid declaration linkage in the
  database as well as the API. Migrate existing facts without rewriting them;
  update schema guards with the actual migration candidate.
- Use `planning/finance/reversement.py`, `controllers/activity_settlements.py`,
  settlement query/serializers/routes and the adjacent financial request modules
  as the existing boundaries. Add only the request/review/cancellation operations
  required by this flow; no broad financial refactor.
- Extend the server-owned execution/Finance next actions and review lists. Reuse
  the request UI patterns and `Execution/sections/settlement.jsx` declaration UI;
  pending, returned, approved and recorded steps must remain distinguishable.
  Preserve post-closure access for responsible Agents as confirmed in decision 1.
- Integrate request review with the current notification policy, audit vocabulary
  and Activity timeline. Coordinate with the concurrent notification work rather
  than introduce separate delivery rules. Internal fiche includes the chronology;
  Partner output remains sanitized and respects existing closed-finance visibility.
- Update business rules, applicable guides, adoption notes and project status
  after decisions/implementation. No new report layout or unrelated changes.

## Focused verification

- Happy path: settled Activity → request → both reviews → declaration. No direct
  declaration before approval; approval alone leaves repayment outstanding.
- Role/resource isolation, contributor exclusions, distinct reviewers, stale
  version and concurrent duplicate requests/declarations; audit failure rolls back.
- Return/cancel → fresh request, with old facts retained and visible next action.
- Multiple partial payments produce one Activity repayment; zero balance produces
  none. Preserve exact amount, date bounds and existing optional-proof retry.
- Cover pending/approved requests across closure under the chosen policy, existing
  legacy declarations and date/note corrections. Check migration/guard compatibility
  against the final candidate on disposable PostgreSQL.
- UI journey checks for Agent and both reviewers; notification and sanitized
  report projections reuse relevant existing coverage. Include long observations
  in the reused modal without a redesign.

## Progress and final gate

- Backend request/decision endpoints, persistence model and the Agent/reviewer UI
  are implemented. The existing declaration remains the second step and now
  requires an approved request; legacy declaration history remains readable.
- Reversement notifications now render their French request label, including a
  focused inbox regression test.
- The user confirmed all three choices above. Implementation is present in the
  worktree; this slice does not include a commit.
- Focused evidence: backend Ruff and import checks passed; the application
  imports with 39 routes; frontend ESLint passed; the reversement UI test file
  passed. A broader finance UI run has one unrelated existing zero-spending
  expectation mismatch (`Consulter` versus `Examiner`), and there is no generic
  frontend `test` script.
- Review fixes in this candidate persist reversement audit events, suppress
  duplicate requests after a legacy repayment, make submission availability
  Activity-wide across cursor pages, preserve post-closure Agent notifications,
  use the Porto-Novo business date for approval bounds, and make request rows
  read/review the selected request without inventing a settlement identifier.
- The independent review found and the implementation fixed basis freezing,
  legacy correction compatibility, reviewer/notification wiring, Partner
  isolation, declaration linkage, cursor pagination, readiness-aware actions and
  the reversement notification label. A final independent review also verified
  selected-request read-only rendering, role-gated recording and
  responsibility-aware notifications, with no remaining scoped findings.
- Full database integration coverage remains a verification gap: the new
  cancellation audit regression reaches migration `0058_reversement_requests`
  on disposable PostgreSQL 14, but fixture setup fails at the schema-manifest
  hash check (`eligibility_unverified`). The guard was not bypassed or
  recalculated while concurrent schema work remains. Request→review→declaration,
  stale-basis and post-closure runtime verification still needs completion.

## Findings correction — 2026-12-03

- Retracted the earlier closed-Activity calculation finding. Both
  `closure_blockers` and the database closure guard require confirmed virements
  to equal final spending (with corrected payable authority where applicable).
  Spending corrections after an actual transfer or closure are prohibited;
  confirmations freeze at closure. The bounded closed-status projection therefore
  uses the same amount. Added this invariant to its docstring; no new financial
  calculation or exception workflow is introduced.
- Cancellation now captures the actual `submitted` or `prevalidated` state in
  its atomic audit record. Added a parametrized API regression covering both
  stages; its assertions have not executed because of the setup blocker above.
- Removed the transfer dialog's state-resetting effect. Unedited Task dates
  derive from the execution data as it arrives; edited dates stay local. The
  existing action key resets each newly opened dialog. This removes the lint
  violations without wiping edits on a query refresh.
- Independent review also caught an execution-load retry gap: date fields now
  wait for execution facts, so completed Tasks cannot acquire editable dates
  before those facts arrive. Existing dialog tests were preserved; the transfer
  test now supplies the required target PTA and explicit Task dates.
- Commands: `cd frontend && npm run lint -- --quiet` passed; focused
  `npm run test:unit -- src/pages/Planning/pages/planning-workflow.test.jsx -t
  'a transfer request refreshes'` passed one test (ten excluded by selection).
  Backend Ruff passed for the cancellation controller, execution projection and
  reversement test file. The disposable-database command is
  `cd backend && TEST_DATABASE_URL=<isolated-test-url> .venv/bin/pytest -q
  tests/execution/test_reversement.py -k cancellation_audits --maxfail=1 --tb=short`;
  it fails during fixture setup, not at a cancellation assertion.
- Final component verification: `cd frontend && npm run test:unit --
  src/pages/Planning/components/ActivityWorkflowDialog.test.jsx
  --testTimeout=15000` passed all seven tests. Targeted ESLint for the dialog and
  its test file, and `git diff --check`, passed. A separate combined transfer-only
  run passed two tests (ten deselected) with the same timeout; an earlier default
  five-second workflow run timed out and is not counted as a pass. No full
  frontend or backend suite is claimed for this correction pass.
- Independent review found no remaining source findings after preservation of
  the six existing tests and correction of the new test's rerender boundary.
  The final seven-test run above was repeated successfully after that correction.
  The verification gate remains blocked on combined schema compatibility and
  backend workflow execution, not another business decision.

## Combined review corrections — 2026-12-03

- The migrated schema guard now accepts the actual combined 0058 schema without
  bypassing validation. Strict Activity output/audit fields include pluriannual
  information and pending transfer facts, with defaults for historical transfers.
  Financial audit targets remain the request identifier.
- The inherited transfer constraint now permits closure while preserving lineage.
  Reversement submission and both review stages pause during transfer; final
  transfer approval cancels pending requests while preserving approved requests.
- Migration 0058 freezes request facts and decisions, checks review consistency
  and declaration approval links, and refuses destructive downgrade. Reversement
  list projection batches decision and actor-name reads.
- French functional documentation and the role guide describe the current
  transfer, annual membership, repayment review and post-closure rules. Security
  guidance includes the approved post-closure request/review exception.
- Regression prevention uses existing PostgreSQL CI, not a new framework:
  exercise adjacent workflow handoffs, direct database integrity checks, fresh
  and predecessor upgrades with the eligibility guard enabled, and actual detail
  responses for old and new transfer snapshots. Freeze migration SQL before
  measuring the manifest and running final checks.

Candidate binding (SHA-256):

| Artifact | SHA-256 |
| --- | --- |
| 0055 migration | `b9339cedfd763748e39309e956fe1fb4b49acff8939b824f7708aae9228ab793` |
| 0056 migration | `ce821527697057e1c7cb5ad5283db7ee517a1ea7c4dd033fc0e53c068089459b` |
| 0057 migration | `327ed44ffece70440d2bfe5475d6a3f66e641b411358458177dd40030664e6f8` |
| 0058 migration | `ad9cbb42523b6dcb5b4918ff0d8b55fb0733e9ece20b0c281afa7ccac74981b1` |
| Authentication guard | `27de1c22ca628cd258e043eb77e334a103bae936bafce3e0fd0cf649fae8b06a` |

The measured PostgreSQL 17 schema manifest is
`e0ca4599f0fe00544f303c44c151ed2407d836a82cde6879bb97d9ef68fcf782`.
This evidence applies to the local candidate, not a production deployment.

Final focused commands/results (disposable `postgres:17-alpine`, isolated test
database URL supplied through `TEST_DATABASE_URL`):

- From `backend`, `.venv/bin/pytest -q tests/execution/test_reversement_requests.py
  tests/execution/test_reversement.py::test_approved_reversement_request_remains_usable_after_transfer
  tests/execution/test_reversement.py::test_request_cancellation_audits_actual_review_state
  tests/webapi/projects/test_reviewer_migration.py
  tests/webapi/projects/test_reviewer_settings.py --tb=short --show-capture=no`:
  **12 passed**, one dependency deprecation warning. Includes fresh migrations
  per test and an upgrade from 0055 with an existing inactive supervisor retained.
- From `frontend`, `npm run test:unit --
  src/pages/Execution/execution-reversement.test.jsx
  src/pages/Planning/components/ActivityWorkflowDialog.test.jsx --testTimeout=15000`:
  **11 passed** in two files.
- From `backend`, `.venv/bin/pytest -q tests/planning/test_transfers.py
  --tb=short --show-capture=no`: **57 passed**, one dependency deprecation
  warning. This final complete file run includes the historical missing-field
  detail response, corrected single-year fixtures and current downgrade refusal,
  plus authorization, concurrent mutations, annual history and rollback checks.
- Focused Ruff check/format and `git diff --check` passed. Separate specification
  and standards reviewers found no remaining scoped blocker after the historical
  transfer defaults and documentation corrections.

Earlier diagnostic runs stopped on schema/audit/response mismatches; one combined
run had **17 passed, 1 failed**, then a transfer-only attempt had **7 passed,
1 failed** because two old single-year scenarios inherited cross-year fixture
dates. These were corrected without weakening the missing-PTA rule. Those partial
runs are not full-suite passes. No full backend or frontend suite is claimed.

## Confirmed-virement read contract correction — 2026-12-04

Staging list and detail reads failed because the reversement projection emitted
`request_state` but the strict response serializer did not declare it. Declare
that field as nullable, limited to the active request states selected by the
projection: submitted, prevalidated and approved. Returned/cancelled requests
are excluded by the existing query. No migration, permission, financial rule or
frontend change is needed; strict extra-field rejection remains enabled.

Regression coverage uses the real list and detail HTTP endpoints after external
virement confirmation, then after reversement submission, prevalidation and
approval. It checks the exact remaining amount and that declaration is exposed
only after approval. The two cases failed before the fix with the same
`ResponseValidationError: extra_forbidden` as staging. They run in the existing
backend pytest/CI suite with disposable PostgreSQL, not staging records.

Final focused verification on disposable PostgreSQL 17, upgraded to 0058:
`cd backend && TEST_DATABASE_URL=<isolated-test-url> .venv/bin/pytest -q
tests/execution/test_reversement_requests.py
tests/webapi/activity_virements/test_contract.py --tb=short --show-capture=no`
passed **7 tests** (one existing Starlette/httpx deprecation warning). Ruff check,
Ruff format check on the two changed Python files, and `git diff --check` passed.
Independent source review found no scoped findings. No full suite is claimed.
Deployment and the subsequent staging recheck are outside this local correction.

Pre-commit review also ran the same seven tests against a clean worktree of
`main` at `e522599d` plus only this correction (including main's migration 0059):
**7 passed**, one existing deprecation warning, in 105.44 seconds. Scoped Ruff
check/format and diff checks passed; separate standards/specification reviewers
reported no findings. Concurrent uncommitted work was excluded from this run.
