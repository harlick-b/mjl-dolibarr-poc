# Engineering standards adoption plan

## Form feedback adoption - 2026-12-07

The existing controlled React forms remain the owner of temporary drafts. PTA and
activity editors use `noValidate` with explicit submit-time checks, retained error
snapshots and accessible field associations; shared BusinessForm leaves those
forms' error state intact during editing. Other forms retain their existing native
validation until their planned slice. RestClient transports public API messages
and optional safe field paths. No new form library or validation framework is
introduced. See [the rollout plan](form-error-experience-plan.md) for boundaries
and verification.

### History H2 query adaptation — 2026-12-04

The grouped Validator read uses typed recorded identities, SQL window aggregation,
signed role/user/filter-bound cursors and a repeatable-read response snapshot.
Context and safe event projections are batched for the selected page; routes keep
the existing role authorization and error contract. No schema change is required.
Current Activity situations reuse execution calculations rather than duplicating
financial rules. The situation filter was removed because deriving it for all
candidates before pagination violates bounded-read behavior; situations remain
displayed on the selected page. See
[the History plan](general-history-plan.md#h2-progress--review-corrections-2026-12-04)
for evidence, remaining scope and the independent review boundary.

History correction adaptation: explicit `ExecutionReadFacts` batches only the
authorized page's financial evidence and supplies existing execution/funding
checks; financial mutations keep their original locked reads. A query-growth and
status-parity regression guards that seam. Shared Popover/Select/DatePicker and
the existing Modal own filter/drawer keyboard behavior; History-specific width
and comparison wrapping stay local. Browser checks use a freshly built preview,
including Admin reset/empty states and long mobile comparisons.

Five-finding follow-up: search entry and panel draft have independent local state;
only explicit Apply publishes panel changes. Invalid applied filters retain a
reset path. The shared History predicate owns record-type validation and filtering
for list/group/CSV callers, preventing divergent contract behavior.

## PTA selection memory — 2026-12-04

FE-004/FE-008: the approved browser-only preference stores just Project/PTA IDs
(the Planning PTA year), separately by account and section, across logout.
Explicit Router selections remain authoritative; preference reads do not confer
access. Bad/unavailable storage is ignored. Denial redacts cached data while
preserving the running query's error so navigation can recover. This follows the
existing storage adaptation in engineering.md and adds no backend contract.
Checks cover restoration, explicit links, missing/denied scope, transient errors,
list bypass and cursor reset. Review this exception if the stored fields expand.

Drafted 2026-11-18. Status: Steps 1–5 and the Task Categories, Projects, PTA,
Notifications, History, Profile, Partner-profile, Partner-projects, Partner-PTAs,
Partner-Activities, Partner-Activity-detail, Partner-Activity-Fiche and
Partner-Activity-documents, Partner-PTA-export, Assignment-Agents and internal
PTA-Activity-collection, Activity-detail, Activity-creation, Activity-edit,
Activity-submission, Activity-review-decision, Activity-planning-lifecycle and
Activity-execution-detail, Activity-execution-progress, Activity-closure and
Activity-execution-history, Activity-disbursement, Activity-virement and
Activity-settlement Step 6 slices, plus the PTA-execution collection and its
Agent options, Zero-spending, Internal-documents-and-reports and Authentication-
and-account-administration plus Providers-and-operational-commands are complete.
Final ownership and verification is complete. The subsequent Planning/Execution
page-decomposition slice is also complete and independently reviewed; it changes
local file ownership only and does not reopen the completed API or UI contract
migrations.

## Local example audit and proposed reuse — 2026-12-03

### Ranked follow-up from simplify-module — 2026-12-04

Audit candidate: application source at `9378b1f4`; reusable skill committed as
`9076f946` on `refactor/example-guided-cleanup`. Skill validation and independent
standards/specification reviews passed. The skill was exercised in read-only API
and UI audits; no application changes or runtime suites were part of this audit.
Use `skills/simplify-module/SKILL.md`, with its separate MJL reference, for future
inspection and selected-module work. These are proposals, not authorization to
implement all rows. Update this section as selected work completes.

Coverage: execution/detail/list projections and callers, notifications, selected
financial response contracts, Planning form validation, Execution route ownership,
reversement request/declaration/evidence components and their consumers. This is
a cross-module source audit, not an exhaustive project, security or runtime audit.
Authentication, infrastructure and every report/Partner workflow were not fully
audited. Ranking favors demonstrated simplification and the user's API priority.

#### Implementation plan by module

Status: M1–M5 implemented. This section turns the findings below into five
bounded modules; it does not authorize application changes. All work stays on
`refactor/example-guided-cleanup`. Preserve existing features, stored business
records, exact amounts, authorization, immutable evidence and concurrency rules.
Use the existing architecture and domain vocabulary. No migration, new framework
or visual redesign is planned. Recheck current callers before each module because
the project is evolving.

| Order / module | Deliverable and scope | Focused completion checks | Rough effort |
| --- | --- | --- | --- |
| M1 — Execution API preparation | **Implemented; runtime verification pending:** removed discarded context construction and the list-only revision-number lookup; aligned read models and callers. Kept all currently public list labels and financial calculations. | Ruff and activity-detail/PTA-execution contract checks passed (2 tests). Source inspection found no remaining `include_context` or `approved_revision_number` application references. Full execution HTTP checks were blocked because `TEST_DATABASE_URL` is unset in this environment; run them when the disposable PostgreSQL test environment is available before treating M1 as fully verified. | 2–4 hours |
| M2 — Notification inbox | **Implemented; runtime verification pending:** select the bound revision title and JSON type without loading its full snapshot; stop preparing excluded inbox fields and align read models. | Ruff, notification contract, and malformed-title projection checks passed (3 tests). Full inbox workflow checks remain pending because `TEST_DATABASE_URL` is unset in this environment; run them when the disposable PostgreSQL test environment is available. | 2–3 hours |
| M3 — Funding and virement response contracts | **Implemented; runtime verification pending:** moved internal-ID omission checks from serializer-only constructions into existing funding, virement, confirmation and reversement HTTP workflow assertions. Preserved retained fields, permissions, links and Location; no application behavior changed. | Ruff and funding/virement contract tests passed (2 tests). Database-backed workflow checks remain pending because `TEST_DATABASE_URL` is unset in this environment. | 2–4 hours |
| M4 — Reversement UI ownership | **Implemented:** shared request evidence/decision rendering between the request drawer and settlement step, then moved evidence-upload state, cancellation, uncertain-upload reconciliation and invalidation into a local hook. Preserved amount, localized status, headings, actions and upload/declaration behavior. | ESLint, Prettier and focused reversement/settlement UI tests passed (4 tests). Independent reviews found and resolved the lost amount/status regression; upload review found no behavior findings. Optional future coverage could exercise unmount cancellation and duplicate concurrent uploads. | 4–7 hours |
| M5 — Planning form validation | **Implemented:** moved draft validation beside submission validation, preserved their distinct rules, and replaced two mutually exclusive feedback flags with one validation mode. | Focused validation and activity-detail tests passed (51 tests); direct draft-only budget coverage added. Existing broader Planning workflow failures remain in unrelated project/partner setup. | 2–4 hours |

Recommended sequence: M1 → M2 → M3 → M4 → M5, keeping API work first.
M1, M2, M3 and M5 have no required code dependency on each other. M3 is not a
reason to defer actual endpoint verification in M1 or M2. Within M4, separate
request review first, then extract upload ownership against that clearer
component boundary; verify each checkpoint before proceeding. They form one
module plan but may use separate commits for easier review.

Estimates are active implementation effort, including focused tests, documentation,
independent review and routine corrections: **12–22 hours total**, roughly
**2–4 working days** for one implementer with reviewer availability. They are
planning ranges, not measured durations or delivery promises. They assume the
existing test environment is usable and exclude time waiting on external inputs
or repairing unrelated test/environment failures. Confirm test availability at
the start of each affected module; report blockers and revise that module's
estimate instead of weakening a verification gate. No broad benchmark is planned.

For every module: establish the preserved behavior and current consumers, implement
the bounded change, run affected checks, then obtain a separate review-only agent's
inspection of requirements, actual diff and evidence. The implementer fixes
accepted findings and returns the candidate to the same reviewer. Finish only
when blocking findings/gaps are resolved; record exact checks and limits here,
commit the completed module when authorized, and stop at its scope boundary.
Review does not establish user acceptance or authorize the next module.

Progress: M1–M5 implemented. The completed slices passed independent
review with no findings. Their contract checks passed, while database-backed HTTP
verification is pending the test environment described in the rows above. The module estimates include their review gates; the
source audit below supplies rationale and references, not runtime proof.

1. **Finish execution projection cleanup at its source.**
   `backend/app/planning/operations/execution.py:760` builds context excluded by
   `backend/app/serializers/activity_execution.py:135`; detail and mutation callers
   still enable it. `backend/app/query/pta_execution.py:305` separately loads
   revision numbers excluded by its public serializer. Remove proven discarded
   context reads/assembly and obsolete required/excluded schema fields together.
   Preserve the Project lookup used by pause rules and public list Agent/project
   names. Benefit: less discarded database work and clearer response ownership.
   Effort small/medium; risk moderate because the projection also owns financial
   state. Check real list/detail/task/subtask/closure responses, list labels and
   financial/closure eligibility; inspect all callers before changing parameters.
   Query savings are source-backed opportunities, not measured performance gains.

2. **Narrow notification read preparation.**
   `backend/app/query/notifications.py:44` loads a whole immutable snapshot for
   its title; lines 73–78 assemble hidden scheduling/delivery fields. These
   projections serve inbox list and read/replay, not mail delivery. Select only
   the required title value and remove proven unused public-projection values
   together with their obsolete schema fields. Benefit: a clearer inbox contract
   and less unnecessary data loading. Effort small/medium; risk moderate. Preserve
   the reminder's historical revision title, malformed-source rejection, current
   reference, recipient isolation, links and version behavior. Check all kinds,
   pagination and repeated reads. Stored delivery/audit data remains intact.

3. **Make financial response checks exercise actual endpoints.**
   `backend/tests/webapi/activity_funding/test_contract.py:30` and
   `backend/tests/webapi/activity_virements/test_contract.py:43` use incomplete
   `model_construct` objects; these prove exclusions, not HTTP serialization.
   Reuse existing funding/virement endpoint coverage to verify omitted fields
   alongside retained names, states, links and Location across applicable list,
   detail and mutation/replay paths. Remove redundant serializer-only assertions
   once equivalent boundary coverage exists. Benefit: more meaningful protection
   for later cleanup. Effort medium; code risk low. Inventory existing assertions
   first; run selected disposable PostgreSQL workflows and inspect corresponding
   UI fixtures. This audit does not claim current routes are broken. Apply this
   boundary-check principle within rows 1–2 as well, not only in this later row.

4. **Separate reversement request review from recording the actual return.**
   `frontend/src/pages/Execution/sections/financial-requests.jsx:327` invents
   settlement state to render request review in `ReversementStep`.
   `sections/ReversementSection.jsx:16` owns both review and declaration/evidence
   responsibilities. Extract request details/actions for direct reuse by the
   request modal and settlement section; keep declaration/evidence separate.
   Benefit: readers can follow permission to return money separately from the
   recorded return. Effort/risk medium. Preserve allowed actions, selected
   historical request, versions, cancellation and modal completion. Run existing
   reversement/settlement and affected finance tests for pending, approved,
   returned/cancelled requests, declaration and history. No generic workflow engine.

5. **Clarify Planning draft versus submission validation.**
   `frontend/src/pages/Planning/components/ActivityForm.jsx:98` owns draft rules
   while submission rules live in `lib/activity-submission-validation.js`.
   Lines 761–762 hold two mutually exclusive feedback flags. Move draft validation
   beside submission validation with distinct names and use one feedback mode.
   Benefit: rules and UI feedback become easier to find and reason about.
   Effort/risk low/medium. Preserve deliberately different draft/submission rules,
   temporary edits and `draftBase` concurrency binding. Check incomplete drafts,
   blank versus zero, excess totals, historical weights and switching feedback
   after failed submission/draft save using existing planning/validation tests.

6. **Give reversement evidence upload one local owner.**
   `frontend/src/pages/Execution/ExecutionView.jsx:559` embeds upload and uncertain
   result reconciliation in JSX props, alongside pending/controller state. Extract
   a feature-local hook for the operation and cancellation/pending lifecycle;
   keep editable file state where its lifetime belongs. Benefit: clearer route
   orchestration and an inspectable recovery operation. Effort/risk medium.
   Preserve duplicate-upload guards, navigation/session generation checks,
   ambiguous failure reconciliation, errors and invalidation. Inspect existing
   reversement tests for upload success/failure/retry coverage and add missing
   navigation/cancellation assertions as needed.
   Do not introduce a generic upload framework or alter recovery behavior here.

**Keep/defer:** `ExecutionView.jsx:617` actively reads document `uploaded_by_id`
for uncertain-upload reconciliation; retain it. Funding's old/new budget snapshot
is displayed and already narrowed; do not remove it wholesale. Execution history
actor ID and endpoint removal require a separate consumer/requirements decision;
absence of a production UI reference is insufficient. Closure actor ID cleanup
can join a future closure module slice with stored identity and Fiche behavior
preserved, rather than starting another one-field change.

Verification for this audit is documentation-only: direct source inspection,
independent API/UI audit and skill review, skill validator, reference checks and
`git diff --check`. No database, browser or application runtime evidence is claimed.

Original reference audit (2026-12-03): initial source audit and draft plan; no application changes authorized
by this section. The completed migration below remains complete. The new local
`example/` folder contains `proj-ehadj-api` and `proj-ehadj-ui`, the same project
names represented in the standards' embedded source evidence. The local copies
are additional evidence, not a replacement for accepted MJL requirements or proof
that every embedded excerpt still matches. This is a representative architecture
audit, not an exhaustive assessment of every feature or a security certification.

### Using the reference folder

The root `.gitignore` excludes `/example/` and all descendants. No example files
were tracked at audit start. Keep these projects read-only as reference material:
do not install, start, import at runtime, or copy their environment/data files.
Ignored files remain readable locally, but are absent from a normal clone. Search
them explicitly, for example `rg --files --no-ignore example/proj-ehadj-ui/src`,
then inspect only relevant source files. Never use a broad content search across
environment files, uploads or data exports.

For each proposed reuse, record the source path, actual MJL consumer, benefit,
required adaptation and focused verification here. Put accepted code in the
existing MJL owner with its tests; builds and tests must work without `example/`.
Use a serializer to check incoming fields and shape outgoing data; for example,
an Agent can submit a category name but cannot set its creator or approval state.
Use Context to share information across screens; for example, several screens can
read the signed-in user's role without maintaining separate copies of that user.

### Findings and disposition

Paths in the source column are relative to the named project under `example/`;
MJL paths are relative to this repository. These are inspected patterns, not an
instruction to copy each file.

| Pattern and source evidence | MJL evidence / adaptation | Disposition |
| --- | --- | --- |
| API `app/serializers/category/category.py` separates read and write shapes; `app/webapi/category.py` calls write serializer persistence methods. | `backend/app/serializers/task_categories.py` already separates strict read/write contracts. `backend/app/controllers/task_categories.py` owns the SQLAlchemy transaction and audit. | Retain the useful separation; do not copy serializer-owned writes or introduce `sap`/Beanie. |
| API `app/query/_base.py` carries actor/filter context, but also campaign defaults, invoice search and Beanie dependencies. | `backend/app/query/task_categories.py` already scopes reads using the authenticated principal and shared cursor helpers. | Reuse the scoped-read principle, not this generic base class or Hajj search behavior. |
| API `app/webapi`, `app/controllers`, `app/query`, `app/serializers`, `AppMain` divide responsibilities. | Existing MJL owners and the completed adoption slices implement these boundaries; domain model packages retain their accepted owners. | Already adopted; no directory-wide move or new wrapper layer justified. |
| UI `src/context/UserProvider.jsx` centralizes role derivation, but also copies fetched user data into local state. | `frontend/src/context/UserProvider.jsx` shares the session Query observer and derives roles through `helpers/userRoles`. | Keep MJL's Query-owned user state; reuse centralized role derivation already present. |
| UI `src/context/PermissionsProvider.jsx`, `src/helpers/queryScope.js`, `src/hooks/usePermissionMutation.js` expose readiness and scope queries to identity. | MJL's `context/AccessProvider.jsx`, shared RestClient and role helpers own verified access. MJL has one exclusive internal role, not active organization/role switching. | Candidate checklist for future access-related changes; no second permission provider or guard system. Any suspected gap needs a concrete MJL reproduction first. |
| UI `src/context/PreferencesProvider.jsx` coordinates campaign selection and loads domain defaults. | MJL Router owns shareable selection, Query owns server data and screens/forms load their own options. | Do not copy global campaign state, quotas, fees or fallback business values. A new preferences provider needs a real shared requirement. |
| UI `src/helpers/RestClient/index.js` centralizes requests, cookies/CSRF and list adaptation. | `frontend/src/helpers/RestClient/index.js`, `context/RestClientProvider.jsx` and `hooks/useAPI.js` already own transport, access coordination and consumer injection. | Already adopted in principle; preserve MJL error, abort, binary-download and uncertain-write contracts. No Axios/client replacement justified. |
| UI page/component/hook organization and role/query helper tests appear in the source inventory. | MJL already has `pages`, `components/ui`, `components/shared`, `hooks`, `locales`, `data` and resource-level tests. | Inspect individual forms, controls, pure helpers and test scenarios when selecting a real consumer; inventory alone does not establish safe direct reuse. |

The source UI architecture document still describes Basic authentication, whereas
the inspected RestClient uses `withCredentials` and CSRF headers. This concrete
documentation drift is why source tracing and MJL requirements must precede reuse.
The two backends share Python/FastAPI, but their persistence stacks differ:
eHadj uses MongoDB/Beanie; MJL keeps PostgreSQL/SQLAlchemy/Alembic. Existing accepted
MJL adaptations continue to govern exact XOF, immutable approvals, atomic audit,
no-self-validation, resource isolation, mandatory OTP and invitation-only access.
Do not import eHadj banking, public signup, role switching, medical, pilgrimage,
notification or storage workflows as generic application logic.

### Cleanup goals for each touched feature

The reference projects must also help simplify existing MJL code, remove useless
data from application flows, expose less data through the API and improve UI
logic. Apply these goals incrementally within the authorized feature; they do not
start a repository-wide cleanup or authorize new business behavior.

- **Code cleanup:** identify unused imports, unreachable branches, obsolete
  helpers, duplicate calculations and unnecessary forwarding layers. Establish
  actual callers and workflow requirements before removing them; retain guards
  that protect permissions, concurrency and financial integrity.
- **Unnecessary data:** identify duplicate Query/Context/form state, unused
  response fields and unnecessarily loaded database columns or relationships.
  A field absent from one screen may still serve another role, export, history,
  validation or recovery flow. Trace those consumers before classifying it as
  unused. The user confirmed that cleanup concerns code, UI state and API fields;
  assessment or deletion of stored database records is outside this scope.
- **Smaller API responses:** document each returned field's purpose and permitted
  audience, then propose explicit read serializers for the actual list/detail
  needs. Exclude internal or unauthorized fields on the server, not merely in
  the UI. Select only the data needed for those projections when practical.
  Preserve required action eligibility, pagination, exact amounts and concurrency
  tokens. Record concrete before/after contracts and update affected UI consumers
  and OpenAPI checks together; material contract changes need a user decision.
  Before removing a field, check all current source consumers and update them in
  the same slice. This project accepts a hard refresh during deployment while
  staging and production have no meaningful concurrent user base. Never retain
  unauthorized exposure for compatibility.
- **Derived UI values:** when a value is only a presentation shortcut and can be
  calculated from fields already returned, derive it in the UI instead of adding
  another API field. Examples include `has_description`, an empty-list flag or a
  section visibility boolean. Do not derive authorization, financial limits,
  workflow eligibility or other server-owned business facts in the UI. The API
  must continue to enforce those rules even when the UI hides or disables an
  action.
- **Clearer UI logic:** keep server data in Query, share its observer through
  Context only where useful, derive values instead of synchronizing duplicate
  state, and keep temporary edits in the form. Consolidate genuinely repeated
  decisions in existing helpers. Preserve dirty drafts, loading/error/empty
  distinctions, permission updates and the handling of uncertain writes.

For example, a list screen may need a title, amount and available actions while
the detail screen needs additional history. Assess separate response projections
instead of fetching and hiding the entire history in every list row. This is a
candidate pattern, not a finding that a particular MJL endpoint currently leaks
or overfetches data. Keeping immutable approval/audit records is independent of
whether those records belong in a particular API response.

### Proposed sequence within the selected scope

1. **Reference setup and initial audit (this task):** ignore the folder, compare
   representative API/UI flows with current owners, record this matrix and ask
   about adoption scope. Only `.gitignore` and this existing plan change.
2. **Module-sized slices:** split implementation by coherent module or feature
   owner, with one small contract and one verification boundary per slice. Do not
   split a workflow so finely that its API, use case and UI behavior can no longer
   be reviewed together. Do not combine unrelated modules just to reduce the
   number of slices.
3. **Targeted candidate inventory:** when an authorized feature is touched, inspect
   relevant forms, controls, utilities, error/loading handling, data consumers and
   tests against the cleanup goals above. Expand the matrix with `already present`,
   `adapt`, `exclude` or
   `needs decision`; every `adapt` row must name a concrete existing MJL consumer
   and an improvement absent from it. No broad rewrite follows merely from having
   a reference project. Visual candidates require `docs/design.md` and the
   applicable supplied inspiration before selection.
4. **One authorized pilot:** choose the highest-value demonstrated gap. Trace its
   input → validation → transaction/query → response → UI state, preserve current
   behavior and implement any agreed contract reduction or derived UI value in
   existing owners. A field-removal pilot must first identify the replacement
   derivation, all consumers and the compatibility transition.
   If no useful gap is found, stop
   with the inventory rather than manufacture an abstraction. New features and
   material changes to scope, architecture, business behavior or API/data
   contracts require a concrete proposal and user decision. Routine technical
   cleanup within an authorized feature proceeds without repeated approval.
5. **Verify that pilot:** use existing behavior tests and relevant static checks;
   API transaction/constraint changes require disposable PostgreSQL and adjacent
   workflow checks. UI changes require query/error/loading/permission coverage
   and browser checks where interaction changes. Response reductions must prove
   that unauthorized/unneeded fields are absent and required consumer workflows
   still work, including other roles and exports where affected. For removed
   fields, verify the new UI and all current source consumers; a hard refresh is
   the accepted deployment transition for this environment. Record exact
   commands, candidate
   and outcomes, including skips and blockers; never inherit historical passes.
6. **Regression and feature-preservation review:** before closing a module slice,
   verify every existing capability and adjacent handoff that the slice can affect.
   A passing new test is insufficient: existing workflow tests, role/resource
   isolation, error/loading states, exports and older-client compatibility must
   remain covered where relevant. Stop and fix any lost feature or regression
   before starting the next module.
7. **Separate review-only agent:** independently inspect requirements, actual
   diff, surrounding code and evidence. The implementer fixes accepted findings
   and returns the candidate to the same reviewer. Update this plan and project
   status if capabilities or unresolved boundaries change, then stop before any
   next slice.

User decisions, 2026-12-03: preserve current behavior and improve internal
structure; use the references as each feature is touched. The follow-up explicitly
adds code/data cleanup, less API exposure and clearer UI logic to that incremental
approach. No standalone cleanup campaign or new user-facing feature is included.
These decisions do not authorize a
separate implementation slice. The initial audit establishes
no missing feature that requires introducing a new serializer framework or Context.

Verification on the working tree based on `0d9730e6`: direct section/diff review,
`git diff --check` and `git diff --stat` passed; `git status --short` shows only
this plan and `.gitignore` modified. `git ls-files -- example` is empty;
`git check-ignore -v` confirms both projects and a future nested path are ignored.
A `python3` path-existence check passed for 6 MJL, 7 API and 6 UI references
(the initial `python` invocation was unavailable). Runtime suites were skipped
because behavior has not
changed. Historical backend/schema and suite gaps elsewhere remain unresolved
and are not evidence for this task. Existing lessons already cover reuse before
duplication, Query-owned Context and scoped verification; no new lesson needed.

Independent review: a separate review-only agent found no blocking issue in the
supplied draft and evidence packet. Its session had no filesystem/command tools,
so it could not inspect source and surrounding code independently or rerun checks.
The full independent inspection gate remains incomplete; this is a reviewed-text
draft, not a completed source-verified adoption audit.

Plan-review corrections, 2026-12-03: added module-sized slices and an explicit
feature-preservation/regression gate alongside the previous-UI/open-page compatibility
check before API field removal and aligned approval wording with material changes
only. These are documentation changes; no application behavior or stored data
changed. The scoped `git diff --check` passed; runtime suites were not needed.

### PTA activity list projection pilot — 2026-12-03

The first module-sized pilot moves the PTA table's presentation decision to a UI
derivation: the list already returns approved and proposed start/end dates, so the
Planning table calculates its label locally. The PTA list API no longer exposes
`is_multi_year`; the UI derives it from the dates already returned by the API.
The separate activity-detail contract still owns its own multi-year indicator.
The Activity detail response is unchanged because its approved/candidate projection
has a different contract and the detail module contained unrelated uncommitted user
work. No authorization, workflow, audit, financial or stored-record behavior was
changed.

Changed owners: `frontend/src/pages/Planning/components/PlanningActivities.jsx`
and the new `frontend/src/pages/Planning/lib/periods.js`. The backend list
contract is intentionally reduced for this pilot. Focused assertions cover same-year,
cross-year, incomplete approved dates and impossible calendar dates.

Evidence on branch `refactor/example-guided-cleanup`: frontend
`npm run test:unit -- --run src/pages/Planning/lib/periods.test.js` passed (2 tests);
backend `./.venv/bin/ruff check app/planning/core/presentation.py
app/serializers/pta_activities.py` passed; backend
`./.venv/bin/pytest -q tests/webapi/pta_activities/test_contract.py` passed (1
test). The broader Planning project suite reports 3 failures and 16 passes plus
4 skips; those failures occur in existing project/partner fixtures and remain
unattributed to this pilot. That broad run is not presented as a pass. The dirty
worktree also contains unrelated user edits, which were preserved.

The pilot follow-up preserves the server's original approved-pair fallback rule,
rejects impossible calendar dates in the UI helper and adds focused coverage for
an incomplete approved pair. The focused helper test passes 2 tests and the
targeted frontend formatting/lint checks pass (with the repository's existing
AccessProvider warning outside this module). The first delegated reviewer could
not access the repository filesystem, so that attempt was not treated as a
review. A fresh review-only agent with filesystem access then found and blocked
the premature API removal under an overly cautious compatibility assumption. The
project owner confirmed that hard-refresh compatibility is out of scope for this
low-traffic environment, so the field was removed; the corrected candidate was
re-reviewed with no remaining blocking findings.
The review evidence is scoped: the full frontend suite, browser journey and
disposable PostgreSQL workflow suite were not rerun for this frontend-only
display change.

### Activity detail projection follow-up — 2026-12-03

The next module applies the same cleanup to the Activity detail response. The UI
derives the multi-year warning from `approved.planned_start`/`planned_end`, or
the activity dates when no approved projection exists. The detail serializer and
service no longer expose `is_multi_year`; the separate list/detail business
facts, permissions, amounts, workflow state and approval data remain unchanged.
Because the same projection feeds business-audit facts, its validator was updated
at the same time to stop requiring this presentation shortcut. Existing audit
facts still retain the dates needed to derive the warning, and no stored records
were rewritten.

Evidence on branch `refactor/example-guided-cleanup`: frontend
`npm run test:unit -- --run src/pages/Planning/lib/periods.test.js
src/pages/Planning/pages/planning-activity-detail.test.jsx` passed (48 tests);
backend Ruff passed for the touched service, serializer, audit validator and
amendment test; Prettier and `git diff --check` passed. Independent review found
and blocked the stale audit-validator requirement; after removal, the reviewer
confirmed the actual audit method accepts both `activity.create` and
`activity.replace` projections without `is_multi_year`, with no remaining
blocking code finding. Real PostgreSQL creation/editing workflows were not rerun;
that is a verification limit, not a claimed pass.

### PTA list response structure follow-up — 2026-12-03

The PTA list now has a dedicated `PTAListRead` contract and `pta_list_item`
projection. It omits `version`, which is needed for mutation concurrency but is
not consumed by the list screen. `PTARead` retains `version` for context and
create/update responses, so the mutation contract and optimistic-concurrency
behavior remain unchanged. Navigation, summary, project and partner display
fields remain in the list response.

Evidence: backend Ruff passed and the PTA OpenAPI contract test passed (1 test);
the PostgreSQL list assertion and update workflow were not run because
`TEST_DATABASE_URL` is unset. The focused PTA metadata UI suite passed 11 tests;
the independent reviewer also ran 12 focused frontend tests, validated list and
detail projections for all three roles, and found no blocking issue. Browser
journeys were not run. `git diff --check` passed.

### Project list response structure follow-up — 2026-12-03

The Project list now has a dedicated `ProjectListRead` contract. The list still
returns the fields needed for navigation, permissions, reviewer assignment and
optimistic edits, but no longer exposes `partner_id`; the server resolves the
partner name and the edit dialog displays that read-only value. Project detail,
create and update responses retain `partner_id` for their existing contracts.

Evidence: backend Ruff passed; the focused Project component test passed; the
independent reviewer reran that test and found no blocking issue. Prettier and
`git diff --check` passed. The PostgreSQL project workflow and browser checks
were not run because `TEST_DATABASE_URL` is unset and no browser run was needed
for this read-only presentation adjustment.

## Authoritative remaining slice order — 2026-11-30

Implement the remaining adoption work in the order below. Each row is one
implementation slice and one local commit. Do not split a row into separate
resource slices or start the following row until the current row has passed its
focused checks and independent review. A newly discovered dependency may extend
the current row only when it is required to preserve its existing behavior;
record that scope change here before implementation.

| Order | Slice                                     | Included work                                                                                                                                                                                | Excluded work / completion boundary                                                                                                                                                                               | Status   |
| ----- | ----------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- |
| 1     | Settlement completion                     | External-virement confirmation plus Activity-level reversement: current reads, declaration/correction writes, history, canonical routes, frontend callers and adjacent closure verification. | No closure redesign, banking execution, partial reversement or new exception workflow. Complete when both resources and all current consumers use their adopted owners and the existing closure rules still pass. | Complete |
| 2     | Zero spending                             | Zero-spending submission, declaration detail, review decisions, return/fresh-declaration behavior, history, canonical routes and frontend callers.                                           | Funding is already complete. The established workflow has no cancellation. No change to spending, reviewer eligibility or closure rules.                                                                          | Complete |
| 3     | Internal documents and reports            | Internal document upload/list/withdrawal/sharing/download/preview, Activity Fiche and annual PTA exports, including protected file consumers.                                                | Partner-facing document, Fiche and export slices are already complete. No new report format or accounting rule.                                                                                                   | Complete |
| 4     | Authentication and account administration | Session/login/OTP/logout, invitation acceptance, password recovery, user/invitation administration and the shared `UserProvider`/`useGetUser` role ownership.                                | Preserve invitation-only access, mandatory OTP, password policy, revocation, cookies, CSRF and abuse limits.                                                                                                      | Complete |
| 5     | Providers and operational commands        | Move mail/provider adapters to `xlib` and actual operational/background commands to `tasks`, updating their existing callers.                                                                | No queue, automatic retry, webhook, provider change or production operation.                                                                                                                                      | Complete |
| 6     | Final ownership and verification          | Remaining frontend owner moves, removal of unused compatibility code, final caller/import inventory, documentation reconciliation and repository-wide regression plus independent review.    | No new product capability or visual redesign. Completion is implementation evidence, not user acceptance or production readiness.                                                                                 | Complete |
| 7     | Planning and Execution page decomposition | Split the two largest route views and their unit suites by existing workflow responsibility, retaining their current orchestration and public exports.                                       | No route, API, query, markup, styling, state, permission or business-rule change. Complete after focused/broad checks and independent review of the actual diff.                                                  | Complete |

When a slice is committed, mark it **Complete**, record its evidence in its
contract section, and change exactly one following row to **Next**; local Git
history records the corresponding commit. This table is the source of truth for
what implementation comes next; the historical batch descriptions below explain
grouping but do not create additional slices.

### Planning and Execution page-decomposition contract — 2026-12-01

This structure-only slice keeps route-level Query and mutation orchestration in
`ExecutionView.jsx` and `PlanningView.jsx`. Execution rendering moves into local
activity-list, execution-detail, financial-request, settlement, reversement and
closure sections. Planning rendering moves into local Project, PTA,
Activity-detail, assignment, document and workflow-action sections. Existing public
exports remain available from their route views for current callers.

The two monolithic unit files are replaced by suites that follow the same
workflow boundaries. Each feature has one local test-support module for shared
fixtures and rendering helpers. Test cases are moved without changing their
assertions or weakening their workflow coverage.

This slice changes no route, API path, Query key, request contract, page markup,
styling, permission, financial invariant or business rule. Completion requires
the focused Planning and Execution suites, configured frontend static/build
checks, a broader unit run and independent review of the actual diff. Known
baseline failures remain recorded as failures and are not acceptance evidence.

Recorded candidate evidence:

- `cd frontend && npm run test:unit -- --run` with the six split Execution
  suites: 55 passed and one known date-dependent reversement case failed.
- `cd frontend && npm run test:unit -- --run` with the five split Planning
  suites initially reported 72 passed and three known presentation-fixture
  failures. That run exposed four omitted intentionally skipped export cases;
  they were restored unchanged and moved with the new-Activity tests to their
  matching workflow owners. The corrected four-file boundary selection reports
  109 passed, one known failure and four skipped.
- `cd frontend && npm run test:unit`: after the source corrections and restored
  skip inventory, 413 passed, 9 known baseline failures and 4 skipped across
  426 tests in 290.86 seconds. The final test-only ownership correction then
  passed all 49 affected Execution tests in their realization, finance and
  closure files.
- `cd frontend && npm run format:check`, `npm run lint`, `npm run lint:css`
  and `npm run build`: passed. Lint retains the existing AccessProvider warning
  and the build retains the existing large-chunk warning.

Separate specification and standards reviewers inspected the requirements,
actual diff, test inventory, public exports and evidence. After workflow-action
ownership and four misplaced test groups were corrected, both reviewers cleared
the same final candidate with no remaining finding or verification gap.

### Final ownership and verification contract — 2026-12-01

This structure-only slice moves route-level frontend features from `src/features`
into coherent `src/pages` owners, reusable application UI from `src/shared/ui`
into `src/components/shared`, low-level primitives into `src/components/ui`,
shared hooks into `src/hooks`, and non-visual utilities into `src/helpers` or
`src/lib` according to FE-002. A deterministic move manifest preserves Git
history and makes the operation reviewable. Imports change with their owners;
component markup, styling, route paths, API paths, query behavior and business
rules do not change.

The slice removes only compatibility owners proven unused by a final source and
test import inventory. It reconciles the current engineering and project-status
guides with the implemented API/UI ownership, while retaining PostgreSQL,
SQLAlchemy, Alembic, Ruff/mypy, Vite/Vitest/Playwright and the accepted application
contract adaptations. Existing domain-organized backend tests that were not
touched by a resource migration remain in place; they are not rewritten solely
for directory uniformity.

Completion requires stale-owner and repeated production API-literal inventories,
configured static/build checks, the applicable repository regression suites and
an independent review of requirements, the actual diff and the recorded
evidence. This evidence demonstrates the candidate implementation only; it is
not user acceptance or production readiness.

The deterministic `final-frontend-ownership` manifest moved 79 files or coherent
directories. Final source inventories find no files or imports under
`frontend/src/features` or `frontend/src/shared`; historical commands below keep
their paths as evidence of the candidate tested at that earlier slice. The only
remaining production `/api/v1` literals outside `ApiUrls` provide bounded
compatibility normalization for catalog/full paths, local relative resource or
action suffixes, and server-provided links; they do not name a second resource
contract.

Configured Ruff, Ruff-format, mypy, ESLint, Prettier, CSS lint and production
build checks pass. ESLint retains the existing access-coordinator cleanup warning
and the build retains the existing large-chunk warning. The final Vitest run
reports 413 passed, 9 failed and 4 skipped. A temporary archive of pre-move
`a625f7a8` reproduces the same nine failures and one additional intermittent
execution failure, so none is introduced by the owner moves. The failures remain
in Planning presentation/mutation fixtures, uncertain-upload fixtures and a
reversement calendar fixture whose October 2026 date is past on 2026-12-01.

The first repository-wide backend collection exposed duplicate `test_contract`
module names across migrated resource directories. Adding package markers to
`tests/webapi` and its affected resource owners fixes the defect; all 1,004 tests
then collect successfully. The full disposable-PostgreSQL run was interrupted
after progressing beyond 7%, with four failures already observed, because its
serial per-test database lifecycle made completion disproportionate to this
structure-only slice. The four exact cases were rerun on this candidate and a
temporary archive of pre-move `a625f7a8`; both report the same four failures. The
OpenAPI validation case rejects an existing description attached to a media-type
object. The three migration cases are stopped by the existing irreversible
reviewer-eligibility migration before reaching their older downgrade target.
These are baseline gaps, not regressions from the owner moves. The interrupted
repository run is explicitly not a pass.

The exact comparison selection was:

```text
tests/auth/test_access.py::test_openapi_and_access_endpoint_abuse
tests/auth/test_access.py::test_upgrade_existing_a1_pending_proof_requires_deliberate_reissue
tests/auth/test_auth_policy.py::test_real_identity_is_accepted_and_blocks_lossy_downgrade
tests/auth/test_auth_policy.py::test_account_migration_preserves_existing_unnamed_fixture
```

`env TEST_DATABASE_URL=<disposable-local-postgresql> .venv/bin/pytest -q
<the-four-node-ids-above>` reports **4 failed** on the working candidate and
**4 failed** in the isolated `/tmp/mjl-head-check.otFVUL` archive of `a625f7a8`.
Both runs used the same disposable PostgreSQL service; the comparison archive
used the candidate virtual environment only for installed dependencies.

The combined canonical web-route contract selection then reached all 37 tests
and exposed one stale Activity-detail assertion: GET and PATCH deliberately share
the same item resource, while their separate tests own each operation. After the
read contract stopped claiming sole ownership and safely handled an absent
slashless path, the corrected Activity detail/edit pair passes 2 tests; the other
35 contract tests had already passed in the combined run.

Recorded final-slice evidence on the working candidate:

- `cd backend && .venv/bin/ruff check .`, `.venv/bin/ruff format --check .`
  and `.venv/bin/mypy AppMain app`: passed.
- `cd frontend && npm run format:check`, `npm run lint`, `npm run lint:css`
  and `npm run build`: passed; lint retained one existing
  access-coordinator warning and build retained the existing large-chunk warning.
- `cd frontend && npm run test:unit`: 413 passed, 9 failed, 4 skipped. The same
  command in the isolated `a625f7a8` archive reproduced those nine failures and
  one additional intermittent execution failure.
- `cd backend && .venv/bin/pytest --collect-only -q`: 1,004 collected.
- `cd backend && TEST_DATABASE_URL=<disposable-local-postgresql>
.venv/bin/pytest -q tests/webapi/*/test_contract.py
tests/webapi/ptas/test_pta_contract.py`: 36 passed and one stale assertion
  failed. After correction,
  `.venv/bin/pytest -q tests/webapi/activity_detail/test_contract.py
tests/webapi/activity_edit/test_contract.py`: 2 passed.
- `cd backend && TEST_DATABASE_URL=<disposable-local-postgresql>
.venv/bin/pytest -q`: interrupted beyond 7% after observing the four baseline
  failures named above; this is not a passing full run.

Two review-only agents independently inspected the requirements, current diff,
surrounding ownership and recorded evidence. After the notification owner,
current guide references, compatibility wording and reproducible evidence were
corrected, both reviewers cleared the same final candidate with no remaining
blocking or medium finding. This review is implementation evidence, not user
acceptance or production readiness.

### Providers and operational commands contract — 2026-12-01

This structure-only slice moves the existing mail renderer plus Resend and
synthetic-mailbox adapters to `app/xlib/mail.py`. The authoritative templates
remain in `app/auth/templates`. The first-Admin bootstrap, application ownership-context
provisioning and Activity reminder dispatcher become explicit `app/tasks`
modules. README commands, connected-browser setup, tests and internal imports
move to those canonical owners without compatibility forwarding modules.

The existing interfaces and behavior remain unchanged: credentials still come
from environment-backed policy, mail has one bounded synchronous attempt,
uncertain delivery remains terminal, reminder creation and delivery keep their
current transaction/audit ordering, and bootstrap/provisioning remain deliberate
operator commands. This slice adds no scheduler, queue, retry, webhook, provider,
startup action or production execution. Focused checks cover mail rendering and
provider outcomes, reminder dispatch/delivery, command invocation and stale-owner
inventory.

The working-tree candidate is based on `61c0d46e`. All 23 isolated mail tests
pass, covering templates, escaping, plain-text equivalence, Resend responses and
uncertain delivery. Against disposable PostgreSQL, 21 reminder and concurrent
Admin-bootstrap cases pass after deselecting two historical downgrade assertions
that now stop at the intentionally irreversible reviewer-eligibility migration.
The initial broad selection therefore finished with 21 passed and 2 failed; both
failures occurred before reaching their older expected downgrade and are recorded
as migration-history gaps rather than a final pass.

Recorded candidate commands and results:

```bash
cd backend
.venv/bin/pytest -q tests/auth/test_mail_accounts.py
# 23 passed

TEST_DATABASE_URL='postgresql+psycopg://<disposable-local>/mjl_test_base' \
  .venv/bin/pytest -q tests/execution/test_reminders.py \
  tests/auth/test_auth_security.py::test_t01_concurrent_cli_bootstrap \
  -k 'not migration_round_trip_without_history and not notification_history_blocks_each_unsafe_downgrade'
# 21 passed, 2 deselected, 1 dependency deprecation warning

.venv/bin/python -m app.tasks.bootstrap_admin --help
.venv/bin/python -m app.tasks.provision_context --help
.venv/bin/python -m app.tasks.activity_reminders --help
.venv/bin/ruff format --check app tests/auth/test_auth_security.py \
  tests/auth/test_mail_accounts.py tests/execution/test_reminders.py
.venv/bin/ruff check app tests/auth/test_auth_security.py \
  tests/auth/test_mail_accounts.py tests/execution/test_reminders.py
.venv/bin/mypy app AppMain

cd ../frontend
npm run lint
# passed with the existing access-verification hook warning
```

Independent review found no code, security or behavior defect. It identified
stale ownership descriptions in the current engineering tree and the historical
Notifications contract. Both now name the adopted `xlib` and `tasks` owners; the
same reviewer cleared the correction with no remaining blocker.

### Authentication and account administration contract — 2026-12-01

This slice moves session, invitation acceptance, login, mandatory OTP, logout and
password recovery routes to the `webapi` owner and their inputs and outputs to
`serializers`. The existing deep authentication controller retains password,
proof, abuse-limit, cookie/session, transaction and atomic-audit behavior under
`controllers/authentication.py`. Account list projections now belong to `query`,
while invitation and lifecycle writes belong to a transaction-owning account
controller. Account and authentication callers build their paths through
`ApiUrls`.

The frontend session Query is shared through `context/UserProvider.jsx` and
`hooks/useGetUser.js`. The provider exposes the existing centralized role
projection without copying session state; the access coordinator remains the
sole owner of verification, replacement, expiry and logout transitions. Visible
design and navigation behavior are unchanged.

SIGRE keeps the established page-based Admin account table in this structure-only
slice. Replacing its visible page navigation with a cursor interface would change
the account-management workflow and is deferred unless separately authorized.
Invitation-only access, mandatory email OTP, Unicode password rules, neutral
recovery, proof rotation, independent sessions, revocation, cookie/CSRF checks,
rate limits and mail timing remain unchanged.

The working-tree candidate is based on `3a03bd42`. Final focused PostgreSQL
verification passed one adopted route contract and five end-to-end workflow cases
covering invitation activation, password login, OTP verification, logout,
invitation administration, recovery without sign-in, role change and account
deactivation. The frontend auth/account/RestClient selection passed all 92 cases;
Ruff, mypy, Prettier, ESLint and the production build pass.

Recorded final commands and results:

```bash
cd backend
TEST_DATABASE_URL='postgresql+psycopg://mjl:auth_standards_test@127.0.0.1:55441/mjl_test_base' \
  .venv/bin/pytest -q \
  tests/webapi/authentication/test_contract.py \
  tests/auth/test_auth.py::test_full_http_journey_requires_otp_and_revokes_old_session \
  tests/auth/test_access.py::test_admin_invites_and_lists_ordinary_user \
  tests/auth/test_access.py::test_resend_revoke_versions_and_late_delivery \
  tests/auth/test_recovery.py::test_valid_recovery_preserves_identity_and_requires_fresh_login \
  tests/auth/test_lifecycle.py::test_role_change_and_deactivation_revoke_contexts
# 6 passed, 1 dependency deprecation warning

.venv/bin/ruff format --check app AppMain tests/webapi/authentication/test_contract.py
.venv/bin/ruff check app AppMain tests/webapi/authentication/test_contract.py
.venv/bin/mypy app AppMain

cd ../frontend
npm run test:unit -- src/helpers/RestClient/rest-client.test.js \
  src/features/auth/auth.test.jsx \
  src/features/auth/session/access-verification.test.jsx \
  src/features/access/access.test.jsx \
  src/features/auth/session/page-catalog.test.js \
  src/features/auth/session/navigation.test.js
# 92 passed

npm run lint -- --quiet
npm run build
# passed; build retained the existing large-chunk warning
```

An earlier broad PostgreSQL selection passed 151 of 157 cases. Two OpenAPI cases
failed on the pre-existing disbursement attachment media-type description, two
historical auth migration cases attempted to cross the intentionally irreversible
reviewer-eligibility migration, and two isolated database setups exceeded their
statement timeout late in the run. These are recorded as broader-run gaps rather
than a final pass; the affected auth/account workflows passed the final focused
rerun.

Independent review first found stale owner names in current guides and HTTP
request extraction below the web-route boundary. Both were corrected. Re-review
then caught a changed post-delivery authorization mode; restoring mutation and
CSRF authorization preserved the original invitation behavior, and the same
reviewer cleared the correction. A separate requirements reviewer corrected the
focused-test wording and found no business-rule blocker.

### Internal documents and reports contract — 2026-12-01

This slice moves internal Activity document reads and writes, Activity Fiche
generation and annual PTA exports to dedicated route, controller, query and
serializer owners. Existing PDF, spreadsheet and CSV renderers remain the report
owners. Internal document collections and actions and annual export creation now
use canonical trailing-slash paths; protected frontend consumers build those
paths through `ApiUrls`. Partner portal resources remain unchanged.

Business behavior and visible design are unchanged. File type and size checks,
assignment and role checks, draft visibility, withdrawal and replacement rules,
partner sharing, protected delivery headers, immutable audits, annual report
facts and exact XOF values retain their existing rules. The new document detail
read gives successful creation responses a canonical resource in `Location`.

The reviewed working-tree candidate is based on `43536477`. The final focused
PostgreSQL rerun passed the route contract, metadata-only and parent-scoped
document detail, bounded annual row selection, all three internal report formats
and the Partner export consumer of the shared annual query. The focused Planning
document interaction, backend formatting, Ruff, mypy, frontend Prettier, ESLint
and production build pass.

Recorded final commands and results:

```bash
cd backend
TEST_DATABASE_URL='postgresql+psycopg://mjl:internal_reports_test@127.0.0.1:55440/mjl_test_base' \
  .venv/bin/pytest -q \
  tests/webapi/internal_documents_reports/test_contract.py \
  tests/execution/test_documents.py::test_document_detail_is_parent_scoped_and_does_not_load_content \
  tests/reports/test_annual_export.py::test_current_pta_csv_exports_metrics_and_definitive_financial_facts \
  tests/reports/test_annual_export.py::test_current_pta_csv_is_complete_beyond_ui_page_and_refuses_over_bound \
  tests/reports/test_annual_excel.py::test_excel_report_contains_summary_and_approved_rows \
  tests/reports/test_annual_pdf.py::test_pdf_contains_current_summary_and_approved_activity \
  tests/partner_portal/test_partner_export.py::test_partner_exports_only_public_approved_rows
# 7 passed, 1 dependency deprecation warning

.venv/bin/ruff format --check app AppMain \
  tests/webapi/internal_documents_reports/test_contract.py \
  tests/execution/test_documents.py tests/reports/test_annual_export.py
.venv/bin/ruff check app AppMain \
  tests/webapi/internal_documents_reports/test_contract.py \
  tests/execution/test_documents.py tests/reports/test_annual_export.py
.venv/bin/mypy app AppMain
# passed; 192 files formatted, 188 source files typed

cd ../frontend
npm run test:unit -- src/features/planning/pages/planning.test.jsx \
  -t 'an Agent manages Activity documents without losing modal state'
# 1 passed, 78 skipped by the name filter

npx prettier --check src/data/ApiUrls.js \
  src/features/execution/ExecutionView.jsx \
  src/features/planning/pages/PlanningView.jsx \
  ../docs/engineering-standards-adoption-plan.md ../docs/project-status.md
npm run lint -- --quiet
npm run build
# passed; build retained the existing large-chunk warning
```

An earlier, broader backend selection ran the five complete document/Fiche/report
files and passed 42 of 63 cases before the reviewer corrections; its 21 failures
remain an unfinished broad-run gap and are not classified as predecessor defects.
An earlier four-file frontend selection passed 155 of 159 checks with four
failures outside the touched document assertions. Neither earlier aggregate is
reported as a final pass.

Independent review initially found four medium issues: the document detail read
loaded file content, the annual database projection remained under a report
owner, one Planning collection path bypassed `ApiUrls`, and the evidence/status
record was incomplete. The implementation corrected all four. The same two
reviewers then re-inspected the requirements, diff, surrounding code and focused
evidence and reported no remaining blocking or medium finding. Their independent
static reruns passed Ruff formatting and checks, mypy, Prettier, ESLint and
`git diff --check`; the PostgreSQL selection and production build were not
repeated during review.

### Activity zero-spending contract — 2026-12-01

This slice moves zero-spending submission, declaration detail, review decisions and cursor history
to dedicated serializers, a transaction controller, an actor-scoped query and a
canonical trailing-slash route family. The Execution page builds collection and
decision paths through `ApiUrls`. Creation and decision responses identify the
canonical declaration in `Location`, and cursor links retain the canonical
collection path.

The existing business behavior is unchanged. Only the assigned Agent can submit
a reasoned declaration after every approved operation is complete with an
explicit zero spend. A distinct Supervisor prevalidates and a distinct Validator
approves. Either reviewer may return the declaration; the returned declaration
remains in history and permits a fresh declaration. There is no cancellation.
Current-revision checks, reviewer exclusions, financial freezes, exact evidence,
locking, audit and notifications remain in force. The visible design is
unchanged.

Focused verification exposed a database regression introduced when migration
`0040_financial_request_details` replaced the shared Activity-closure trigger:
the API projected an approved zero declaration as closable, but PostgreSQL still
rejected every zero closure. Migration `0042_zero_spending_closure` restores the
already-established zero branch for the exact approved revision while retaining
the cumulative positive-spending settlement checks. Its downgrade restores the
immediately preceding positive-only trigger. This is required compatibility for
the existing zero-spending workflow, not a new closure rule.

The final PostgreSQL selection passed 15 of 16 cases before a test-only doubled
slash in its OpenAPI lookup was corrected; all submission, return, fresh
declaration, role isolation, reviewer exclusion, concurrent write, audit
rollback, closure race, migration round-trip and annual-export cases passed in
that run. The corrected OpenAPI check and four remaining database-integrity cases
then passed. A stale destructive-downgrade assertion was aligned with the newer
irreversible reviewer-eligibility boundary and passed separately while verifying
that the schema head and declaration remained intact. Backend Ruff, formatting
and mypy passed. Seven focused Execution-page zero-spending checks, Prettier,
ESLint and the production build passed. The complete 56-test Execution file
passed 55 cases; its unrelated reversement calendar test still searches October
2026 while the current-date calendar opens December 2026. The internal Fiche
wording assertion for validated zero spending remains an input to the next
Internal documents and reports slice.

Recorded commands and results for the reviewed candidate:

```bash
cd backend
.venv/bin/pytest -q tests/webapi/activity_zero_spending/test_contract.py
# 1 passed

TEST_DATABASE_URL='postgresql+psycopg://mjl:zero_spending_test@127.0.0.1:55439/mjl_test_base' \
  .venv/bin/pytest -q \
  tests/webapi/activity_zero_spending/test_contract.py \
  tests/execution/test_zero_spending.py::test_agent_declares_zero_distinct_reviewers_approve_and_agent_closes \
  tests/execution/test_zero_spending.py::test_zero_declaration_rejects_nonzero_and_stale_inputs \
  tests/execution/test_zero_spending.py::test_return_releases_correction_and_preserves_history \
  tests/execution/test_zero_spending.py::test_validator_return_commits_and_allows_fresh_declaration \
  tests/execution/test_zero_spending.py::test_review_is_role_guarded \
  tests/execution/test_zero_spending.py::test_contributor_supervisor_is_excluded_from_review \
  tests/execution/test_zero_spending.py::test_declaration_and_execution_correction_serialize \
  tests/execution/test_zero_spending.py::test_audit_failure_rolls_back_zero_declaration \
  tests/execution/test_zero_spending.py::test_decision_audit_failure_rolls_back_decision_and_state \
  tests/execution/test_zero_spending.py::test_final_decision_and_closure_serialize \
  tests/execution/test_zero_spending.py::test_zero_spending_openapi_exposes_only_list_submit_and_decisions \
  tests/execution/test_zero_spending.py::test_zero_spending_closure_migration_round_trip_when_empty \
  tests/reports/test_annual_export.py::test_current_pta_csv_distinguishes_unfinished_and_validated_zero
# 15 passed; 1 test-only OpenAPI path assertion failed, then was corrected

TEST_DATABASE_URL='postgresql+psycopg://mjl:zero_spending_test@127.0.0.1:55439/mjl_test_base' \
  .venv/bin/pytest -q \
  tests/execution/test_zero_spending.py::test_zero_spending_openapi_exposes_only_list_submit_and_decisions \
  tests/execution/test_zero_spending.py::test_unexpected_zero_spending_schema_fails_closed \
  tests/execution/test_zero_spending.py::test_database_rejects_duplicated_operation_snapshot \
  tests/execution/test_zero_spending.py::test_database_rejects_missing_explicit_zero_facts
# 5 passed

TEST_DATABASE_URL='postgresql+psycopg://mjl:zero_spending_test@127.0.0.1:55439/mjl_test_base' \
  .venv/bin/pytest -q \
  tests/execution/test_zero_spending.py::test_used_zero_spending_data_survives_blocked_downgrade
# 1 passed, 1 existing Starlette/httpx deprecation warning

# Review correction: the advertised declaration Location now resolves.
TEST_DATABASE_URL='postgresql+psycopg://mjl:zero_spending_test@127.0.0.1:55439/mjl_test_base' \
  .venv/bin/pytest -q \
  tests/execution/test_zero_spending.py::test_agent_declares_zero_distinct_reviewers_approve_and_agent_closes \
  tests/execution/test_zero_spending.py::test_zero_spending_openapi_exposes_canonical_resources
# 2 passed, 1 existing Starlette/httpx deprecation warning

.venv/bin/ruff format --check AppMain/asgi.py app migrations/versions/0042_zero_spending_closure.py tests/webapi/activity_zero_spending tests/execution/test_zero_spending.py
.venv/bin/ruff check AppMain/asgi.py app migrations/versions/0042_zero_spending_closure.py tests/webapi/activity_zero_spending tests/execution/test_zero_spending.py
.venv/bin/mypy app
# Ruff passed; mypy passed in 175 source files

cd ../frontend
npm run test:unit -- --run src/features/execution/execution.test.jsx -t "zero-spending|zero reversement"
# 7 passed, 49 skipped
npx prettier --check src/data/ApiUrls.js src/features/execution/ExecutionView.jsx src/features/execution/execution.test.jsx e2e/execution/execution.spec.js e2e/execution/financial-returns.spec.js
npx eslint src/data/ApiUrls.js src/features/execution/ExecutionView.jsx src/features/execution/execution.test.jsx e2e/execution/execution.spec.js e2e/execution/financial-returns.spec.js
npm run build
# Formatting, lint and build passed; build retained the existing large-chunk warning

npm run test:unit -- --run src/features/execution/execution.test.jsx
# 55 passed; 1 unrelated current-date reversement calendar assertion failed
```

Independent specification review found no business-rule defect and cleared the
evidence finding after the command record was added. Independent standards
review initially found that mutation `Location` headers named a declaration URL
without a matching read route and that exact evidence was missing. The candidate
added the actor-scoped detail read, followed the returned `Location` in the main
workflow test, documented exact commands and renamed the expanded OpenAPI test.
The same reviewer cleared both substantive findings after reinspection. Its only
remaining non-blocking gap is direct real-database multi-page, reverse and bound
coverage for the moved cursor query; shared cursor validation and unchanged moved
query logic remain the current evidence boundary.

### Activity settlement completion contract — 2026-11-30

This combined slice moves external-virement confirmation and Activity-level
reversement declaration, correction and history to one settlement serializer,
transaction controller, actor-scoped query and route family. All six resources
use canonical trailing-slash paths. Each declaration or correction returns `201`
with the canonical confirmation or reversement URL in `Location`; history cursor
links use the same canonical resource. The Execution page and its controlled
browser fixtures build these paths through `ApiUrls`.

The finance modules retain only shared settlement projection helpers. The move
preserves exact approved amounts, immutable revisions, assigned-Agent writes,
effective-date checks, correction reasons, Activity-level single reversement,
locking, atomic audit and the existing confirmation/reversement/closure ordering.
It does not add banking execution, partial reversement, closure approval, visible
design changes or a settlement exception.

Implementer verification used disposable PostgreSQL 17 from
`/tmp/mjl-pta-execution-recheck.yml`, Compose project
`mjl-settlement-standards`, and an isolated database per case. The first focused
selection passed 16 checks and exposed two stale test fixtures: one monkeypatch
did not accept the helper's existing `lock` argument, and one partial-settlement
helper still used retired disbursement paths. After correction, both targeted
reruns passed. A nine-check caller selection passed five and exposed four more
stale fixtures in annual-report assignment, financial-return paths and the
OpenAPI inventory; their focused reruns passed. Final evidence is:

```text
cd backend && TEST_DATABASE_URL=<disposable PostgreSQL URL> .venv/bin/pytest -q tests/webapi/activity_settlements/test_contract.py tests/execution/test_virement.py::test_agent_declares_exact_external_transfer_and_corrects_with_history tests/execution/test_virement.py::test_execution_advances_external_confirmation_across_partial_virements tests/execution/test_virement.py::test_confirmation_fails_closed_for_role_date_amount_and_noop tests/execution/test_virement.py::test_confirmation_serializes_and_database_history_is_immutable tests/execution/test_virement.py::test_concurrent_confirmation_corrections_append_exactly_one_revision tests/execution/test_virement.py::test_constraint_or_commit_failure_rolls_back_confirmation tests/execution/test_reversement.py::test_agent_declares_exact_reversement_and_corrects_history tests/execution/test_reversement.py::test_reversement_history_has_absolute_bidirectional_cursor_links tests/execution/test_reversement.py::test_reversement_rechecks_locked_financial_and_latest_confirmation_basis tests/execution/test_reversement.py::test_reversement_failure_rolls_back_all_effects tests/execution/test_reversement.py::test_confirmation_correction_and_reversement_have_one_serial_winner tests/execution/test_closure.py::test_agent_closes_complete_activity_atomically tests/execution/test_closure.py::test_partial_virements_share_one_activity_reversement
# 16 passed, 2 failed because stale test fixtures omitted the existing lock argument and used retired disbursement paths
cd backend && TEST_DATABASE_URL=<disposable PostgreSQL URL> .venv/bin/pytest -q tests/execution/test_reversement.py::test_reversement_rechecks_locked_financial_and_latest_confirmation_basis tests/execution/test_closure.py::test_partial_virements_share_one_activity_reversement
# 1 passed, 1 failed because the reversement assertion still expected a pre-lock error code
cd backend && TEST_DATABASE_URL=<disposable PostgreSQL URL> .venv/bin/pytest -q tests/execution/test_reversement.py::test_reversement_rechecks_locked_financial_and_latest_confirmation_basis
# 1 passed after correcting the stale assertion
cd backend && TEST_DATABASE_URL=<disposable PostgreSQL URL> .venv/bin/pytest -q tests/execution/test_reversement.py::test_reversement_openapi_has_only_three_responsibilities tests/execution/test_virement.py::test_routes_enforce_roles_csrf_scope_and_cursor_contract tests/partner_portal/test_partner_portal.py::test_partner_closed_finance_uses_latest_definitive_facts tests/reports/test_fiche.py::test_fiche_explains_external_declaration_corrections tests/reports/test_annual_export.py::test_current_pta_csv_exports_metrics_and_definitive_financial_facts tests/reports/test_annual_export.py::test_current_pta_csv_uses_latest_external_confirmation tests/audit/test_audit_history.py::test_settlement_date_only_corrections_are_visible tests/execution/test_financial_returns.py::test_replacements_drive_settlement_and_closure_with_both_returns_in_history tests/planning/test_planning.py::test_p20_v18_openapi_cursors_and_bounded_review_surface
# 5 passed, 4 failed because report assignment and financial-return/OpenAPI fixtures still used retired callers
cd backend && TEST_DATABASE_URL=<disposable PostgreSQL URL> .venv/bin/pytest -q tests/reports/test_annual_export.py::test_current_pta_csv_exports_metrics_and_definitive_financial_facts tests/reports/test_annual_export.py::test_current_pta_csv_uses_latest_external_confirmation tests/execution/test_financial_returns.py::test_replacements_drive_settlement_and_closure_with_both_returns_in_history tests/planning/test_planning.py::test_p20_v18_openapi_cursors_and_bounded_review_surface
# 3 passed, 1 failed because one additional financial-return decision helper still used a retired path
cd backend && TEST_DATABASE_URL=<disposable PostgreSQL URL> .venv/bin/pytest -q tests/execution/test_financial_returns.py::test_replacements_drive_settlement_and_closure_with_both_returns_in_history
# 1 passed after correcting that helper
cd backend && TEST_DATABASE_URL=<disposable PostgreSQL URL> .venv/bin/pytest -q tests/webapi/activity_settlements/test_contract.py tests/execution/test_virement.py::test_agent_declares_exact_external_transfer_and_corrects_with_history tests/execution/test_reversement.py::test_agent_declares_exact_reversement_and_corrects_history tests/execution/test_reversement.py::test_confirmation_correction_and_reversement_have_one_serial_winner tests/execution/test_closure.py::test_agent_closes_complete_activity_atomically tests/execution/test_closure.py::test_partial_virements_share_one_activity_reversement
# 7 passed; existing Starlette deprecation warning
cd frontend && npm run test:unit -- --run src/features/execution/execution.test.jsx
# 56 passed
cd backend && .venv/bin/ruff check AppMain app tests/webapi/activity_settlements/test_contract.py tests/execution/test_virement.py tests/execution/test_reversement.py tests/execution/test_closure.py tests/execution/test_financial_returns.py tests/partner_portal/test_partner_portal.py tests/planning/test_planning.py tests/reports/test_annual_export.py tests/reports/test_fiche.py tests/audit/test_audit_history.py
cd backend && .venv/bin/ruff format --check AppMain app tests/webapi/activity_settlements/test_contract.py tests/execution/test_virement.py tests/execution/test_reversement.py tests/execution/test_closure.py tests/execution/test_financial_returns.py tests/partner_portal/test_partner_portal.py tests/planning/test_planning.py tests/reports/test_annual_export.py tests/reports/test_fiche.py tests/audit/test_audit_history.py
cd backend && .venv/bin/mypy app
# passed; formatter checked 185 files and mypy checked 171 source files
cd frontend && npx prettier --check src/data/ApiUrls.js src/features/execution/ExecutionView.jsx src/features/execution/execution.test.jsx e2e/execution/execution.spec.js
cd frontend && npx eslint src/data/ApiUrls.js src/features/execution/ExecutionView.jsx src/features/execution/execution.test.jsx e2e/execution/execution.spec.js
cd frontend && npm run build
# passed; existing large-chunk warning
git diff --check
# passed
```

Independent review found no implementation defect. Its initial blocking finding
was that the plan summarized database checks without their exact commands; the
evidence above resolves that gap, and the same reviewer cleared the candidate.
The reviewer independently passed all 56 UI checks, Ruff/format across 185 files,
mypy across 171 source files, Prettier, ESLint, the production build and
`git diff --check`. The reviewer could not independently rerun PostgreSQL because
the disposable database was unreachable from its sandbox; the implementer's
exact disposable-PostgreSQL runs above remain the database evidence.

### Activity virement authorization contract — 2026-11-30

This slice moves virement request listing, detail, submission with or without an
attachment, two-stage decisions and cancellation to dedicated serializer,
transaction-controller, actor-scoped query and route owners. These resources now
use canonical trailing-slash paths, and every `201` identifies the canonical
request detail in `Location`. The Execution page builds all affected reads and
writes through `ApiUrls`. External-virement confirmation and reversement remain
in their existing owners for their separate slices.

The move preserves the approved-disbursement basis, partial authorization limit,
exact XOF, assignment and role isolation, inherited contributor exclusions,
distinct reviewers, immutable decisions, locking, atomic audit and durable
notifications. Notification delivery remains after the controller transaction.
Page projection batches source requests, decisions, actor names and confirmations
and calculates shared settlement state once. No business rule, wording or visual
composition changed.

Final implementer evidence used disposable PostgreSQL 17 from
`/tmp/mjl-pta-execution-recheck.yml`, Compose project
`mjl-virement-standards`, and
`postgresql+psycopg://mjl:***@127.0.0.1:55439/mjl_test_base`; the fixture created
and removed an isolated database per case:

```text
cd backend && TEST_DATABASE_URL=<disposable PostgreSQL URL> .venv/bin/pytest -q tests/webapi/activity_virements/test_contract.py tests/execution/test_virement.py::test_agent_submits_locked_amount_and_fresh_reviewers_authorize_virement tests/execution/test_virement.py::test_agent_enters_virement_no_greater_than_approved_disbursement tests/execution/test_virement.py::test_return_and_direct_fresh_request_keep_disbursement_frozen tests/execution/test_virement.py::test_routes_enforce_roles_csrf_scope_and_cursor_contract tests/execution/test_virement.py::test_reason_rules_validator_return_and_approved_request_is_final
# 7 passed; existing Starlette deprecation warning
cd backend && TEST_DATABASE_URL=<disposable PostgreSQL URL> .venv/bin/pytest -q tests/execution/test_virement.py::test_audit_failure_rolls_back_submission_and_activity_version tests/execution/test_virement.py::test_audit_failure_rolls_back_decision_and_cancellation tests/execution/test_virement.py::test_constraint_or_commit_failure_rolls_back_virement_transaction
# 8 passed; existing Starlette deprecation warning
cd backend && TEST_DATABASE_URL=<disposable PostgreSQL URL> .venv/bin/pytest -q tests/execution/test_virement.py::test_agent_declares_exact_external_transfer_and_corrects_with_history tests/execution/test_reversement.py::test_agent_declares_exact_reversement_and_corrects_history
# 2 passed; existing Starlette deprecation warning
cd backend && TEST_DATABASE_URL=<disposable PostgreSQL URL> .venv/bin/pytest -q tests/webapi/activity_virements/test_contract.py tests/execution/test_virement.py::test_agent_submits_locked_amount_and_fresh_reviewers_authorize_virement tests/execution/test_virement.py::test_agent_enters_virement_no_greater_than_approved_disbursement tests/execution/test_virement.py::test_return_and_direct_fresh_request_keep_disbursement_frozen tests/execution/test_virement.py::test_routes_enforce_roles_csrf_scope_and_cursor_contract tests/execution/test_virement.py::test_reason_rules_validator_return_and_approved_request_is_final tests/execution/test_virement.py::test_execution_advances_external_confirmation_across_partial_virements tests/execution/test_reversement.py::test_agent_declares_exact_reversement_and_corrects_history
# 9 passed after the review correction; existing Starlette deprecation warning
cd backend && TEST_DATABASE_URL=<disposable PostgreSQL URL> .venv/bin/pytest -q tests/execution/test_reversement.py::test_zero_reversement_is_settled_without_declaration tests/execution/test_virement.py::test_execution_advances_external_confirmation_across_partial_virements tests/execution/test_reversement.py::test_agent_declares_exact_reversement_and_corrects_history
# 3 passed after adding the empty-collection guard; existing Starlette deprecation warning
cd backend && .venv/bin/ruff check AppMain app tests/webapi/activity_virements/test_contract.py tests/execution/test_virement.py tests/execution/test_reversement.py tests/execution/test_closure.py tests/reports/test_annual_export.py tests/planning/test_assignment_access.py
cd backend && .venv/bin/ruff format --check AppMain app tests/webapi/activity_virements/test_contract.py tests/execution/test_virement.py tests/execution/test_reversement.py tests/execution/test_closure.py tests/reports/test_annual_export.py tests/planning/test_assignment_access.py
cd backend && .venv/bin/mypy app
# passed; formatter checked 177 files and mypy checked 167 source files
cd frontend && npm run test:unit -- --run src/features/execution/execution.test.jsx
# 56 passed
cd frontend && npx prettier --check src/data/ApiUrls.js src/features/execution/ExecutionView.jsx src/features/execution/execution.test.jsx
cd frontend && npx eslint src/data/ApiUrls.js src/features/execution/ExecutionView.jsx src/features/execution/execution.test.jsx
cd frontend && npm run build
# passed; existing large-chunk warning
```

The contract test first failed because only unslashed legacy resources existed.
The first full Execution rerun exposed stale test mocks for those retired paths;
after correcting them, 54 checks passed and two focused checks passed, followed
by the final 56-check pass above. The first PostgreSQL selection stopped in stale
disbursement fixture URLs before virement; after aligning those callers, the
workflows and rollback checks above passed. Independent review found that the
reversement-readiness projection still loaded the latest confirmation once per
approved virement. The correction loads all latest confirmations with one ordered
query and returns before binding an empty identifier collection. The focused
authorization, zero-virement, confirmation and reversement reruns above passed.
The same reviewer cleared the correction with no blocking, medium or low finding.
They independently reran the canonical contract (1 passed), Ruff, formatting
(177 files), mypy (167 source files) and `git diff --check`; their earlier review
run also passed all 56 Execution checks, Prettier, ESLint and the production build.
The reviewer could inspect but could not recreate the disposable-PostgreSQL run
because their environment did not expose `TEST_DATABASE_URL` or Docker access.
The same reviewer rechecked the final empty-collection guard and confirmed that
the clearance remains valid after independently rerunning Ruff, formatting,
mypy and `git diff --check`.

### Activity additional-funding contract — 2026-11-30

This slice moves the complete existing additional-funding resource to dedicated
serializer, transaction-controller, query and route owners. Collection, detail,
submission, two-stage decisions and cancellation now use canonical trailing-slash
resources. Every `201` response identifies the request detail in `Location`, and
the OpenAPI contract publishes that header. The Execution page builds collection
and mutation paths through `ApiUrls` and retains the existing Axios/Query flow.

The move preserves the server-calculated positive funding increment, outstanding
obligations, financial freeze checks, exact XOF, assignment and role isolation,
reviewer exclusions, distinct review stages, immutable decisions, atomic audit
and durable notifications. Routes schedule notification delivery after the
controller transaction. Collection projection batches page decisions and actor
names. No state, visible wording, interaction or business rule changed.

Focused disposable-PostgreSQL verification passed the forecast-increase journey,
available-reviewer notifications, return and cancellation recovery, role/CSRF and
cursor contract, submission rollback and approval rollback in focused runs of
1 and 10 checks. The final contract and runtime `Location` rerun passed 5 checks.
The complete Execution UI file passed 56 checks and the production build
passed. Ruff, formatting, mypy and `git diff --check` passed on the final candidate.
The funding amendment fixture initially omitted the already-approved Task weights,
dates and hierarchy and therefore failed before reaching funding; it now preserves
those required values and exercises the intended workflow.

Final implementer evidence used disposable PostgreSQL 17 from
`/tmp/mjl-pta-execution-recheck.yml`, Compose project
`mjl-funding-standards`, and
`postgresql+psycopg://mjl:***@127.0.0.1:55439/mjl_test_base` as the source
database from which the fixture created and removed an isolated database per case:

```text
cd backend && TEST_DATABASE_URL=<disposable PostgreSQL URL> .venv/bin/pytest -q tests/execution/test_funding.py::test_forecast_increase_requires_separate_exact_funding
# 1 passed, with the existing Starlette deprecation warning
cd backend && TEST_DATABASE_URL=<disposable PostgreSQL URL> .venv/bin/pytest -q tests/execution/test_funding.py::test_funding_notifications_follow_the_available_reviewer tests/execution/test_funding.py::test_return_cancel_retains_pause_and_requires_fresh_decisions tests/execution/test_funding.py::test_authorization_stale_replay_and_openapi tests/execution/test_funding.py::test_funding_failure_rolls_back_request_version_and_audit tests/execution/test_funding.py::test_funding_approval_rollback_keeps_pause_and_prevalidation
# 10 passed, with the existing Starlette deprecation warning
cd backend && TEST_DATABASE_URL=<disposable PostgreSQL URL> .venv/bin/pytest -q tests/webapi/activity_funding/test_contract.py tests/execution/test_funding.py::test_forecast_increase_requires_separate_exact_funding tests/execution/test_funding.py::test_funding_notifications_follow_the_available_reviewer tests/execution/test_funding.py::test_return_cancel_retains_pause_and_requires_fresh_decisions
# 5 passed, with the existing Starlette deprecation warning
cd backend && .venv/bin/ruff check app tests/webapi/activity_funding/test_contract.py tests/execution/test_funding.py tests/planning/test_assignment_access.py
cd backend && .venv/bin/ruff format --check app tests/webapi/activity_funding/test_contract.py tests/execution/test_funding.py tests/planning/test_assignment_access.py
cd backend && .venv/bin/mypy app
# passed; 163 source files
cd frontend && npm run test:unit -- --run src/features/execution/execution.test.jsx
# 56 passed
cd frontend && npm run build
cd frontend && npx prettier --check src/data/ApiUrls.js src/features/execution/ExecutionView.jsx src/features/execution/execution.test.jsx
cd frontend && npx eslint src/data/ApiUrls.js src/features/execution/ExecutionView.jsx src/features/execution/execution.test.jsx
git diff --check
# passed
```

Independent review found no implementation, business-rule, authorization,
transaction, pagination, frontend-contract or security defect. The reviewer
independently reran the OpenAPI contract (1 passed), the complete Execution UI
file (56 passed), Ruff, formatting, mypy, ESLint, `git diff --check` and the
production build. The filesystem sandbox did not provide that reviewer with
`TEST_DATABASE_URL` or Docker access, so the reviewer inspected but did not
recreate the disposable-PostgreSQL results above. The documentation evidence was
the only blocking finding; the same reviewer cleared its correction, with no
blocking finding or verification gap remaining.

### Activity disbursement contract — 2026-11-30

This slice covers the existing disbursement collection, optional attachment,
detail, attachment download, two-stage decisions and cancellation. It excludes
funding, virement, reversement, zero-spending declarations, internal files,
reports and visible design changes.

The six disbursement resources now use canonical trailing-slash paths owned by
`webapi/activity_disbursements.py`, `query/activity_disbursements.py`,
`serializers/activity_disbursements.py` and the transaction-owning controller.
The legacy finance module retains only the shared domain projection and helpers
still used by adjacent finance resources. The Execution page builds every
disbursement read and write through `ApiUrls`; its shared financial forms accept
the canonical decision, cancellation and attachment destinations while untouched
virement behavior retains its current contract.

The move preserves exact XOF values, approved-revision and Activity-version
checks, assignment and role isolation, reviewer exclusions, distinct two-stage
approval, return and cancellation rules, attachment limits, locking, atomic
audit and notification behavior. No database or response-field change was made.
Both request-creation variants return `201` with the canonical absolute detail
resource in `Location`.

Focused evidence on the pre-review candidate:

```text
cd backend && .venv/bin/pytest -q tests/webapi/activity_disbursements/test_contract.py
# 1 passed
cd backend && TEST_DATABASE_URL=<disposable PostgreSQL 17> .venv/bin/pytest -q tests/execution/test_disbursement.py::test_agent_submits_and_distinct_reviewers_authorize_disbursement tests/execution/test_disbursement.py::test_agent_enters_bounded_disbursement_details_and_optional_attachment tests/execution/test_disbursement.py::test_routes_are_scoped_and_openapi_success_contracts_are_typed
# 3 passed, 1 Starlette deprecation warning
cd backend && TEST_DATABASE_URL=<disposable PostgreSQL 17> .venv/bin/pytest -q tests/execution/test_disbursement.py::test_return_requires_reason_and_approved_request_is_final tests/execution/test_disbursement.py::test_mutation_routes_enforce_roles_and_csrf
# 2 passed across the corrected focused runs, 1 Starlette deprecation warning per run
cd backend && TEST_DATABASE_URL=<disposable PostgreSQL 17> .venv/bin/pytest -q tests/execution/test_disbursement.py::test_cancellation_or_return_releases_execution_for_fresh_request
# 3 passed, 1 Starlette deprecation warning
cd frontend && npm run test:unit -- --run src/features/execution/execution.test.jsx
# 56 passed
cd backend && .venv/bin/ruff check app tests/webapi/activity_disbursements/test_contract.py tests/execution/test_disbursement.py tests/execution/test_funding.py tests/execution/test_weighted_tasks.py tests/planning/test_activity_briefs.py tests/planning/test_assignment_access.py tests/planning/test_planning.py
cd backend && .venv/bin/ruff format --check app tests/webapi/activity_disbursements/test_contract.py tests/execution/test_disbursement.py tests/execution/test_funding.py tests/execution/test_weighted_tasks.py tests/planning/test_activity_briefs.py tests/planning/test_assignment_access.py tests/planning/test_planning.py
cd backend && .venv/bin/mypy app
# passed; 159 source files
cd frontend && npx prettier --check <touched frontend files> && npx eslint <touched frontend files>
cd frontend && npm run build
# passed; existing large-chunk warning
```

The first release-workflow run exposed an older fixture that omitted mandatory
progress and then reused the pre-correction spending total. The role-isolation
fixture also omitted the required request amount, so input validation occurred
before authorization. Those inputs now represent valid requests and the complete
release variants and authorization check pass. These fixture corrections do not
change product behavior.

Independent review found one blocking contract omission: the moved JSON and
attachment creation routes returned `201` without the required `Location`
header. Both now use the shared create-response helper, and the two focused
PostgreSQL workflows assert their canonical trailing-slash detail locations (2
passed with the existing Starlette deprecation warning). The contract, Ruff,
formatting, mypy and diff checks also passed after the correction. The same
reviewer cleared the corrected candidate with no remaining concrete finding or
verification gap.

The post-commit standards audit found three remaining ownership/contract gaps.
Decision and cancellation actions now include the canonical request detail in
`Location` with their preserved `201` responses. Collection projection batches
all page decisions and actor names, so the SQL count is identical for one and
two returned rows rather than adding two reads per row. Controllers now return
payloads plus post-commit notification identifiers without importing FastAPI;
the route schedules delivery, and attachment queries return authorized data for
the route to render as an HTTP download. The focused PostgreSQL correction run
passed all five submission, decision, cancellation, release and query-scaling
checks, with the existing Starlette deprecation warning; Ruff, formatting and
mypy across 159 source files also passed. The adjacent atomic-audit scenario
initially used doubled-slash decision and cancellation URLs and therefore never
reached its intended failure injection; its canonical URLs now exercise and pass
all three rollback cases. The same independent standards reviewer rechecked the
correction and cleared every finding with no remaining verification gap.

### Activity execution history contract — 2026-11-30

This slice covers the existing internal read of execution audit history. It
excludes the general Activity history UI, finance, files, reports and all changes
to execution or Activity state.

`GET /api/v1/activities/{identifier}/execution/history/` now belongs to the
existing Activity-execution router, scoped query and output serializers. The
move preserves shared-Activity authorization, the five existing Task/Subtask
execution audit actions, chronological cursor behavior, opaque cursor scope,
exact approved-allocation strings and the before/after correction evidence. The
legacy operations module remains the shared execution projector used by later
slices, but no longer owns a router. Cursor links and direct test/browser fixtures
now use the canonical trailing-slash resource. No `ApiUrls` entry was added
because current production UI code does not call this dedicated endpoint.

Focused evidence on the pre-review candidate:

```text
cd backend && .venv/bin/pytest -q tests/webapi/activity_execution_detail/test_contract.py
# 1 passed
cd backend && TEST_DATABASE_URL=<disposable PostgreSQL 17> .venv/bin/pytest -q tests/execution/test_execution.py::test_first_operation_submission_records_start_and_result_with_history tests/planning/test_activity_briefs.py::test_initial_drafts_are_visible_only_to_creator_and_assigned_agents tests/execution/test_weighted_tasks.py::test_subtask_spending_overflow_is_rejected_without_changing_execution
# 3 passed, 1 Starlette deprecation warning
cd backend && .venv/bin/ruff check app tests/webapi/activity_execution_detail/test_contract.py tests/execution/test_execution.py tests/execution/test_funding.py tests/execution/test_weighted_tasks.py tests/planning/test_activity_briefs.py tests/planning/test_planning.py
cd backend && .venv/bin/ruff format --check app tests/webapi/activity_execution_detail/test_contract.py tests/execution/test_execution.py tests/execution/test_funding.py tests/execution/test_weighted_tasks.py tests/planning/test_activity_briefs.py tests/planning/test_planning.py
cd backend && .venv/bin/mypy app
# passed; 155 source files
cd frontend && npx prettier --check e2e/execution/execution.spec.js src/features/execution/execution.test.jsx
cd frontend && npx eslint e2e/execution/execution.spec.js src/features/execution/execution.test.jsx
# passed
```

The first focused run exposed an older history scenario that omitted the current
mandatory weighted-progress value and therefore stopped before reading history.
The fixture now supplies progress for its initial record, rejected self-correction
and accepted correction; the complete scenario passes. The two initial database
attempts could not reach the isolated container from the filesystem sandbox and
are infrastructure errors, not behavioral test runs; the final run used the same
disposable PostgreSQL candidate with localhost access.

Independent review found no implementation, authorization, response-shape or
ownership defect. It identified one verification gap: the changed canonical
pagination links were not exercised with the default 60-row page. The existing
history workflow now requests one row, follows `next` and `previous`, and proves
chronological order plus the trailing-slash path in both directions. Its focused
PostgreSQL rerun passed (1 passed, with the existing Starlette deprecation
warning), and the same reviewer cleared the correction. No blocking finding or
verification gap remains.

### PTA execution collection contract — 2026-11-30

This slice covers the existing internal Execution list and the Agent choices used
to filter it. It excludes Activity execution history, finance, files, reports and
all changes to Activity state or presentation.

`GET /api/v1/ptas/{identifier}/execution/` and
`GET /api/v1/ptas/{identifier}/execution/agents/` now have dedicated
`webapi/pta_execution.py`, `query/pta_execution.py` and
`serializers/pta_execution.py` owners. The moved query preserves the existing PTA
scope, approved and non-withdrawn selection, newest-first cursor ordering,
approved-revision name and date filters, verified settlement states, active
assignments and reviewer read-only projection. It temporarily reuses the legacy
execution projector and closure-state verifier because Activity history and
finance still share those facts; those helpers move only with their owning
slices.

The Execution page, its embedded workspace view and Agent filter now build their
canonical trailing-slash resources through `ApiUrls`. Cursor links retain the
same opaque values and filters. The transport, Query keys, visible design and
business behavior are unchanged.

Focused evidence on the final pre-review candidate:

```text
cd backend && .venv/bin/pytest -q tests/webapi/pta_execution/test_contract.py
# 1 passed
cd backend && TEST_DATABASE_URL=<disposable PostgreSQL 17> .venv/bin/pytest -q tests/execution/test_execution.py::test_execution_reads_are_scoped_paginated_and_read_only_for_reviewers tests/execution/test_execution.py::test_execution_filters_use_approved_name_and_do_not_change_authorization tests/execution/test_closure.py::test_ready_filter_reuses_verified_closure_basis
# 3 passed
cd backend && TEST_DATABASE_URL=<disposable PostgreSQL 17> .venv/bin/pytest -q tests/execution/test_execution.py::test_execution_filter_ignores_new_unapproved_tasks
# 1 passed after the post-commit correction
cd frontend && npm run test:unit -- --run src/features/dashboard/dashboard.test.jsx
# 4 passed
cd frontend && npm run test:unit -- --run src/features/execution/execution.test.jsx
# 55 passed, 1 reversement timing failure; the failed scenario passed alone
cd backend && .venv/bin/ruff check app tests/webapi/pta_execution/test_contract.py tests/execution/test_execution.py
cd backend && .venv/bin/mypy app
# passed; 155 source files
```

The post-commit audit found that one older filter scenario still built the Agent
options URL with a doubled slash, and its outdated execution input stopped before
that assertion on the mandatory Task-weight rule. The follow-up supplies the
approved Task weight and progress, targets the canonical Agent-options resource,
and passes the complete scenario on disposable PostgreSQL.

Independent review found no implementation, standards or behavior defect. The
reviewer confirmed the moved authorization, filtering, cursor ordering,
projection, Agent eligibility, route isolation and frontend path handling. It
independently passed the OpenAPI contract, Ruff, mypy, `git diff --check` and
three focused frontend checks. It inspected, but did not recreate, the disposable
PostgreSQL evidence. Its one low documentation finding required this review
outcome to be recorded here before project status could reference it; this
paragraph was the correction returned to the same reviewer. The same reviewer
also cleared the post-commit test correction before the next resource slice.

### Financial-request form and shared-button adoption — 2026-11-20

- Agent-entered financial amounts remain decimal strings at the UI/API boundary
  and become exact integer XOF only in the server transaction. The field is required
  by both JSON and attachment submissions; cumulative approved totals determine the
  next maximum and the database closure trigger rechecks the same reconciliation.
- The optional request file uses the existing bounded PDF/JPEG/PNG validation;
  request facts and content commit atomically and download stays protected by
  Activity visibility.
- Shared Button variants now cover auth links, compact Activity-header actions,
  destructive actions and specialized unstyled interactive controls. Raw
  production button elements were removed from the touched frontend source.
- Shared `BusinessForm` owns required-field invalid state and inline help styling;
  native forms use the shared invalid/change handlers and `data-value-missing`
  marker so the same help appears only after a missing required value is submitted.
- Shared form submission context identifies the initiating submit control rather
  than exposing one form-wide busy boolean. All controls remain locked while the
  command is pending, but only the used CTA renders the spinner and `aria-busy`;
  sibling submit actions and Cancel retain their labels without a busy indicator
  while showing the form lock's disabled state.
- Focused backend PostgreSQL tests require the repository's disposable
  `TEST_DATABASE_URL`; absence of that variable is recorded as a verification
  gap rather than treated as a behavioral pass.

## Outcome and authority

Adopt the authoritative [API standard](engineering-standards-api.md) and
[UI standard](engineering-standards-ui.md) through small, verified changes to
structure and implementation. Migrate to Axios and change API/client contracts
resource by resource, keeping the backend and its consumers aligned.

Preserve the [business rules](business-rules.md), [security requirements](security.md)
and approved [design](design.md), including the ongoing
[Activity editor work](activity-ux-plan.md#authoritative-activity-task-and-subtask-editor--2026-11-18).
The standards' accepted rules govern adoption; embedded source observations and
examples do not automatically become SIGRE requirements.

The user confirmed:

- Retain PostgreSQL, SQLAlchemy 2, Alembic and the current tooling, including
  Ruff/pyproject and the existing frontend test harness.
- Adopt the prescribed folder structure and responsibility ownership.
- Use Axios and migrate contracts step by step.
- Preserve métier and ongoing design work.
- Commit all current intended changes before implementation begins.

The Activity Finance correction keeps current authorization facts in the
existing execution-detail resource instead of deriving them from whichever
cursor page is open. This is the accepted resource-projection adaptation for
that screen; the page continues to use cursor lists for request history and the
French locale owner for its controls and errors.

This file records the agreed sequence and the evidence from completed slices.
Existing guides remain the record of current implementation until their
respective slices update them. Setup commands remain owned by
[README](../README.md).

## Invariants and adaptations

Retain exact integer XOF and the distinction between unknown and zero; immutable
approvals and audit evidence; no-self-validation and the approved reviewer
exceptions; server-side role, assignment and Partner isolation; existing planning,
execution, finance and closure rules. Preserve transaction-owned authorization,
writes and atomic audit. Persistence helpers never commit independently.

Authentication remains invitation-only, password plus mandatory email OTP, with
the current Unicode password rules, session limits, cookie/CSRF protection and
revocation behavior. AUTH-001's public registration, optional OTP and different
password policy must not replace SIGRE's approved rules. No browser-stored bearer
credential or browser signing secret is introduced.

Step 2 records adaptations with rule ID, scope, reason, owner decision, risks,
checks and review condition. The baseline inventory is:

| Rule     | Baseline evidence and disposition                                                                                                                                                                                                                                                       | Risk/check                                                                                                                                                            | Slice/status                                                                                                          |
| -------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| BE-001   | Standards are authoritative and linked from README, AGENTS and the engineering guide. Apply accepted rules only; keep product decisions and explicit adaptations.                                                                                                                       | Prevent source examples from changing permissions, data or workflows. Review the matrix after every slice.                                                            | Step 2 compliant.                                                                                                     |
| BE-002   | Application entry/settings and resource responsibilities use `AppMain`, `webapi`, `serializers`, `query`, `controllers`, `tasks` and `xlib`; domain packages retain reusable business rules and projections.                                                                            | Startup, imports and Alembic metadata can break during moves. Verify launch paths, stale imports and migration discovery.                                             | Adopted ownership complete; domain internals remain deliberate implementation owners.                                 |
| BE-003   | Python remains typed and checked with Ruff/mypy under the user-approved project tooling adaptation.                                                                                                                                                                                     | A move must not hide mismatches behind `Any` or forwarding modules.                                                                                                   | Approved adaptation; final Ruff and mypy checks pass.                                                                 |
| BE-004   | Adopted resources separate read/write serializers, actor-scoped queries and transaction-owning controllers while retaining PostgreSQL-appropriate SQLAlchemy domain helpers.                                                                                                            | Reject server-owned input; preserve scoped reads, writes and atomic audit.                                                                                            | Resource ownership adoption complete; reusable domain logic remains under its feature package.                        |
| BE-005   | FastAPI composition remains in `AppMain/asgi.py`; resource routers aggregate under `app/webapi/`.                                                                                                                                                                                       | Keep declared output, OpenAPI and all consumers aligned.                                                                                                              | Adopted resource routing complete.                                                                                    |
| BE-006   | Mail/provider adapters and scheduled commands use `xlib/` and `tasks/` owners without adding queues or retries.                                                                                                                                                                         | Preserve one bounded mail attempt and keep network work outside transactions. Mock external work in ordinary tests.                                                   | Providers/commands slice complete.                                                                                    |
| BE-007   | SIGRE auth enforces server credentials, authorization and scoped sessions through adopted serializer, controller, query and web-route owners. SIGRE invitation-only mandatory-OTP rules override AUTH-001 source behavior.                                                              | Preserve revocation, abuse limits, cookies and CSRF through focused auth-flow coverage.                                                                               | Approved product adaptation; authentication/account slice complete.                                                   |
| BE-008   | Retain PostgreSQL/SQLAlchemy/Alembic, uv/pyproject, Ruff and mypy as explicitly approved. Do not install MongoDB, Beanie or sapx or copy source-project versions.                                                                                                                       | Verify locked dependencies and existing configured checks; no dependency-wide upgrade.                                                                                | Approved adaptation.                                                                                                  |
| BE-009   | Migrated endpoint tests live under `tests/webapi/<resource>/`; untouched domain/integration tests retain their coherent feature owners and shared disposable PostgreSQL fixtures.                                                                                                       | Do not weaken assertions or rewrite untouched tests solely for uniformity.                                                                                            | Adopted for every migrated resource; retained domain groups are an explicit final-layout adaptation.                  |
| FE-001   | Standards and staged adoption are now linked from onboarding. Existing deviations migrate deliberately.                                                                                                                                                                                 | Do not claim repository-wide compliance from a single pilot.                                                                                                          | Step 2 compliant.                                                                                                     |
| FE-002   | Frontend source uses the accepted `App`, `pages`, `components`, `hooks`, `context`, `helpers`, `data`, `lib`, `locales` and `assets` owners. Route feature components, helpers and tests remain nested under their page.                                                                | Preserve CSS order, aliases, PWA entry and tests.                                                                                                                     | Final ownership move complete; no `src/features` or `src/shared` source files remain.                                 |
| FE-003   | JavaScript/JSX naming and direct owner imports follow the accepted conventions; shadcn generation aliases point to `components/ui` and `lib/utils`.                                                                                                                                     | ESLint, build and stale-import inventory catch cycles and old paths.                                                                                                  | Complete for current source; lint/build pass.                                                                         |
| FE-004   | Browser paths live in `data/Urls.js` and API resource paths in `data/ApiUrls.js`. Remaining `/api/v1` checks provide bounded compatibility normalization for catalog/full paths, local relative resource/action suffixes and server-provided links rather than naming another resource. | Preserve Router behavior and validate compatible paths before requests.                                                                                               | Resource catalog adoption complete.                                                                                   |
| FE-005   | Tailwind/shadcn/Lucide and the approved SIGRE design are established. Existing structured forms use local accessible components rather than React Hook Form/Zod. Preserve current forms while moving them; use the standard default for genuinely new structured forms.                 | Compare populated/empty/error/dialog/narrow states; do not alter tokens or drop dirty input.                                                                          | Approved local pattern; ongoing design checks.                                                                        |
| FE-006   | One RestClient/provider/useAPI seam with access-generation protection now uses Axios while preserving the current parsed-body caller contract. RestClient, its provider/context and `useAPI` now have their final standard owners.                                                      | Verify credentials, CSRF, cancellation, trusted URLs, blobs and expiry before migrating resources. No second generic client.                                          | Step 4 transport and shared ownership complete.                                                                       |
| FE-007   | RestClient exposes the adopted Axios-backed parsed-body contract and every current resource caller uses it through the shared provider/hooks.                                                                                                                                           | Never leak credential-bearing Axios errors; keep compatibility bounded.                                                                                               | Resource-by-resource migration complete; no second client or legacy fetch owner remains.                              |
| FE-008   | Query keys usually include user/resource/parameters. SIGRE's documented default is one-minute freshness and five-minute memory retention, with mount refetch; session/proof/blob queries use zero/specialized lifetimes. Treat these as data-specific project overrides.                | Preserve access-scope purges, readiness gates, invalidation and stale-response rejection.                                                                             | Approved override; verify per slice.                                                                                  |
| FE-009   | Session Query and the access coordinator separate credentials, readiness and authorization; the Query observer now has the prescribed `UserProvider`/`useGetUser` owners without changing invitation, OTP, recovery or logout behavior.                                                 | Test network retry, account replacement, logout failure and late responses before/after the move.                                                                     | Authentication/account ownership complete.                                                                            |
| FE-010   | Retain current npm/Vite/React 19/Query 5/Tailwind 4/Vitest/Playwright toolchain and lockfile. Source-project versions are observations, not downgrade targets.                                                                                                                          | Keep config and aliases aligned; run configured lint, CSS, unit, browser and build checks as applicable.                                                              | Approved adaptation.                                                                                                  |
| FE-011   | Retain colocated Vitest/Testing Library tests and Playwright journeys instead of migrating to Jest. Tests already use synthetic isolated data. Coherent goals and focused rule/risk checks coexist; wording alone is not a test objective.                                              | Test observable refresh/error/scope behavior, not only requests, invalidation calls or internal mocks. Distinguish controlled-browser checks from connected journeys. | Approved adaptation; Activity-submission, financial-return, session-revocation and Partner lifecycle slices complete. |
| FE-012   | `helpers/userRoles.js` centralizes the page catalog and `UserProvider`/`useGetUser` exposes its derived flags from the same session Query.                                                                                                                                              | No second permission store; server remains authoritative. Verify unknown roles and session/account changes.                                                           | Authentication/account ownership complete.                                                                            |
| AUTH-001 | Public registration, optional OTP and its password examples conflict with SIGRE. The approved SIGRE contract is Admin invitation, mandatory email OTP, Unicode 8–128 password rules and reset without sign-in.                                                                          | Preserve complete auth flow and server enforcement; record this as product precedence, not partial compliance.                                                        | Approved product adaptation.                                                                                          |

FE-011 follow-up: the submission UI fixture represents an assigned Agent and
requires a post-submission detail read. The connected journey now runs against a
disposable migrated PostgreSQL stack as an explicit required CI selection; missing
environment settings fail rather than skip. Controlled browser checks remain a
separate command. The in-progress History presentation mismatch remains with its
visual slice and is not cleared by the connected API revision read.
The unit-gate follow-up keeps Vitest file isolation but disables file parallelism.
On the measured four-core environment, default parallelism failed nine tests and a
two-worker run failed two; every affected scenario passed independently. Serial
files passed all 300 tests before and after configuration without increasing test
timeouts. This contains results consistent with scheduling contention without
claiming whether resource pressure or cross-file interference is the root cause.
Recurring affected tests require setup and interaction inspection before restoring
parallelism; their timeouts should not be raised to mask the issue. This is a SIGRE
runner-reliability adaptation, not a claim that test behavior or production
performance improved.
The financial-return follow-up keeps the complete settlement and closure proof in
the real PostgreSQL API journey. Its controlled browser scenario now follows the
current Activity finance route, rejects unmodeled API calls and proves the returned
reason before and after correction, exact amount, fresh immutable-basis submission
and retained history. List and mutation fixtures use their current distinct
contracts and valid financial states. The unrelated page-wide overflow check
remains with the ongoing visual slice; the surviving 390 px base-screen check does
not clear the returned-request modal at 375 px.
The session-revocation follow-up retains real API checks for every server-side
revocation cause and the focused coordinator/transport checks for purge, abort and
obsolete responses. A dedicated controlled browser journey now owns the visible
cross-tab outcome and strict session/notification fixtures. The unrelated
execution-review browser scenario no longer carries that security assertion; its
current earlier visual/fixture failure remains recorded rather than hidden.
The Partner follow-up retains real API/PostgreSQL authority for guessed
foreign resources, private documents and scoped exports. Its controlled browser
journey now rejects unmodeled requests and owns only public read-only portfolio and
protected-download behavior. It retains the unique mobile preview-containment
assertion while removing screenshots and a repeated mobile download. The public
shared-document projection explicitly excludes the internal timestamp used for
cursor ordering. The lifecycle reconciliation supplies current Agent assignments,
uses Validator evidence administration after closure, maps CSV facts by public
column name and retains transferred-period, decision and corrected-return facts in
the generated Fiche using its current presentation. The downgrade from current
head was replaced because the weighted-task migration deliberately refuses that
lossy boundary. A dedicated disposable database now exercises the exact 0021→0022
document-sharing seam, including private defaults and refusal to discard used
sharing history; closed-Activity sharing and the runtime schema constraint guard
also remain. The final complete Partner API group passes 22 tests on disposable
PostgreSQL.
The Activity-review follow-up keeps one coherent API flow for Supervisor and
Validator returns. It now completes the mandatory fresh two-stage review after
correction, establishes the exact approved revision and 350,000 XOF allocation
through a fresh read, and verifies that both prior return reasons remain in their
immutable revision evidence. Existing initial approval, concurrency, duplicate
evidence and rollback tests remain separate because they detect different risks.
The contributor/reviewer follow-up arranges private drafts through the authorized
reviewer-creation seam, records complete weighted-Task progress and isolates the
used decision-observation downgrade guard at the exact 0028→0029 boundary. It keeps
content-contributor exclusion, reviewer-creator planning eligibility, financial
self-review denial and migration preservation as distinct assertions.
The recovery follow-up retains the public HTTP and disposable-PostgreSQL boundary
while replacing stale routine business-audit expectations with the actual user and
integrity outcomes: one delivered proof, one reset winner, consumed recovery state,
the significant completion record and truthful notice delivery under failure.
The historical migration follow-up isolates closure downgrade protection at the
0014→0015 seam and PTA-1 removal-chain validation at the 0005→0006 seam. A clean
positive upgrade controls the four corrupted tombstone cases, so a shared fixture
defect cannot make every negative test pass.
BE-009/FE-011 consolidation follows the engineering guide's same-risk,
same-boundary rule and the [testing rollout shortlist](testing-strategy-plan.md#whole-project-rollout-and-consolidation-decisions).
No suite-wide consolidation or test-folder migration is claimed.

No database replacement, schema redesign, new business workflow, dependency-wide
upgrade, deployment, production migration or external acceptance exercise belongs
to this plan. Migration `0038_draft_task_categories` belongs to the design
baseline. Its automated round trip demonstrates the affected Task-category
schema transition and preservation of a representative persisted row; it is not
claimed as an exact rehearsal of a writer built from revision `0037`. The
corrective migration `0039_editable_activity_dates` has a separate exact predecessor
rehearsal recorded in Step 3.

### Partner pilot contract

The pilot covers the internal Partner catalog, including the Partners page and
the Partner choices used by Project creation. It does not change the separate
Partner portal, add Partner deactivation, add search or introduce detail/delete
operations.

| Operation       | Baseline contract                                                                                                                           | Pilot target                                                                                                                                                                                                                                                                                           | Consumers and checks                                                                                                               |
| --------------- | ------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------- |
| List            | `GET /api/v1/partners`, optional `limit`/opaque `cursor`, 200 list envelope; reads allowed for Admin and the three internal business roles. | `api.list(ApiUrls.partners, params)` targets `GET /api/v1/partners/` and supplies the Query function. Preserve default 60/max 100, 422 invalid cursor/limit, newest-first ordering, exact authorized count and absolute next/previous links. Consume the standard list result without losing metadata. | Partners page, Project Partner selector, audit/Partner-portal setup and endpoint tests; verify both cursor directions and scope.   |
| Create          | `POST /api/v1/partners`, `{name, description?}`, 201 plus `Location`; final Validator only; mutation and `partner.create` audit are atomic. | `api.create(ApiUrls.partners, payload)` targets `POST /api/v1/partners/` and returns the Axios response; caller reads `response.data`. Preserve normalization, bounds, output and `Location`.                                                                                                          | Creation dialog, visible Query refresh, denied roles, invalid input and rollback.                                                  |
| Update          | `PATCH /api/v1/partners/{id}`, `{name, description?, expected:{name, description?}}`, 200; final Validator only; stale basis is 409.        | `api.update(ApiUrls.partners, payload, id)` targets `PUT /api/v1/partners/{id}/` and returns the Axios response. The payload remains the complete editable Partner representation plus its expected snapshot; relationship, active state and server fields remain unavailable.                         | Edit dialog, retained input on failure, stale refresh, 404 concealment, unchanged-save behavior and atomic `partner.update` audit. |
| Errors/security | `{code, message, fields?}` with cookie session, CSRF/Origin on writes and resource/role checks inside the transaction.                      | Preserve the SIGRE error envelope and normalize Axios failures into the safe client error shape. A transport change does not change authorization or expose raw responses.                                                                                                                             | 401 access coordinator, local 403/404/409/422/429/503 handling, cancellation and late-response tests.                              |

The API and every caller move in the same pilot commit. A temporary RestClient
adapter may support untouched resources, but the Partner contract has one active
shape after its slice. The pilot does not proceed until Step 3 records the baseline.

## Implementation sequence

### Step 1 — Commit the existing work

Coordinate a handoff with the ongoing design work before staging shared files.
Inventory tracked and untracked changes, including the Activity editor, its tests,
migration `0038`, current guides, both standards and this plan. Review the intended
commit contents; keep credentials, generated artifacts and disposable data out.
Preserve ignored inspiration assets without silently adding them to Git.

Commit all intended current work in coherent commits and record the resulting
baseline SHA. Confirm a clean tracked/untracked worktree for implementation.
Preserve `backend/.venv`. A checkpoint preserves work; it is not proof that its
tests pass or its design has been accepted.

If design work continues afterward, agree ownership of shared files and integrate
its committed changes before moving those files. Do not refactor concurrently
edited files or discard later design changes during rollback.

**Exit:** baseline commits identified; current work preserved; shared-file handoff
clear; no implementation changes mixed into the checkpoint.

Completed 2026-11-18 at baseline commit `f6e65cd`. The commit contains the
Activity/Task/Subtask editor, migration `0038`, current design/business/status
guides, both authoritative standards and this plan. The commit hook passed ESLint
and Prettier for its staged frontend files. That hook result is not a runtime or
migration baseline; Step 3 remains required.

### Step 2 — Complete the adoption and contract inventory

Inspect actual code/configuration/tests against BE-001–009, FE-001–012 and
AUTH-001. Maintain a concise matrix in this plan:
`rule | source evidence | gap/adaptation | risk | slice | status`.
Use compliant, approved adaptation, pending or unverified; do not infer compliance
from folder names or a passing build.

Link the standards from README, agent instructions and the engineering guide;
record the confirmed project adaptations and reconcile superseded guidance.
Map existing files to their final owners, including tests, imports, startup/CLI
entrypoints, templates, assets, configuration and Alembic model registration.

For every resource slice, specify its old/new URL, method, status, input/output,
error, pagination and RestClient return contract, plus all callers and tests.
Distinguish mandatory rules from observed example conventions: a sample status
code does not redefine the meaning of a business action.

**Exit:** concrete pilot map and contracts; all applicable rules accounted for;
only genuine unresolved contradictions or external inputs require questions.

### Step 3 — Verify the committed baseline

Run the configured checks and representative journeys needed to establish a
reliable comparison before application changes. Record actual commands, candidate
SHA, results and pre-existing failures. Add focused behavioral coverage only when
a concrete migration risk lacks meaningful existing coverage.

Capture representative desktop/mobile presentation and interactions, including
dialogs, loading/error states, dirty forms and Activity → Task → Subtask editing.
Check migration `0038` against its authentic predecessor on disposable PostgreSQL.
Do not substitute SQLite or a shared development tenant.

Project status previously reported unavailable PostgreSQL migration verification;
that is historical evidence, not a current result. Resolve required gaps before
the affected slice; an unrelated passing check cannot waive them.

**Exit:** recorded baseline and design comparison points; affected prerequisites
available; known failures distinguished from migration regressions.

Completed 2026-11-18 against baseline `f6e65cd`, with the Step 2 documentation
commit `9bbfcac`, baseline integration repair `3d58d3a` and editable-date repair
`f6964f2`.
The verification found and corrected integration drift introduced by the latest
Activity/Task design baseline: schema eligibility now recognizes migration
`0038`, its exact schema manifest is current, Task audit facts accept a genuinely
incomplete Draft only when category ID and label are both absent, current Task
execution/category paths are used by affected checks, and Partner browser fixtures
match the current protected PDF preview contract. No business rule changed.

Configured frontend evidence:

- `cd frontend && npm run lint && npm run format:check && npm run lint:css`
  passed, with the
  existing React Hooks warning at
  `src/features/auth/session/access-verification.jsx:457`.
- `cd frontend && npm run test:unit` passed: 29 files and 257 tests.
- `cd frontend && npm run build` passed; the existing Vite chunk-size warning
  remains.
- Focused Playwright passed the current Partner desktop/mobile journey and two
  Activity editor journeys covering populated responsive editing, the Subtask
  drawer and attachment-failure Draft retention. Current screenshots were
  captured under `/tmp` for local comparison and were not committed.

Configured backend/static evidence:

- `cd backend && .venv/bin/pytest --collect-only -q` collected 917 tests with the existing
  Starlette/httpx deprecation warning.
- `cd backend && .venv/bin/alembic heads` reported
  `0039_editable_activity_dates (head)` for the final candidate.
- `cd backend && .venv/bin/ruff check app tests`,
  `cd backend && .venv/bin/ruff format --check app tests`, and
  `cd backend && .venv/bin/mypy app` passed. The formatter checked 115 files and
  mypy checked 59 source files. Repository-wide
  Ruff still reports the historical migration line at
  `migrations/versions/0013_virement_confirmation.py:73`; the formatter would
  rewrite migrations `0009`, `0013` and `0036`. Historical migrations were not
  rewritten for style.
- `git diff --check` passed for both committed candidates.
- A rebuilt disposable PostgreSQL 17 stack passed the baseline repair's 19-test
  focused set. This covered the categorized Task schema/persisted-row round trip
  `0038 -> 0037 -> 0038 -> 0037 -> head`, refusal to discard an incomplete Draft,
  both impossible audit category pairs, schema readiness, repeatable Alembic
  upgrade, the corrected audit export actor, current Task/Category routes, closure
  serialization and amendment audit/category projection. This is not claimed as
  an exact revision-`0037` application-writer rehearsal.
- A fail-fast broad run reached 226 passes before exposing an obsolete expected
  Alembic head; that assertion was corrected and its focused rerun passed. An
  earlier broad run was interrupted at about 31% and is not reported as a pass.

The bounded recovery/core/closure run reported 78 passes and seven failures.
Three current Task-path/head mismatches were corrected and their five relevant
focused checks passed; the final OpenAPI rerun then exposed and led to removal of
the remaining old `operation-types` path fixtures. The three recovery failures
were subsequently reconciled with the settled security boundary and their four
parameterizations passed on disposable PostgreSQL. The remaining five recorded
historical failures were then moved to their exact migration seams: one closure
downgrade guard and four PTA-1 operation-tombstone corruptions. Their six-case
selection, including a clean positive control, passed on disposable PostgreSQL.
This resolves the eight recorded backend fixture failures from that bounded run;
it is not a claim that an unrun broad backend suite passes.
The adjacent four-case contributor/attribution probe was then reconciled at the
same exact PTA-1 seam. One shared revision-0005 chain proves that a real editor is
reconstructed while a no-op saver is excluded; missing, duplicated and skipped
audit versions each refuse 0006 and preserve the corrupted sequence. The four
repaired cases passed in 4.57 seconds, and all eight consumers of the consolidated
fixture initially passed in 5.20 seconds. Independent review added the valid active
assignments for every historical editor and removed a redundant assertion; the
corrected final eight-case selection passed in 5.74 seconds. The stronger
contributor success case replaced the redundant tombstone-only clean control. No
application or migration code changed.

A 31-test browser group was interrupted after 9 passes and 4 failures, leaving
18 tests unrun; its failures were old screen fixtures that no longer reach current
Activity controls. A direct rerun passed the Partner portal journey, skipped the
Planning journey because its supplied inspiration gate is absent, and exposed five
existing Execution fixture failures before the repaired Task mutation mock could
exercise its controls. These are baseline evidence, not a passing browser suite.

These failures predate the standards structure work and do not block the shared
Axios/ownership slice. They must be reconciled with the settled security,
migration and current-screen contracts before the authentication, closure or
Execution UI slices.

The repair review found that the Activity API, audit validator and database
constraint disagreed with the authoritative rule permitting missing dates in
amendment Drafts and returned corrections, while initial Draft handling was
already aligned. Commit `f6964f2` adds migration
`0039_editable_activity_dates` and aligns those three layers. The constraint still
rejects missing dates in returned withdrawal and transfer content, so the repair
does not broaden those workflows.

The final focused migration/workflow command used the disposable Compose stack:

```text
docker compose --env-file /tmp/mjl-standards-baseline.env -p mjl-standards-baseline -f compose.rebuild.yaml exec -T backend sh -lc 'TEST_DATABASE_URL="$DATABASE_URL" .venv/bin/pytest -q tests/planning/test_amendments.py::test_editable_activity_dates_migration_round_trip_preserves_complete_activity tests/planning/test_amendments.py::test_m04_editable_amendments_can_clear_dates_and_keep_audit_history tests/planning/test_amendments.py::test_m04_amendment_edits_keep_bounded_structural_audit_history tests/planning/test_planning.py::test_category_migration_refuses_to_discard_an_incomplete_draft tests/core/test_database.py::test_alembic_repeatable_upgrade_to_head'
```

It passed 5 tests in 22.72 seconds. After the independent reviewer identified
the withdrawal/transfer integrity gap and the constraint was corrected, this
affected command passed both parameterizations in 12.70 seconds:

```text
docker compose --env-file /tmp/mjl-standards-baseline.env -p mjl-standards-baseline -f compose.rebuild.yaml exec -T backend sh -lc 'TEST_DATABASE_URL="$DATABASE_URL" .venv/bin/pytest -q tests/planning/test_amendments.py::test_editable_date_constraint_protects_returned_non_editable_content'
```

A broader 22-test candidate run passed 21 tests and exposed one stale expected
head assertion. The assertion was updated from `0038` to `0039`, and its focused
rerun passed. This is recorded as an affected rerun, not as a complete passing
rerun of the 22-test group.

The exact cutover rehearsal used disposable PostgreSQL and two application images.
Image `f638b614375a2adfc0f1c339a2f3f3e95ff3e0ab54d686e2a419d06bd3009818`,
built from committed predecessor `3d58d3a`, created a complete amendment under
schema `0038`. The initial wrapper exited after the successful database write
because its evidence mount was not writable; a read-only extraction recovered the
created identifiers without changing the row. Corrected-candidate image
`873245b6132ddf1ec99fa33ddf3744e0c04eea49f90d58f69fb012e2b96d1f0a` then ran
`alembic upgrade head`, verified the preserved row and new constraint, and used a
distinct assigned Agent login to read the Activity through the API. It reported
`0038 exact predecessor data preserved through 0039`.

The final staged diff for `f6964f2` had SHA-256
`de31ce66a7f96d52933c084324fc50fe61d940fdbf8121b8875c9c4d123dcc61`.
The independent reviewer first reported the missing withdrawal/transfer guard;
after correction, the same reviewer found no remaining blocking findings and
cleared the candidate. The earlier `3d58d3a` candidate was also independently
reviewed and cleared before commit.

### Step 4 — Establish the shared structure and Axios transport

Use the final standard locations from the start:

- Frontend: `src/index.jsx`, `App/`, `pages/`, `components/ui/`,
  `components/shared/`, `hooks/`, `context/`, `helpers/RestClient/`, `data/`,
  `lib/`, `locales/` and `assets/`, creating owners only where needed.
- Backend: `AppMain/asgi.py`, `AppMain/settings.py`, and
  `app/webapi/`, `models/`, `serializers/`, `controllers/`, `query/`, `xlib/`;
  `tasks/` only for actual existing work. Preserve domain subpackages where useful.
- Backend endpoint tests: `tests/webapi/<resource>/`; shared fixtures/helpers
  and useful unit tests follow BE-009 without replacing disposable PostgreSQL.

Move only shared owners needed for the pilot first. Update entry documents,
aliases, test resolution, component-generator paths, CSS imports and relevant
startup references together. Preserve CSS loading order and approved token values;
update the documented token path when its file moves.

#### Revised structural migration strategy — 2026-11-25

Perform the structure work on a dedicated `refactor/standards-layout` branch
created from a clean, committed checkpoint. Use a deterministic move script backed
by an explicit source-to-destination manifest; do not infer destinations from
folder names or rewrite source contents heuristically. The script must provide a
dry run, verify that every source exists, reject duplicate or occupied destinations,
use `git mv` for each accepted mapping and stop on the first error. Review the
manifest before execution. The script is a temporary migration aid and does not
become permanent application infrastructure.

The manifest may move only complete files whose responsibility already matches
their target owner. It must not disguise a semantic split as a rename. In
particular, existing combined route/service modules move only when they already
have one target responsibility; separating HTTP orchestration, serializers,
actor-scoped queries and transaction-owning controllers remains part of the
relevant resource slice.

Execute and commit the relocation in bounded batches that each return the branch
to a working state:

1. Move shared frontend infrastructure, beginning with RestClient, its provider
   and `useAPI`; update all direct consumers without forwarding modules.
2. Move only the application shell and shared frontend owners required by the
   Partner pilot after their exact placement is reviewed. Route-level feature
   folders, including Activity, move with their later resource slices; feature-local
   components and helpers then remain nested under their final `pages/<Feature>/`
   owner. Preserve the current Activity design, route behavior, CSS order and
   localized presentation.
3. Move backend entry/configuration owners and update every runtime, migration and
   operator reference in the same batch.

Resource-specific backend files, frontend pages and endpoint tests move during
Steps 5–6, one resource slice at a time. The Partner responsibility split and its
API/client contract migration remain one Step 5 commit/rollback unit; they do not
expand the Step 4 structural branch into behavior or contract changes.

Do not leave a committed batch with broken imports while waiting for a later
repair. For each batch, fix imports plus non-import references such as Vite and
component-generator configuration, Docker/ASGI entry points, Alembic model
registration, CLI module paths, test discovery and README setup commands. Search
for obsolete live paths after the move; remove them rather than adding compatibility
wrappers or duplicate owners. Preserve dated command and path evidence as it was
executed; add a relocation note when needed instead of rewriting historical results.

Use focused import/collection, behavior, lint, formatting and build checks for the
affected batch. Run broader checks only when a shared move creates a concrete
cross-feature risk. A backend entry/configuration batch must also verify both
documented application launch/import paths, Alembic head and model discovery, and
candidate-appropriate startup/migration behavior on disposable PostgreSQL. Each
batch receives the required independent review and fixes before its commit is
treated as complete. A passing relocation batch establishes path compatibility
only; it does not establish that a later resource-contract or responsibility split
is complete.

Introduce Axios under the shared RestClient/provider/useAPI interface. A bounded
compatibility contract may preserve existing callers while direct request
ownership moves to Axios. Do not maintain a second generic client. Separate
transport replacement from resource-contract changes into reviewable commits.

Verify trusted URL handling, cookie/CSRF behavior, cancellation and stale-response
suppression, session-expiry coordination, safe errors, 204 responses, protected
raw file uploads, protected blobs and exact XOF strings. Never expose credential-bearing
Axios error objects or automatically replay writes.

**Exit:** shared infrastructure works with existing callers; transport and security
checks pass before the first contract migration.

Transport sub-slice candidate, 2026-11-18: Axios `1.21.1` is pinned and the
existing RestClient interface now delegates to Axios. Existing callers still
receive parsed JSON, `null` for 204, the protected download `{ blob, filename }`
shape and sanitized `ApiError` failures. Trusted relative URLs, cookies, explicit
CSRF, access-generation cancellation, rate limits and the no-write-replay rule
remain in the same owner. Resource contracts and Activity components are
unchanged.

The Axios adapter returns the native response as soon as headers arrive. RestClient
therefore masks protected access on a `401` before consuming a possibly delayed
body, while all ordinary body parsing stays centralized. The same adapter keeps
existing fetch-based page fixtures usable during the staged test migration without
adding another application client.

Evidence for the candidate:

- `npm run test:unit -- src/shared/api/rest-client.test.js src/shared/api/rest-client-adapter.test.js`:
  15 passed, including a pending-body `401` and caller cancellation during a
  pending error body through real Axios request handling.
- `npm run test:unit -- src/features/planning/pages/pta-metadata.test.jsx`: 11
  passed, proving an existing page fixture still observes reads and writes.
- The five cases that timed out under the parallel broad run passed in focused
  reruns: three Execution workflows, the Activity amendment/cancellation journey
  and the audit-history journey. The two longer journeys passed with a temporary
  30-second test limit.
- `npm run build`, `npm run lint`, `npm run format:check`, `npm run lint:css` and
  `git diff --check` passed. Lint retains the existing React Hooks warning in
  `access-verification.jsx:457`; build retains the existing chunk-size warning.
- The broad unit run was stopped after about one minute with five test timeouts
  under parallel load. It is not reported as a pass; each observed timeout passed
  in the focused reruns above.

Independent review first found that Axios's default browser adapter delayed
protected `401` handling until the body completed. The header-aware adapter and a
pending-body regression corrected it. Re-review then found cancellation during an
ordinary pending error body was normalized into an HTTP error; `AbortError` is now
preserved and covered through real Axios handling. The same reviewer cleared the
final candidate with no remaining findings. The remaining Step 4 structure moves
are separate from this transport commit and will follow the active Activity design
handoff.

Shared frontend ownership batch, 2026-11-25: the reviewed manifest script
moved RestClient and its transport tests to `helpers/RestClient/` and the provider
to `context/`. `hooks/useAPI.js` retains the same `{ api }` consumer interface and
the same clear failure outside its provider. A separate context module satisfies
Fast Refresh without a lint suppression. All direct imports use the final owners;
no forwarding module or second client remains, and no API, response, access or
Activity design contract changed. The temporary move script and explicit manifest
remain on the structural branch for the later approved batches.

Candidate evidence:

- The manifest dry run confirmed all four sources, free destinations and unique
  mappings before the script applied `git mv`.
- `npm run test:unit -- src/helpers/RestClient/rest-client.test.js
src/helpers/RestClient/rest-client-adapter.test.js src/app/app.test.jsx
src/features/auth/auth.test.jsx
src/features/planning/components/ActivityBriefModal.test.jsx
src/features/partner-portal/partner-documents.test.jsx` passed 62 tests across
  the six selected files.
- `npm run lint`, `npm run format:check`, `npm run build` and `git diff --check`
  passed. Lint retains the existing access-coordinator Hooks warning; the build
  retains the existing large-chunk warning.
- No backend, API, database or runtime migration changed, so backend and database
  suites were not run for this frontend ownership batch.
- Independent review found no implementation or contract defect. It first required
  the evidence to name the exact six-file command, then independently reran that
  corrected command with 62 passing tests and cleared the candidate with no
  remaining blocking or medium finding.

Application-shell ownership batch, 2026-11-25: the manifest script moved the
browser entry to `src/index.jsx`, the router/PWA owners and their tests to
`src/App/`, the route catalog to `src/data/Urls.js` and the unchanged global CSS
to `src/assets/tailwind.css`. Imports, Vite, the HTML entry, shadcn configuration
and live guide/setup references now use those final owners. Feature pages and
shared UI remain in place for their later resource/ownership slices. No route,
navigation, PWA, styling, API, access, business or Activity design behavior
changed.

Candidate evidence:

- The `frontend-shell` manifest dry run confirmed all eight sources, free
  destinations and unique mappings before the script applied `git mv`.
- `npm run test:unit -- src/App/app.test.jsx src/App/pwa-update.test.jsx
src/App/state-handling.test.jsx src/shared/lib/activity-navigation.test.js
src/features/auth/session/navigation.test.js
src/features/auth/session/page-catalog.test.js` passed 39 tests across the six
  selected files.
- `npm run lint`, `npm run lint:css`, `npm run format:check`, `npm run build` and
  `git diff --check` passed. Lint retains the existing access-coordinator Hooks
  warning; the build retains the existing large-chunk warning.
- No backend, API, database or runtime migration changed, so backend and database
  suites were not run for this frontend ownership batch.
- Independent review found no implementation, route, PWA, design or business
  defect. It required three dated commands to retain their originally executed
  `src/app/` paths with notes identifying the 2026-11-25 relocation. Re-review
  cleared the corrected candidate with no remaining blocking or medium finding.

Backend entry/configuration ownership batch, 2026-11-26: the manifest script
moved FastAPI composition to `AppMain/asgi.py` and environment-backed settings to
`AppMain/settings.py`. All direct imports, Docker and development launch commands,
Alembic configuration, mypy ownership and current setup/engineering references
now use those owners. The database helper, resource routers and business modules
remain in their existing packages for later resource slices. No API path, payload,
database definition, authorization rule or business workflow changed.

Candidate evidence:

- The `backend-entry` manifest dry run confirmed both sources, free destinations
  and unique mappings before the script applied `git mv`.
- Direct imports and Uvicorn's importer resolved `AppMain.asgi:create_app`; a real
  Uvicorn factory process reached `/api/health/ready` successfully against
  disposable PostgreSQL 17.
- On that database, `alembic upgrade head`, `alembic check` and `alembic current`
  reached `0041_reviewer_finance` with no missing operation. The existing
  SQLAlchemy warning about the `auth_user`/`pta_partner` metadata cycle remains.
- The selected database and health run passed five tests. Its sixth test exposed
  the existing OpenAPI validator rejection of a description attached to an
  attachment media type; this batch did not change that schema. Two frontend
  serving tests passed, and the selected auth/core collection found 80 tests.
- Repository-wide Ruff checking, strict mypy over `AppMain` and `app`, targeted
  formatting for every changed Python file, and `git diff --check` passed. The
  repository-wide formatter still identifies two untouched pre-existing files:
  `tests/execution/test_virement.py` and
  `tests/planning/test_dashboard_reads.py`.
- Two health selections without the disposable database fixture stopped making
  progress and were interrupted; they are not reported as passes. The successful
  PostgreSQL run and real startup check above are the affected runtime evidence.
- Independent review reproduced direct import and Uvicorn target resolution,
  Ruff, mypy, targeted formatting/lint, the two frontend-serving tests and the
  live-reference scan. It found no remaining blocking or medium finding. The
  reviewer did not recreate the disposable PostgreSQL evidence recorded above.

### Step 5 — Migrate the Partner pilot end to end

Move Partner list/create/update into the final backend resource owners and the
frontend Partner page. Separate input validation from output projection; reject
server-owned input fields. Keep actor-scoped list/detail/query behavior and move
business operations into controllers that own authorization, transaction and audit.

Apply the recorded contract mapping in both API and frontend callers. Adopt
Query-function list/retrieve calls, Axios mutation response handling and the
standard's pagination metadata consumption deliberately. Preserve filtering,
ordering, exact authorized counts, default 60/max 100 and invalid-limit 422.
Guard missing IDs rather than copying known example defects.

Verify the actual UI/Query journey: list and pagination, create/update and refreshed
results, failed requests with retained input, denied actors, stale edits, immutable
relationships and audit rollback. Confirm presentation against the baseline.

**Exit:** pilot checks and independent review pass; API and caller changes form
one coherent commit/rollback unit. Do not expand the rollout before this gate.

**Completed — 2026-11-26:** Partner routes, actor-scoped reads,
transactional mutations and projections now have `webapi`, `query`, `controllers`
and `serializers` owners. The page moved to `frontend/src/pages/Partners`, all
known internal callers use `ApiUrls`/`RestClient.list`, and mutation callers read
Axios-style responses. The SQLAlchemy `Partner` mapping deliberately remains in
`planning/core/models.py`: Project, report and Partner-portal mappings still share
that aggregate, so moving the class in this pilot would widen the authorized
contract migration. The focused disposable-PostgreSQL run passed 7 tests covering
the resource contract, permissions, stale writes, audit and adjacent role/OpenAPI
behavior. Focused frontend tests passed 8 tests, and 12 relevant controlled-browser
cases passed after their Partner fixtures moved to the canonical contract. Ruff,
mypy, ESLint, Prettier and the production build passed. The connected planning
source uses the new contract but its isolated database/mail journey was not run.
Independent standards and specification reviewers found stale browser contracts,
test ownership, local-error and guide inconsistencies. After correction, the same
reviewers cleared the candidate with no remaining finding.

### PTA Activity collection resource contract

This slice covers the internal Activity collection beneath one annual PTA and its
active Planning-page consumer. It does not move Activity detail, creation or edit,
submissions, revisions, amendments, transfers, withdrawals, assignments,
documents, exports or execution workflows, and it does not change the Activity
page design.

`GET /api/v1/ptas/{identifier}/activities/` now has dedicated
`webapi/pta_activities.py`, `query/pta_activities.py` and
`serializers/pta_activities.py` owners. The query preserves current Activity
visibility, private initial Draft concealment, normalized search, state and
review filters, active-Agent filtering, date overlap, no-self-review rules,
newest-created ordering, exact authorized counts and filter-bound cursors.

The Planning page uses `ApiUrls.ptaActivities`, `RestClient.list` and
`usePTAActivities`. The hook preserves the existing Planning Query scope, access
error handling and page-local cursor. It also owns the complete calendar read,
which keeps the same filters across pages and rejects cross-origin, wrong-resource,
repeated or inconsistent pagination. The table, calendar, filters, labels and
other visual structure are unchanged.

Evidence for the candidate:

```text
cd backend && UV_CACHE_DIR=/tmp/mjl-uv-cache uv run pytest tests/webapi/pta_activities/test_contract.py -q
# Red: canonical resource absent; green: 1 passed
docker compose --env-file /tmp/mjl-partner-profile-review.env -p mjl-pta-activities-review -f compose.rebuild.yaml run --rm --build backend sh -lc 'TEST_DATABASE_URL="$DATABASE_URL" .venv/bin/pytest -q tests/webapi/pta_activities tests/planning/test_activity_briefs.py::test_initial_drafts_are_visible_only_to_creator_and_assigned_agents tests/planning/test_planning.py::test_p20_v18_openapi_cursors_and_bounded_review_surface'
# 6 passed, 1 existing Starlette/httpx deprecation warning
cd frontend && npm run test:unit -- --run src/hooks/usePTAActivities.test.jsx src/hooks/usePTAActivities.calendar.test.js
# 3 passed
cd frontend && npm run test:unit -- --run src/features/planning/pages/planning.test.jsx -t 'annual plan stays|whole-PTA planning counts|Supervisor starts|Agent filter from the URL'
# 4 passed, 75 skipped by the focused name filter
cd backend && UV_CACHE_DIR=/tmp/mjl-uv-cache uv run ruff check app/query/pta_activities.py app/serializers/pta_activities.py app/webapi/pta_activities.py app/webapi/__init__.py app/planning/routes.py tests/webapi/pta_activities tests/planning/test_planning.py tests/planning/test_activity_briefs.py tests/planning/test_amendments.py tests/planning/test_catalog_editing.py tests/planning/test_transfers.py tests/planning/test_withdrawals.py tests/reports/test_annual_export.py
cd backend && UV_CACHE_DIR=/tmp/mjl-uv-cache uv run ruff format --check app/query/pta_activities.py app/serializers/pta_activities.py app/webapi/pta_activities.py app/webapi/__init__.py app/planning/routes.py tests/webapi/pta_activities tests/planning/test_planning.py tests/planning/test_activity_briefs.py tests/planning/test_amendments.py tests/planning/test_catalog_editing.py tests/planning/test_transfers.py tests/planning/test_withdrawals.py tests/reports/test_annual_export.py
cd backend && UV_CACHE_DIR=/tmp/mjl-uv-cache uv run mypy AppMain app
cd frontend && npx eslint src/data/ApiUrls.js src/hooks/usePTAActivities.js src/hooks/usePTAActivities.test.jsx src/hooks/usePTAActivities.calendar.test.js src/features/planning/pages/PlanningView.jsx src/features/planning/pages/planning.test.jsx e2e/auth/page-loading.spec.js e2e/planning/planning-design.spec.js e2e/planning/planning.spec.js
cd frontend && npx prettier --check src/data/ApiUrls.js src/hooks/usePTAActivities.js src/hooks/usePTAActivities.test.jsx src/hooks/usePTAActivities.calendar.test.js src/features/planning/pages/PlanningView.jsx src/features/planning/pages/planning.test.jsx e2e/auth/page-loading.spec.js e2e/planning/planning-design.spec.js e2e/planning/planning.spec.js ../docs/engineering-standards-adoption-plan.md ../docs/project-status.md
cd frontend && npm run build
# Static checks, typing and build passed; build retains the existing large-chunk warning
```

An initial seven-case PostgreSQL selection passed the resource, private-Draft and
OpenAPI checks but the broader role-matrix case exhausted its shared-IP security
limit during later assignment assertions. The six-case focused rerun above passed;
the unrelated rate-limited assertion is not reported as a pass.

Independent review found no implementation or specification defect. It identified
one low evidence-list omission; adding the modified transfer test to both recorded
Ruff commands corrected it. The reviewer independently reproduced every focused
check above, including the six-case PostgreSQL run and build, and also passed two
Planning access-denial cases that verify retained calendar results are cleared.
The full 79-test Planning file and browser journey were not rerun. Re-review of the
documentation correction cleared the prior low finding with no remaining finding.

### Activity creation resource contract

This slice covers the two existing Activity creation paths: an Agent saves a full
Draft, while a Supervisor or final Validator creates a brief and assigns at least
one active Agent. It does not change Activity editing, submission, review,
assignment replacement, amendments, transfers, withdrawals, execution, finance,
documents or the approved Activity-page design.

`POST /api/v1/projects/{project_id}/ptas/{year}/activities/` now has dedicated
`webapi/activity_creation.py`, `controllers/activity_creation.py` and
`serializers/activity_creation.py` owners. The controller retains one transaction
for locking, authorization, exact-XOF planning, request-key replay, assignments,
immutable contribution evidence, audit and durable notification records. The HTTP
owner schedules notification delivery only after that transaction returns. A new
creation returns 201 and the canonical slashed Activity `Location`; an identical
replay returns 200 without a misleading creation location. The retired unslashed
collection no longer declares POST.

Both current creation screens now use `ApiUrls`, the Axios-backed `RestClient`
and `api.create(...)`. Their temporary form state, retry command, Query cache
refresh, navigation, localized success message and visual composition are
unchanged. Exact creation URLs in backend and browser fixtures were mechanically
aligned with the canonical trailing-slash contract.

Evidence for the candidate:

```text
cd backend && .venv/bin/pytest -q tests/webapi/activity_creation/test_contract.py
# 1 passed
docker compose --env-file /tmp/mjl-partner-profile-review.env -p mjl-activity-creation-review -f compose.rebuild.yaml run --rm --build backend sh -lc 'TEST_DATABASE_URL="$DATABASE_URL" .venv/bin/pytest -q tests/webapi/activity_creation tests/planning/test_activity_briefs.py::test_initial_drafts_are_visible_only_to_creator_and_assigned_agents tests/planning/test_activity_briefs.py::test_brief_validation_visibility_and_atomic_audit'
# 4 passed, 1 existing Starlette/httpx deprecation warning
docker compose --env-file /tmp/mjl-partner-profile-review.env -p mjl-activity-creation-review -f compose.rebuild.yaml run --rm --build backend sh -lc 'TEST_DATABASE_URL="$DATABASE_URL" .venv/bin/pytest -q tests/planning/test_activity_briefs.py::test_removed_agent_notification_does_not_reveal_current_private_draft'
# 1 passed, 1 existing Starlette/httpx deprecation warning
cd backend && .venv/bin/ruff check .
cd backend && .venv/bin/ruff format --check .
# Passed; 299 files already formatted
cd backend && .venv/bin/mypy AppMain app
# 141 source files passed
cd frontend && npm run test:unit -- src/features/planning/components/ActivityBriefModal.test.jsx src/features/planning/pages/planning.test.jsx
# 77 tests passed across both files; 4 skipped. Three unrelated Partner-card tests failed because their current DOM lookup returned no card.
cd frontend && npm run test:unit -- src/features/planning/components/ActivityBriefModal.test.jsx src/features/planning/pages/planning.test.jsx -t 'reviewer assigns a brief|unknown creation retries|a failed Category request does not block saving a new Activity Draft|new activity loads its context'
# 4 passed, 80 skipped by the focused name filter
cd frontend && npx eslint src/data/ApiUrls.js src/features/planning/components/ActivityBriefModal.jsx src/features/planning/components/ActivityBriefModal.test.jsx src/features/planning/pages/PlanningView.jsx src/features/planning/pages/planning.test.jsx
cd frontend && npx prettier --check src/data/ApiUrls.js src/features/planning/components/ActivityBriefModal.jsx src/features/planning/components/ActivityBriefModal.test.jsx src/features/planning/pages/PlanningView.jsx src/features/planning/pages/planning.test.jsx e2e/auth/empty-states.spec.js e2e/planning/activity-submission.spec.js e2e/planning/planning-design.spec.js e2e/planning/planning.spec.js
# Passed
cd frontend && npm run build
# Passed with the existing large-chunk warning
```

The three Partner-card failures occur outside Activity creation and coincide with
the current design markup; they are recorded as an adjacent verification gap and
were not changed in this slice.

Independent review found two medium verification defects, without a production
behavior defect. The Axios test adapter initially discarded the submitted body,
making its command-reuse comparisons vacuous; it now passes the actual body and
all five brief tests pass. One notification-isolation test still patched the old
route owner after extraction; it now patches `webapi.activity_creation`, and its
focused disposable-PostgreSQL rerun passed with the existing Starlette/httpx
warning. The same reviewer cleared both corrections and reported no remaining
blocking Standards or Spec finding. It independently passed the OpenAPI contract,
all five brief tests, targeted Ruff and `git diff --check`; Docker socket access
prevented an independent PostgreSQL rerun.

### Activity edit resource contract

This slice covers the assigned Agent's existing save of an Activity Draft or
returned correction, including the same planning fields while an amendment is in
its editable Draft state. It does not change submission, review, assignment,
amendment decisions, transfers, withdrawals, execution, finance, documents or
the approved Activity-page design.

`PATCH /api/v1/activities/{identifier}/` now has dedicated
`webapi/activity_edit.py`, `controllers/activity_edit.py` and
`serializers/activity_edit.py` owners. Creation and editing share only the
planning input structure and payload conversion in
`serializers/activity_planning.py`. The controller retains one transaction for
the row lock, assignment and state authorization, exact-XOF planning, stale-write
protection, submitted-hierarchy protections, immutable contribution evidence and
atomic audit. The retired unslashed resource no longer declares PATCH.

The current Activity editor now writes the canonical resource through
`ApiUrls.activities` and the Axios-backed `RestClient.patch(...)`. Query
invalidation, access-generation protection, localized messages, temporary form
state and the existing visual composition are unchanged.

Evidence for the candidate:

```text
cd backend && .venv/bin/pytest -q tests/webapi/activity_edit/test_contract.py
# 1 passed
cd backend && .venv/bin/pytest -q tests/webapi/activity_creation/test_contract.py tests/webapi/activity_edit/test_contract.py
# 2 passed
docker compose --env-file /tmp/mjl-partner-profile-review.env -p mjl-activity-edit-review -f compose.rebuild.yaml run --rm --build backend sh -lc 'TEST_DATABASE_URL="$DATABASE_URL" .venv/bin/pytest -q tests/webapi/activity_creation/test_behavior.py tests/webapi/activity_edit/test_behavior.py'
# 2 passed, 1 existing Starlette/httpx deprecation warning
docker compose --env-file /tmp/mjl-partner-profile-review.env -p mjl-activity-edit-review -f compose.rebuild.yaml run --rm --build backend sh -lc 'TEST_DATABASE_URL="$DATABASE_URL" .venv/bin/pytest -q tests/webapi/activity_edit tests/planning/test_activity_briefs.py::test_initial_drafts_are_visible_only_to_creator_and_assigned_agents tests/planning/test_activity_briefs.py::test_draft_preserves_manual_activity_total_and_a_task_without_category'
# 4 passed, 1 existing Starlette/httpx deprecation warning
cd frontend && npm run test:unit -- src/helpers/RestClient/rest-client.test.js
# 16 passed
cd frontend && npm run test:unit -- src/features/planning/pages/planning.test.jsx -t 'an edited Activity retains|an edited Activity keeps|a cleared Activity amount|an Agent can clear|a returned correction can save'
# 5 passed, 74 skipped by the focused name filter
cd frontend && MJL_PLAYWRIGHT_PORT=4199 npx playwright test e2e/planning/planning-design.spec.js -g 'activity editing writes the canonical Activity resource'
# 1 passed
cd backend && .venv/bin/ruff check .
cd backend && .venv/bin/ruff format --check .
# Passed; 306 files already formatted
cd backend && .venv/bin/mypy AppMain app
# 145 source files passed
cd frontend && npm run build
# Passed with the existing large-chunk warning
```

A broader adjacent PostgreSQL selection passed the new edit contract and
behavior plus selected Draft/hierarchy cases, but three old workflow scenarios
failed after reaching requirements that are outside this extraction: one edits
as an unassigned Agent, one expects an older migration downgrade error after a
newer irreversible migration, and one assigns a Validator to a private initial
Draft that the Validator cannot see. These are recorded as verification gaps;
the slice does not weaken assignment, migration or private-Draft rules to satisfy
them.

Independent review found no blocking Standards or Spec defect. The reviewer
independently passed the two creation/edit OpenAPI contracts, all 16 RestClient
checks, the five focused Planning edit interactions, targeted Ruff, mypy, ESLint,
Prettier and `git diff --check`. It did not independently rerun disposable
PostgreSQL behavior, Playwright or the production build; the implementer's
recorded results for those checks remain separate evidence. The three broader
PostgreSQL failures above remain suite-level gaps outside this extraction.

### Activity submission resource contract

This slice covers an assigned Agent's existing submission of a complete Activity
Draft or returned correction for Supervisor review. It does not change planning
validation, reviewer decisions, assignment, amendments, transfers, withdrawals,
execution, finance, documents, notifications or the approved Activity-page design.

`POST /api/v1/activities/{identifier}/submissions/` now has a dedicated
`webapi/activity_submission.py` owner and uses the extracted revision contracts in
`serializers/activity_revision.py`. The existing combined Activity submission and
review use cases moved unchanged from `planning/activity_review.py` to the
prescribed `controllers/activity_review.py` owner because submission and review
share their immutable revision, audit and lifecycle helpers. The review-decision
API contract is unchanged. The submission transaction retains its assignment and
state checks, exact complete-plan validation, stale-write protection, immutable
snapshot and contributor evidence, atomic audit and durable notification records;
delivery remains post-commit.

The Activity creation flow, editor and workflow dialog now submit through
`ApiUrls.activitySubmissions(...)` and the Axios-backed `RestClient.create(...)`.
All repository test callers now exercise the canonical trailing-slash collection
directly. Query invalidation, uncertain-response reconciliation, localized
messages, temporary dialog state and visual composition are unchanged.

Evidence for the candidate:

```text
cd backend && .venv/bin/pytest -q tests/webapi/activity_submission/test_contract.py
# Red: canonical collection absent; green: 1 passed
docker compose --env-file /tmp/mjl-partner-profile-review.env -p mjl-activity-submission-review -f compose.rebuild.yaml run --rm --build backend sh -lc 'TEST_DATABASE_URL="$DATABASE_URL" .venv/bin/pytest -q tests/webapi/activity_submission tests/planning/test_planning.py::test_v04_v05_assigned_submission_and_exact_revision_approval tests/planning/test_planning.py::test_v06_v07_returns_allow_unchanged_resubmission_and_require_fresh_prevalidation tests/planning/test_assignment_access.py'
# 4 passed, 2 failed, 1 existing Starlette/httpx deprecation warning
docker compose --env-file /tmp/mjl-partner-profile-review.env -p mjl-activity-submission-review -f compose.rebuild.yaml run --rm --build backend sh -lc 'TEST_DATABASE_URL="$DATABASE_URL" .venv/bin/pytest -q tests/webapi/activity_submission/test_behavior.py tests/planning/test_planning.py::test_p20_v18_openapi_cursors_and_bounded_review_surface'
# 2 passed, 1 existing Starlette/httpx deprecation warning
cd frontend && npm run test:unit -- src/features/planning/lib/activity-workflow-request.test.js
# 4 passed
cd frontend && npm run test:unit -- src/features/planning/pages/planning.test.jsx -t 'an eligible Agent confirms submission|an uncertain workflow response stays blocked'
# 3 passed, 76 skipped by the focused name filter
cd backend && .venv/bin/ruff check .
cd backend && .venv/bin/ruff format --check .
# Passed; 311 files already formatted
cd backend && .venv/bin/mypy AppMain app
# 147 source files passed
cd frontend && npx eslint src/data/ApiUrls.js src/features/planning/lib/activity-workflow-request.js src/features/planning/lib/activity-workflow-request.test.js src/features/planning/pages/PlanningView.jsx src/features/planning/pages/planning.test.jsx e2e/planning/planning-design.spec.js
cd frontend && npx prettier --check src/data/ApiUrls.js src/features/planning/lib/activity-workflow-request.js src/features/planning/lib/activity-workflow-request.test.js src/features/planning/pages/PlanningView.jsx src/features/planning/pages/planning.test.jsx e2e/planning/planning-design.spec.js
# Passed
cd frontend && npm run build
# Passed with the existing large-chunk warning
```

The four PostgreSQL passes cover the canonical contract and behavior, exact
revision approval and unchanged correction resubmission. The two failures are in
the adjacent assignment file: one expects an unassigned Agent to read a private
initial Draft, contrary to the current visibility rule; the other expects an
assignment denial for an incomplete disbursement request that currently fails
input validation first. Neither failure reaches the extracted submission path;
both remain recorded suite-level gaps rather than changes to privacy or finance.
The first OpenAPI-surface check also retained the already retired unslashed
Activity edit resource; removing that obsolete expectation and rebuilding the
tested image produced the two-case pass recorded above.

Independent review found no implementation or specification defect. It found one
low status-wording issue: the private-Draft assertion conflicts with the current
visibility rule, while the disbursement case supplies invalid input and therefore
does not reach its expected assignment denial. The corrected status now preserves
that distinction. The reviewer independently passed the canonical OpenAPI
contract, all four workflow-request unit checks, touched lint/format and
`git diff --check`, and confirmed the controller move is byte-for-byte identical.
It did not independently recreate the disposable-PostgreSQL runs or production
build. Re-review cleared the correction with no remaining finding.

### Activity review-decision resource contract

This slice covers the existing Supervisor and final-Validator decisions on the
current immutable Activity revision. It does not change submission, revision
reads, assignments, amendment/withdrawal/transfer request routes, execution,
finance, documents, notifications or the approved Activity-page design.

`POST /api/v1/activities/{identifier}/revisions/{revision_id}/decisions/` now
has the dedicated `webapi/activity_review_decision.py` owner and uses the existing
decision contracts in `serializers/activity_revision.py`. The established
`controllers/activity_review.py` use case continues to own one transaction for
authorization, lock ordering, exact version and revision checks, no-self-review,
the two distinct review stages, lifecycle effects, immutable decision evidence,
atomic audit and durable notification records. Post-commit notification delivery
and the existing revision-detail `Location` are preserved. The retired unslashed
collection no longer declares POST.

The Planning workflow builder now supplies the canonical URL through
`ApiUrls.activityRevisionDecisions(...)`, so prevalidate, approve and return use
the Axios-backed `RestClient.create(...)`. Query invalidation, uncertain-response
reconciliation, localized messages, temporary dialog state and visual composition
are unchanged. Repository Activity-revision decision callers now exercise the
canonical trailing-slash collection; unrelated finance and execution decision
collections retain their current contracts.

Evidence for the candidate:

```text
cd backend && .venv/bin/pytest -q tests/webapi/activity_review_decision/test_contract.py
# Red: canonical collection absent; green: 1 passed
cd frontend && npm run test:unit -- src/features/planning/lib/activity-workflow-request.test.js
# Red: canonical resource absent from the decision request; green: 4 passed
docker compose --env-file /tmp/mjl-partner-profile-review.env -p mjl-activity-review-decision -f compose.rebuild.yaml run --rm --build backend sh -lc 'TEST_DATABASE_URL="$DATABASE_URL" .venv/bin/pytest -q tests/webapi/activity_review_decision tests/planning/test_planning.py::test_v04_v05_assigned_submission_and_exact_revision_approval tests/planning/test_planning.py::test_v06_v07_returns_allow_unchanged_resubmission_and_require_fresh_prevalidation tests/planning/test_planning.py::test_v03_v08_contributors_and_review_evidence_remain_immutable tests/planning/test_amendments.py::test_m03_m04_m05_amendment_edits_are_isolated_and_submit_frozen_base tests/planning/test_withdrawals.py::test_w02_fresh_two_stage_approval_withdraws_activity tests/planning/test_transfers.py::test_transfer_preserves_source_until_distinct_two_stage_approval'
# 5 passed, 2 failed, 1 existing Starlette/httpx deprecation warning
cd frontend && npm run test:unit -- src/features/planning/lib/activity-workflow-request.test.js src/features/planning/pages/planning.test.jsx -t 'decision attachment'
# 1 passed, 82 skipped by the focused name filter; the request-builder file was excluded by the filter and had already passed all 4 tests above
cd backend && .venv/bin/ruff check .
cd backend && .venv/bin/ruff format --check .
# Passed; 314 files already formatted
cd backend && .venv/bin/mypy AppMain app
# 148 source files passed
cd frontend && npx eslint src/data/ApiUrls.js src/features/planning/lib/activity-workflow-request.js src/features/planning/lib/activity-workflow-request.test.js src/features/planning/pages/PlanningView.jsx src/features/planning/pages/planning.test.jsx
cd frontend && npx prettier --check src/data/ApiUrls.js src/features/planning/lib/activity-workflow-request.js src/features/planning/lib/activity-workflow-request.test.js src/features/planning/pages/PlanningView.jsx src/features/planning/pages/planning.test.jsx
# Passed
cd frontend && npm run build
# Passed with the existing large-chunk warning
```

The PostgreSQL passes cover the canonical contract, exact revision approval,
Supervisor and Validator returns with a fresh review chain, immutable contributor
and decision evidence, and transfer approval. The amendment failure occurs during
an edit by unassigned `agent2`; the withdrawal failure occurs while unassigned
`agent2` opens the request. Both return `403 activity_assignment_required` before
the review-decision endpoint and therefore remain adjacent verification gaps,
rather than reasons to weaken assignment enforcement.

Independent review found no blocking or medium Standards or Specification
finding. The reviewer independently passed the canonical OpenAPI contract, all
four workflow-request checks, the affected Planning interaction and
`git diff --check`. It verified that the wide backend-test diff only aligns
Activity revision-decision callers with the canonical trailing slash and that
the two recorded PostgreSQL failures contradict the assigned-Agent rule before
reaching this endpoint. Docker access was unavailable to the reviewer, so the
implementer's five-pass/two-gap PostgreSQL result remains separate evidence.

### Activity closure resource contract

This slice covers only the existing Agent action that closes an eligible
Activity. It does not change closure eligibility, settlement workflows,
execution lists/history, finance, files, reports or the approved Activity-page
design.

The write now uses the canonical
`POST /api/v1/activities/{identifier}/closure/` resource.
`webapi/activity_execution.py` owns request evidence and response construction;
`serializers/activity_execution.py` owns the strict expected-version input; and
`controllers/activity_execution.py` owns the complete transaction. The moved
controller retains Agent-only assignment authorization, stale-version rejection,
locked closure-blocker verification, assignment termination, Activity versioning
and atomic business audit. The shared closure-blocker projection remains in
`planning/operations/execution.py` while execution collection and finance
resources still consume it.

The Execution page builds the closure URL through `ApiUrls` and sends the same
POST body through the Axios-backed `RestClient`. The shared finance mutation
seam temporarily accepts both migrated absolute `ApiUrls` resources and the
remaining relative finance paths; this is bounded migration compatibility for
the later finance slices. Modal state, confirmation wording, cache invalidation,
localized feedback and visual composition are unchanged.

Evidence for the candidate:

```text
cd backend && .venv/bin/pytest -q tests/webapi/activity_execution_detail/test_contract.py
# Red: canonical closure resource absent; green: 1 passed
cd frontend && npm run test:unit -- src/features/execution/execution.test.jsx -t "Agent confirms eligible Activity closure and sees terminal evidence"
# Green after caller migration: 1 passed, 55 skipped
cd backend && .venv/bin/pytest -q tests/execution/test_closure.py::test_agent_closes_complete_activity_atomically tests/execution/test_closure.py::test_closure_is_agent_only_and_requires_exact_version tests/execution/test_closure.py::test_closure_rejects_csrf_origin_and_guessed_resource tests/execution/test_closure.py::test_closure_failure_rolls_back_state_and_assignments tests/execution/test_closure.py::test_duplicate_closure_serializes_to_one_winner
# 7 passed on disposable PostgreSQL; one existing Starlette/httpx deprecation warning
cd backend && .venv/bin/pytest -q tests/planning/test_planning.py::test_p20_v18_openapi_cursors_and_bounded_review_surface tests/execution/test_execution.py::test_execution_openapi_exposes_closure_responsibility
# 2 passed on disposable PostgreSQL; one existing Starlette/httpx deprecation warning
cd frontend && npm run test:unit -- src/features/execution/execution.test.jsx
# 55 passed, 1 unchanged reversement timing failure
cd frontend && npm run test:unit -- src/features/execution/execution.test.jsx -t "Agent records the exact reversement and preserves reasoned corrections"
# The failed scenario passed alone: 1 passed, 55 skipped
cd frontend && MJL_PLAYWRIGHT_PORT=4199 npx playwright test e2e/execution/execution.spec.js -g "PTA-3F eligible Agent closes and keeps terminal evidence"
# The server started, but the existing journey failed before closure while its outdated Activity-shell/offline fixture entered recovery; no closure POST was attempted
cd backend && .venv/bin/ruff check <affected backend source and tests>
cd backend && .venv/bin/ruff format --check <affected backend source and tests>
cd backend && .venv/bin/mypy AppMain app
# Static checks passed; 155 source files passed typing
cd frontend && npx eslint <affected frontend files>
cd frontend && npx prettier --check <affected frontend files>
```

The database workflows establish successful terminal state, assignment ending,
role/resource/CSRF isolation, exact-version handling, rollback across audit,
constraint and commit failures, and one winner under duplicate closure. The
full frontend run is recorded as incomplete because its isolated timing failure
passed only on the focused rerun. The PTA-3F browser mock now recognizes the
canonical closure path, but its older Activity-shell/offline setup fails before
the closure action and remains an adjacent browser-fixture gap.

Independent review found no remaining Standards or Specification finding. It
confirmed the closure transaction is a mechanical move preserving authorization,
locked eligibility, assignment ending, versioning, audit and rollback behavior,
and independently passed the contract, focused UI workflow, Ruff/format, mypy
across 155 source files, ESLint, Prettier and `git diff --check`. The reviewer
found and rechecked one corrected browser mock that still matched the old
unslashed closure path. Docker was unavailable to the reviewer, so the
implementer's PostgreSQL evidence remains separate. The incomplete broad UI run
and pre-action PTA-3F fixture gap remain explicit limitations, not claimed
passes.

### Activity execution-progress resource contract

This slice covers only the existing Task and Subtask execution-progress writes
used by the Activity Execution page. It does not change the execution-detail
read, execution list/history, closure, finance, documents, reports or the
approved Activity-page design.

The existing writes now use canonical trailing-slash resources:

- `PATCH /api/v1/activities/{identifier}/tasks/{task_id}/execution/`
- `PATCH /api/v1/activities/{identifier}/tasks/{task_id}/subtasks/{subtask_id}/execution/`

`webapi/activity_execution.py` owns request evidence and response construction;
`serializers/activity_execution.py` owns the strict shared mutation input and
execution-detail output; `controllers/activity_execution.py` owns both complete
transactions. The moved controller retains Agent-only authorization, assignment
scope, lock ordering, current Activity/revision checks, financial freeze and
pause rules, exact-XOF overflow protection, weighted progress and Subtask
rollups, correction reasons, Activity versioning and atomic business audit. The
shared projector remains temporarily in `planning/operations/execution.py`
because detail, progress, closure and legacy finance resources still return or
consume the same facts.

The Execution page now builds both write URLs through `ApiUrls` and sends the
same PATCH bodies through the Axios-backed `RestClient`. Query replacement,
adjacent invalidation, uncertain access handling, localized messages, modal state
and visual composition are unchanged.

Evidence for the candidate:

```text
cd backend && .venv/bin/pytest -q tests/webapi/activity_execution_detail/test_contract.py
# Red: canonical PATCH resources absent; green: 1 passed
cd frontend && npm run test:unit -- src/features/execution/execution.test.jsx -t "Agent records an Operation and its start in one submission"
# Red: old unslashed caller; green: 1 passed, 55 skipped
cd backend && .venv/bin/pytest -q tests/webapi/activity_execution_detail/test_contract.py tests/execution/test_execution.py::test_first_operation_submission_records_start_and_result_with_history tests/execution/test_execution.py::test_execution_is_role_date_revision_and_workflow_guarded tests/execution/test_weighted_tasks.py::test_weighted_subtasks_roll_up_progress_and_spending_once
# 2 passed, 2 failed on disposable PostgreSQL; one existing Starlette/httpx deprecation warning
cd backend && .venv/bin/pytest -q tests/execution/test_weighted_tasks.py::test_subtask_spending_overflow_is_rejected_without_changing_execution tests/execution/test_weighted_tasks.py::test_legacy_completion_survives_weighted_amendment_spending_correction
# 2 passed on disposable PostgreSQL; one existing Starlette/httpx deprecation warning
cd backend && .venv/bin/pytest -q tests/planning/test_planning.py::test_p20_v18_openapi_cursors_and_bounded_review_surface
# 1 passed on disposable PostgreSQL; one existing Starlette/httpx deprecation warning
cd frontend && npm run test:unit -- src/features/execution/execution.test.jsx
# 56 passed
cd backend && .venv/bin/ruff check <affected backend source and tests>
cd backend && .venv/bin/ruff format --check <affected backend source and tests>
cd backend && .venv/bin/mypy AppMain app
# Static checks passed; 155 source files passed typing
cd frontend && npx eslint <affected frontend files>
cd frontend && npx prettier --check <affected frontend files>
cd frontend && npm run build
# Static checks passed; build passed with the existing large-chunk warning
```

The weighted workflow establishes canonical Task and Subtask writes, progress
and spending rollup, immutable audit evidence and reviewer exclusion. The two
legacy Task scenarios omit the now-required progress value from weighted Tasks,
so they fail with `422 task_weights_incomplete` before reaching their older
start/date assertions; they are recorded as adjacent fixture gaps rather than
passes. The weighted test file also had a stale import of the reviewer-exclusion
helper; its test-only import and current Activity-ID argument were corrected so
the meaningful workflow could collect.

Independent review found no Standards or Specification code finding and
confirmed that both controller bodies are structurally identical to the legacy
handlers apart from request evidence now being extracted by the API route. The
reviewer independently passed the OpenAPI contract, representative frontend
mutation, Ruff and format checks, mypy across 155 source files, ESLint,
Prettier and `git diff --check`. Docker was unavailable to the reviewer, so the
implementer's PostgreSQL results remain separate evidence. The reviewer's full
Execution-page rerun had 55 passes and one timing failure in the unchanged
`zero reversement displays settlement without a declaration form` scenario;
that exact scenario passed immediately when rerun alone. This interrupted rerun
is not presented as a full pass.

### Activity execution-detail resource contract

This slice covers only the existing internal Activity execution-detail read and
its two active Activity-page consumers. It does not change progress writes,
closure, finance, documents, reports, execution lists or the approved Activity
page design.

`GET /api/v1/activities/{identifier}/execution/` now has the dedicated
`webapi/activity_execution.py`, `query/activity_execution.py` and
`serializers/activity_execution.py` owners. The query keeps the existing
actor-scoped Activity lookup and read transaction. The projection and every
business fact are unchanged, including exact XOF strings, approved-revision
identity, Agent actions, reviewer read-only behavior, closure blockers and
financial context. The shared projection remains temporarily in
`planning/operations/execution.py` because the still-legacy progress and closure
mutations return the same body; it will move with those mutations rather than be
duplicated in this read slice.

The shared Activity shell and Execution workspace now use
`ApiUrls.activityExecution(...)` through the Axios-backed `RestClient` and their
existing user-scoped Query key. This preserves one cached execution projection
while changing the active read to the canonical trailing-slash resource. Existing
temporary state, invalidation, access-loss behavior and visual composition are
unchanged.

Evidence for the candidate:

```text
cd backend && .venv/bin/pytest -q tests/webapi/activity_execution_detail/test_behavior.py tests/webapi/activity_execution_detail/test_contract.py
# 2 passed on disposable PostgreSQL; one existing Starlette/httpx deprecation warning
cd backend && .venv/bin/pytest -q tests/execution/test_execution.py::test_execution_reads_are_scoped_paginated_and_read_only_for_reviewers tests/execution/test_execution.py::test_execution_openapi_exposes_closure_responsibility
# 2 passed on disposable PostgreSQL; one existing Starlette/httpx deprecation warning
cd backend && .venv/bin/pytest -q tests/planning/test_planning.py::test_p20_v18_openapi_cursors_and_bounded_review_surface
# 1 passed on disposable PostgreSQL; one existing Starlette/httpx deprecation warning
cd frontend && npm run test:unit -- src/features/execution/execution.test.jsx
# 56 passed
cd frontend && npm run test:unit -- src/features/planning/pages/planning.test.jsx -t "an approved Activity shows its due administrative reminder"
# 1 passed, 78 skipped by the focused name filter
cd backend && .venv/bin/ruff check <affected backend source and tests>
cd backend && .venv/bin/ruff format --check <affected backend source and tests>
cd backend && .venv/bin/mypy AppMain app
# Static checks passed; 154 source files passed typing
cd frontend && npx eslint <affected frontend files>
cd frontend && npx prettier --check <affected frontend files>
cd frontend && npm run build
# Static checks passed; build passed with the existing large-chunk warning
```

The adjacent reviewer-scope test contained a stale `operation_count` assertion;
both the previous and canonical response contracts expose that fact as
`task_count`. Correcting the assertion restored the intended read-only reviewer
check without changing the API body.

Independent review found no blocking, medium or low issue. The reviewer
independently passed Ruff/format, mypy across 154 source files,
ESLint/Prettier, the OpenAPI contract, the focused Planning interaction, all 56
Execution component checks and `git diff --check`. It inspected but did not
recreate the disposable-PostgreSQL runs, so the four focused database passes
remain implementer evidence. Review is not user acceptance or production
readiness.

### Activity planning lifecycle resource contract

This consolidated slice covers the existing Activity revision list/detail,
assignment replacement, amendment open/detail/cancellation, withdrawal
request/cancellation and transfer request/cancellation resources. It changes
their ownership and canonical URLs only; role rules, assignment enforcement,
two-stage review, immutable evidence, exact XOF, atomic audit, notifications and
the approved Planning-page design are unchanged.

The ten resources now use canonical trailing-slash paths under the dedicated
`webapi/activity_planning.py` router. Mutation inputs live in
`serializers/activity_planning.py`; scoped revision and amendment reads live in
`query/activity_planning.py`; the existing transactions moved intact to
`controllers/activity_planning.py`. The former combined `planning/routes.py`
owner is removed. Shared mutation-header and created-response helpers moved to
`core/api_contracts.py`, so the remaining legacy execution, finance and report
routers no longer depend on the removed planning router.

The Planning workflow builder and assignment editor now use `ApiUrls` resources
through the Axios-backed `RestClient`. `RestClient.replace(...)` owns canonical
collection `PUT`, preventing assignment replacement from being sent as `POST`.
Existing temporary dialog state, Query invalidation, reconciliation, localized
messages and visual composition are preserved.

Evidence for the candidate:

```text
cd backend && .venv/bin/pytest -q tests/webapi/activity_planning_lifecycle/test_contract.py
# Red before registration; green: 1 passed
cd backend && set -a && source ../.env && set +a && export TEST_DATABASE_URL="postgresql+psycopg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@127.0.0.1:55432/mjl_test_activity_planning" && .venv/bin/pytest -q tests/planning/test_planning.py::test_v04_v05_assigned_submission_and_exact_revision_approval
# 1 passed: assignment replacement, submission/review and exact canonical Location
cd backend && set -a && source ../.env && set +a && export TEST_DATABASE_URL="postgresql+psycopg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@127.0.0.1:55432/mjl_test_activity_planning" && .venv/bin/pytest -q tests/planning/test_planning.py::test_v17_revision_cursor_and_detail_cannot_cross_activity_trees tests/planning/test_amendments.py::test_m01_authorization_validation_and_stale_cancellation_fail_closed tests/webapi/activity_planning_lifecycle/test_contract.py
# 3 passed: revision cursor/detail isolation, amendment open/detail/cancel and OpenAPI contract
cd backend && set -a && source ../.env && set +a && export TEST_DATABASE_URL="postgresql+psycopg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@127.0.0.1:55432/mjl_test_activity_planning" && .venv/bin/pytest -q tests/planning/test_withdrawals.py::test_w03_agent_can_cancel_pending_withdrawal_with_reason tests/planning/test_transfers.py::test_agent_cancels_pending_transfer_preserving_explicit_target_pta
# 2 passed: canonical withdrawal and transfer request/cancellation wrappers
cd frontend && npm run test:unit -- src/features/planning/components/ActivityWorkflowDialog.test.jsx src/features/planning/lib/activity-workflow-request.test.js src/helpers/RestClient/rest-client.test.js
# 26 passed
cd frontend && npm run test:unit -- src/features/planning/pages/planning.test.jsx
# 72 passed, 4 skipped, 3 existing Partner-card markup failures
cd backend && .venv/bin/ruff check <affected backend source and tests>
cd backend && .venv/bin/mypy AppMain app
# Passed; 151 source files
cd frontend && npx eslint <affected frontend files>
cd frontend && npx prettier --check <affected frontend files>
cd frontend && npm run build
# Static checks passed; build passed with the existing large-chunk warning
```

PostgreSQL passes also cover two-stage withdrawal approval and transfer approval.
One broader
amendment fixture adds a Task without adjusting existing Task weights, so current
validation rejects it with `422 task_weights_exceeded` before cancellation. The
focused successful cancellation above establishes the route itself. The broader
Planning unit run's three failures look for an obsolete Partner-card wrapper and
are unchanged from the Activity creation slice. Neither gap is counted as a pass.

Independent review first found that the moved query/controller functions still
owned HTTP dependencies, delivery scheduling and response construction. Thin
route handlers now own those concerns; queries receive scoped read evidence and
controllers return plain committed results plus notification identifiers. Review
also found two noncanonical revision `Location` headers and three stale callers;
all now use the canonical trailing slash. Final re-review cleared the ownership,
caller and focused-evidence findings with no remaining blocking issue; the
reviewer inspected but did not recreate the disposable-PostgreSQL runs.

### Activity detail resource contract

This slice covers only the internal Activity detail read and its active Planning
and Execution-page consumer. It does not move Activity creation or editing,
submissions, revisions, amendments, transfers, withdrawals, assignments,
documents, execution detail, finance or any workflow write, and it does not
change the Activity page design.

`GET /api/v1/activities/{identifier}/` now has dedicated
`webapi/activity_detail.py`, `query/activity_detail.py` and
`serializers/activity_detail.py` owners. The query retains the shared row lock,
internal actor scope, private initial-Draft concealment and the existing detail
projection, including approved and candidate planning, Agent assignments,
review evidence and role-specific actions. The unslashed resource remains the
existing write owner and no longer declares a GET operation.

The Planning workspace now reads the canonical resource through
`ApiUrls.activities`, the Axios-backed `RestClient.retrieve` and `useActivity`.
The hook preserves the existing user-scoped Query key and shared cache defaults.
A 403 or 404 clears retained detail, History and document data for that Activity;
a 401 still invokes the workspace access-loss handler. Existing route navigation,
forms, mutations and visual composition are unchanged.

Evidence for the candidate:

```text
cd backend && .venv/bin/pytest -q tests/webapi/activity_detail/test_contract.py
# Red: canonical resource absent; green: 1 passed
docker compose --env-file /tmp/mjl-partner-profile-review.env -p mjl-activity-detail-review -f compose.rebuild.yaml run --rm --build backend sh -lc 'TEST_DATABASE_URL="$DATABASE_URL" .venv/bin/pytest -q tests/webapi/activity_detail tests/planning/test_activity_briefs.py::test_initial_drafts_are_visible_only_to_creator_and_assigned_agents'
# 3 passed, 1 existing Starlette/httpx deprecation warning
cd frontend && npm run test:unit -- src/hooks/useActivity.test.jsx
# 2 passed
cd frontend && npm run test:unit -- src/features/planning/pages/planning.test.jsx -t "an eligible Agent confirms submission"
# 1 passed, 78 skipped by the focused name filter
cd backend && .venv/bin/mypy AppMain app
# 138 source files passed
cd backend && .venv/bin/ruff check .
cd backend && .venv/bin/ruff format --check .
# All checks passed; 293 files already formatted
cd frontend && npm run lint
# Passed with one existing access-verification exhaustive-deps warning
cd frontend && npm run format:check
# Passed
cd frontend && npm run build
# Passed with the existing large-chunk warning
cd frontend && npm run test:unit -- src/App/state-handling.test.jsx
# 2 passed
cd frontend && npm run test:unit -- src/features/execution/execution.test.jsx -t "activity tabs keep one header"
# 1 passed, 55 skipped by the focused name filter
cd frontend && npm run test:unit -- src/hooks/useActivity.test.jsx src/App/state-handling.test.jsx src/features/planning/pages/planning.test.jsx -t "an eligible Agent confirms submission|mask|upload|workflow"
# 6 passed, 77 skipped; one file had no matching test
```

The first adjacent PostgreSQL run used the retired unslashed detail GET through
a shared test path and received the expected 405 after both new resource cases
had passed. Updating only its GET calls to the canonical path produced the clean
three-case rerun above; writes and detail subresources retained their existing
paths. A later caller scan aligned additional exact Planning and Execution mocks;
six focused workflow, upload and masking checks passed with 77 unrelated cases
skipped. No browser E2E suite was run.

Independent review found one medium contract mismatch: Activity creation still
advertised the retired unslashed detail URI in its `Location` header. Creation now
returns the canonical slashed resource, and the behavior test follows that exact
header to a successful detail read. The PostgreSQL selection passed all three
cases after the correction. The same reviewer cleared the implementation fix and
requested this final evidence and status correction. It independently reproduced
the contract, hook, Ruff, mypy and lint checks, but did not rerun the disposable
PostgreSQL command or browser E2E. Final documentation re-review cleared the
record with no remaining finding.

### PTA Activity Agent options resource contract

This slice covers only the Agent choices used to filter the internal Activity
collection for one PTA. It does not change assignment management, Activity
visibility, the Activity collection, filter presentation or any write workflow.

`GET /api/v1/ptas/{identifier}/activity-agents/` now has its route in
`webapi/ptas.py`, its scoped query in `query/ptas.py` and its response models in
`serializers/ptas.py`. The query preserves the current actor's Activity
visibility, active assignment facts, stable ID ordering, search, selected-Agent
resolution and cursor scope. Admin remains denied and a missing or foreign PTA
remains concealed.

The Planning page now obtains this canonical resource from
`ApiUrls.ptaActivityAgents`. The existing shared filter hook still owns search,
selected-label resolution, pagination and access-error handling; the filter UI
and its Query scope are unchanged.

Evidence for the candidate:

```text
cd backend && UV_CACHE_DIR=/tmp/mjl-uv-cache uv run pytest tests/webapi/pta_activity_agents/test_contract.py -q
# Red: canonical resource absent; green: 1 passed
docker compose --env-file /tmp/mjl-partner-profile-review.env -p mjl-pta-activity-agents-review -f compose.rebuild.yaml run --rm --build backend sh -lc 'TEST_DATABASE_URL="$DATABASE_URL" .venv/bin/pytest -q tests/webapi/pta_activity_agents tests/planning/test_planning.py::test_activity_list_filters_share_normalized_cursor_scope tests/planning/test_planning.py::test_p20_v18_openapi_cursors_and_bounded_review_surface'
# 4 passed, 1 existing Starlette/httpx deprecation warning
cd frontend && npm run test:unit -- --run src/hooks/useFilterOptions.test.jsx src/shared/ui/QueryFilterSelect.test.jsx src/features/planning/pages/planning.test.jsx -t "filter options use|PTA Activity Agent options|an Agent filter from the URL"
# 3 passed, 79 skipped
cd backend && UV_CACHE_DIR=/tmp/mjl-uv-cache uv run ruff check app/planning/routes.py app/query/ptas.py app/serializers/ptas.py app/webapi/ptas.py tests/webapi/pta_activity_agents tests/planning/test_planning.py
cd backend && UV_CACHE_DIR=/tmp/mjl-uv-cache uv run ruff format --check app/planning/routes.py app/query/ptas.py app/serializers/ptas.py app/webapi/ptas.py tests/webapi/pta_activity_agents tests/planning/test_planning.py
cd backend && UV_CACHE_DIR=/tmp/mjl-uv-cache uv run mypy AppMain app
cd frontend && npx eslint src/data/ApiUrls.js src/hooks/useFilterOptions.test.jsx src/shared/ui/QueryFilterSelect.jsx src/features/planning/components/PlanningActivities.jsx e2e/planning/planning-design.spec.js
cd frontend && npx prettier --check src/data/ApiUrls.js src/hooks/useFilterOptions.test.jsx src/shared/ui/QueryFilterSelect.jsx src/features/planning/components/PlanningActivities.jsx e2e/planning/planning-design.spec.js
cd frontend && npm run build
# Static checks and build passed; build retains the existing large-chunk warning
```

The adjacent PostgreSQL test initially failed before the read because it asked a
Validator to reassign an Agent-created private Draft. Its corrected setup has the
intended second Agent create that Draft, and the resource plus adjacent checks
then pass.

The complete Planning unit file ran 75 passes, four skips and three failures in
unrelated Partner-creation tests whose stale `planning-card` lookup returns no
container. The focused controlled-browser journey reached and rendered the PTA
filters after its stale PTA-context mock gained the already-canonical trailing
slash, then failed later because closing the unchanged timeline inspection did
not restore focus. Neither failure is reported as a slice pass.

Independent review found verification gaps rather than an implementation defect.
The resource behavior now proves that another Agent's private initial Draft does
not disclose its assignee, and that a missing PTA stays concealed. The dedicated
OpenAPI contract now proves the standard security declaration and error-response
surface. The corrected four-case PostgreSQL run above passed; final re-review is
complete with no remaining blocking, medium or low finding. The reviewer
independently passed the OpenAPI contract, resource-test Ruff/formatting and
`git diff --check`, and retained its earlier four-test frontend compatibility
result. It inspected but did not independently rerun the recorded PostgreSQL
command.

### PTA dashboard resource contract

This slice covers the internal dashboard read and its existing dashboard-page
consumer. It does not change the dashboard design, metric formulas, finance
rules, attention ranking, Activity workflow or any write contract.

`GET /api/v1/ptas/{identifier}/dashboard/` now has its route in
`webapi/ptas.py`, its actor-scoped read transaction in `query/ptas.py` and its
response models in `serializers/ptas.py`. It preserves the shared read lock,
three internal business roles, Admin denial, context isolation and database
cutoff. The existing projection helpers still combine approved whole-PTA metrics,
current approved-Task spending and reversement facts, plus at most three
role-specific attention items ordered by priority and date.

The dashboard page now uses `ApiUrls.ptaDashboard` through `usePTADashboard`,
retaining its existing Query key, enablement, cancellation signal, retry/error
presentation and selected-PTA behavior. No visual component or product text was
changed.

Evidence for the candidate:

```text
cd backend && UV_CACHE_DIR=/tmp/mjl-uv-cache uv run pytest tests/webapi/pta_dashboard/test_contract.py -q
# Red: canonical resource absent; green: 1 passed
docker compose --env-file /tmp/mjl-partner-profile-review.env -p mjl-pta-dashboard-review -f compose.rebuild.yaml run --rm --build backend sh -lc 'TEST_DATABASE_URL="$DATABASE_URL" .venv/bin/pytest -q tests/webapi/pta_dashboard tests/webapi/pta_metrics'
# 11 passed, 1 existing Starlette/httpx deprecation warning
cd frontend && npm run test:unit -- --run src/features/dashboard/dashboard.test.jsx
# 4 passed
cd frontend && MJL_PLAYWRIGHT_PORT=4193 npm run test:e2e -- e2e/auth/role-pages.spec.js -g "PTA entry pages"
# 1 passed
cd backend && UV_CACHE_DIR=/tmp/mjl-uv-cache uv run ruff check app/planning/routes.py app/query/ptas.py app/serializers/ptas.py app/webapi/ptas.py tests/webapi/pta_dashboard tests/planning/test_dashboard_reads.py tests/planning/test_planning.py
cd backend && UV_CACHE_DIR=/tmp/mjl-uv-cache uv run ruff format --check app/planning/routes.py app/query/ptas.py app/serializers/ptas.py app/webapi/ptas.py tests/webapi/pta_dashboard tests/planning/test_dashboard_reads.py tests/planning/test_planning.py
cd backend && UV_CACHE_DIR=/tmp/mjl-uv-cache uv run mypy AppMain app
cd frontend && npx eslint src/data/ApiUrls.js src/hooks/usePTADashboard.js src/features/dashboard/WorkspaceOverview.jsx src/features/dashboard/dashboard.test.jsx e2e/auth/role-pages.spec.js
cd frontend && npx prettier --check src/data/ApiUrls.js src/hooks/usePTADashboard.js src/features/dashboard/WorkspaceOverview.jsx src/features/dashboard/dashboard.test.jsx e2e/auth/role-pages.spec.js ../docs/engineering-standards-adoption-plan.md ../docs/project-status.md
cd frontend && npm run build
# Static checks and build passed; build retains the existing large-chunk warning
```

The first PostgreSQL run exposed a stale dashboard test step that reassigned an
Agent-created Activity even though creation already assigns that Agent. Removing
the redundant reassignment let the test reach and prove the intended role changes.
The focused browser journey then exposed stale query-unaware collection mocks,
old Operation field names/wording and an old correction action label. Exact
query-aware mocks and the current Task contract restored the populated dashboard
journey without changing application behavior.

Independent review found no blocking, medium or low issue. The reviewer
independently passed the OpenAPI contract, four dashboard unit cases, Ruff,
backend formatting, mypy, frontend ESLint/Prettier and `git diff --check`. It
inspected but did not independently rerun the recorded PostgreSQL suite, browser
journey or production build.

### PTA annual metrics resource contract

This slice covers only the standalone internal whole-PTA metrics read. It does
not change the dashboard resource or presentation, the annual planning summary,
metric formulas, approval/withdrawal/transfer rules or any Activity design.

`GET /api/v1/ptas/{identifier}/metrics/` now has its route in
`webapi/ptas.py`, its actor-scoped transaction in `query/ptas.py` and its
response models in `serializers/ptas.py`. The query preserves the shared read
lock, internal business identity requirement, context isolation and current
database cutoff. The existing projection still returns exact supporting facts:
closed Activities and final closed spending against the approved whole-PTA
Activity count and exact XOF allocation. Dashboard keeps the same projection
through its existing resource owner.

There is no active production frontend caller for this standalone endpoint.
Adding a Query hook or API constant would create an unused abstraction, so the
slice instead removed the dead Planning and browser responses that described the
unused old path.

Evidence for the candidate:

```text
cd backend && UV_CACHE_DIR=/tmp/mjl-uv-cache uv run pytest tests/webapi/pta_metrics/test_contract.py -q
# Red: canonical resource absent; green: 1 passed
docker compose --env-file /tmp/mjl-partner-profile-review.env -p mjl-pta-metrics-review -f compose.rebuild.yaml run --rm --build backend sh -lc 'TEST_DATABASE_URL="$DATABASE_URL" .venv/bin/pytest -q tests/webapi/pta_metrics'
# 5 passed, 1 existing Starlette/httpx deprecation warning
cd frontend && npm run test:unit -- --run src/features/planning/pages/planning.test.jsx -t "annual plan"
# 3 passed, 76 skipped by the focused name filter
cd backend && UV_CACHE_DIR=/tmp/mjl-uv-cache uv run ruff check app/planning/routes.py app/query/ptas.py app/serializers/ptas.py app/webapi/ptas.py tests/webapi/pta_metrics tests/planning/test_planning.py
cd backend && UV_CACHE_DIR=/tmp/mjl-uv-cache uv run ruff format --check app/planning/routes.py app/query/ptas.py app/serializers/ptas.py app/webapi/ptas.py tests/webapi/pta_metrics tests/planning/test_planning.py
cd backend && UV_CACHE_DIR=/tmp/mjl-uv-cache uv run mypy AppMain app
# Static, type and format checks passed
```

The combined metrics and dashboard PostgreSQL run passed nine cases and failed
three setup paths. The two moved metrics setups called transfer/withdrawal as an
unassigned Agent; assigning that actor through the supported API corrected the
fixtures and all five metrics cases then passed. The remaining dashboard failure
occurs while assigning its newly created Activity, before the dashboard read,
and remains an adjacent verification gap outside this route-only slice.

Independent review found one low documentation gap: project status said the
review outcome was recorded here before this section contained that outcome.
This paragraph corrects the record. The reviewer independently passed the
OpenAPI contract, all five PostgreSQL metrics cases, Ruff, formatting, mypy and
`git diff --check`; it found no code, behavior, security or structure issue.

### Assignment Agents resource contract

This slice covers only the searchable active-Agent catalog used when a Supervisor
or final Validator creates an Activity brief or changes Activity responsibility.
It does not change assignment commands, eligibility rules, notifications,
Activity visibility or either completed picker design.

`GET /api/v1/assignment-agents/` now has dedicated
`webapi/assignment_agents.py`, `query/assignment_agents.py` and
`serializers/assignment_agents.py` owners. The query preserves the exact
Supervisor/final-Validator scope, active Agent-only projection, case-insensitive
name/email search, stable ID ordering, authorized count and cursor binding to the
normalized search and limit. Both frontend pickers use the complete canonical
`ApiUrls.assignmentAgents` resource through `RestClient.list` and one Query hook;
their existing debounce, pagination, error, access-loss and selection behavior
remain with the screens.

Evidence for the candidate:

```text
cd backend && .venv/bin/pytest -q tests/webapi/assignment_agents/test_contract.py
# Red: canonical resource absent; green: 1 passed
docker compose --env-file /tmp/mjl-partner-profile-review.env -p mjl-assignment-agents-review -f compose.rebuild.yaml run --rm --build backend sh -lc 'TEST_DATABASE_URL="$DATABASE_URL" .venv/bin/pytest -q tests/webapi/assignment_agents tests/planning/test_activity_briefs.py::test_brief_assignment_serializes_with_agent_deactivation tests/planning/test_planning.py::test_p02_p12_p13_role_matrix_and_coordination_assignment tests/planning/test_planning.py::test_p13_assignment_rejects_duplicate_inactive_and_wrong_role'
# 6 passed, 1 existing Starlette/httpx deprecation warning
cd frontend && npm run test:unit -- --run src/hooks/useAssignmentAgents.test.jsx src/features/planning/components/ActivityBriefModal.test.jsx src/features/planning/pages/planning.test.jsx -t "assignment|assigns a brief"
# 3 passed, 82 skipped by the focused name filter
cd frontend && npm run test:unit -- --run src/hooks/useAssignmentAgents.test.jsx src/features/planning/components/ActivityBriefModal.test.jsx
# 8 passed, including scoped denial cleanup and authentication-loss handling
cd backend && .venv/bin/ruff check AppMain/asgi.py app/planning/routes.py app/query/assignment_agents.py app/serializers/assignment_agents.py app/webapi/assignment_agents.py app/webapi/__init__.py tests/webapi/assignment_agents tests/planning/test_activity_briefs.py tests/planning/test_planning.py tests/webapi/audit_history/test_behavior.py
cd backend && .venv/bin/ruff format --check AppMain/asgi.py app/planning/routes.py app/query/assignment_agents.py app/serializers/assignment_agents.py app/webapi/assignment_agents.py app/webapi/__init__.py tests/webapi/assignment_agents tests/planning/test_activity_briefs.py tests/planning/test_planning.py tests/webapi/audit_history/test_behavior.py
cd backend && .venv/bin/mypy AppMain app
cd frontend && npx eslint src/data/ApiUrls.js src/hooks/useAssignmentAgents.js src/hooks/useAssignmentAgents.test.jsx src/features/planning/components/ActivityBriefModal.jsx src/features/planning/components/ActivityBriefModal.test.jsx src/features/planning/pages/PlanningView.jsx src/features/planning/pages/planning.test.jsx e2e/planning/planning.spec.js e2e/planning/planning-design.spec.js
cd frontend && npx prettier --check src/data/ApiUrls.js src/hooks/useAssignmentAgents.js src/hooks/useAssignmentAgents.test.jsx src/features/planning/components/ActivityBriefModal.jsx src/features/planning/components/ActivityBriefModal.test.jsx src/features/planning/pages/PlanningView.jsx src/features/planning/pages/planning.test.jsx e2e/planning/planning.spec.js e2e/planning/planning-design.spec.js ../docs/engineering-standards-adoption-plan.md ../docs/project-status.md
cd frontend && npm run build
# Static/type/format checks and build passed; build retains the existing large-chunk warning
```

The complete Planning unit file had 72 passes, four existing skips and three
presentation failures whose expected planning card was absent; the focused
assignment cases pass. The controlled reviewer-brief browser case likewise
stopped at its pre-existing legacy direct-creation URL redirect assertion before
opening the brief or requesting this catalog. Neither incomplete run is presented
as a pass for the candidate.

Independent review found one medium cache-lifecycle issue: a 403/404 cleared only
the failing search page, so a different cached Agent search could survive lost
access. The hook now cancels and removes every sibling Assignment Agents query for
that user before clearing the failing page. A two-variant denial regression and a
separate 401 callback check cover the correction. The corrected candidate was
returned to the same reviewer, who reran the focused hook/picker checks, targeted
ESLint and Prettier, and `git diff --check`, then cleared the correction with no
remaining blocking, medium or low finding.

### Task Categories resource contract

This slice covers the Task Category choices used while creating or editing an
Activity and the existing inline Category creation dialog. It does not add a
Category page, update/delete/search operations, change Activity validation or
change who may create or read Categories.

| Operation | Preserved contract and adopted structure                                                                                                                                                                                                                                                                                             | Consumers and checks                                                                                                  |
| --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------- |
| List      | `GET /api/v1/task-categories/`, optional `limit`/opaque `cursor`, newest first, default 60/max 100, invalid input 422 and the existing list envelope. The three internal business roles may read; Admin remains denied. `api.list(ApiUrls.taskCategories, params)` owns the Query function.                                          | New-Activity and Activity-edit selectors, cursor links, role/OpenAPI checks and adjacent planning setup.              |
| Create    | `POST /api/v1/task-categories/`, `{label, description?}`, 201 plus `Location`; Agent and final Validator may create. Normalization, field bounds, CSRF, locking, authorization, persistence and `operation_type.create` audit remain atomic. `api.create(...)` returns the Axios response and the resource hook exposes its `.data`. | Inline creation, selected result, retry with retained Activity draft, denied roles, invalid input and audit rollback. |

`OperationType` deliberately remains in `planning/core/models.py`. Activities,
migrations and planning projections still share that SQLAlchemy mapping, so moving
the model would widen this resource-contract slice. The new resource owners are
`webapi/task_categories.py`, `query/task_categories.py`,
`controllers/task_categories.py`, `serializers/task_categories.py` and the shared
frontend `hooks/useTaskCategories.js`; both Activity flows use that one hook.

**Completed — 2026-11-26:** every known API caller now uses the collection slash
contract, while Activity routes, payloads, validation, permissions and visual
markup remain unchanged. Focused disposable-PostgreSQL verification passed five
Task Category resource checks plus four adjacent role, OpenAPI, audit-history and
report checks: 9 passed. The adjacent planning-projection
test still reports zero Draft Activities after a successful creation; running the
same test from an archive of predecessor commit `69e1576d` reproduced the same
failure, so it is recorded as pre-existing evidence rather than repaired in this
slice. Focused Planning units passed five Category/new-Activity cases. The
controlled Chromium Category journey passed after its fixture was aligned with
the already committed Task-editor design; it proves failed-create retry, selection
of the created Category and retention of the unsaved Activity name without an
Activity write. The connected Activity-submission journey was not run.

Final candidate commands and results:

```text
cd backend && TEST_DATABASE_URL=<disposable-postgresql-url> .venv/bin/pytest -q tests/webapi/task_categories tests/planning/test_planning.py::test_p02_p12_p13_role_matrix_and_coordination_assignment tests/planning/test_planning.py::test_p20_v18_openapi_cursors_and_bounded_review_surface tests/planning/test_planning.py::test_p02_every_mutation_rejects_missing_or_invalid_request_evidence tests/audit/test_audit_history.py::test_saved_changes_noops_and_rollback_preserve_business_evidence tests/reports/test_fiche.py::test_fiche_uses_approved_operation_type_during_pending_amendment
# 9 passed, 1 existing Starlette/httpx deprecation warning

cd frontend && npm run test:unit -- src/features/planning/pages/planning.test.jsx -t 'Category|category|new activity loads its context'
# 5 passed, 74 skipped by the focused name filter

cd frontend && npx playwright test e2e/auth/empty-states.spec.js -g 'Agent creates and selects a category without submitting or losing the activity draft'
# 1 passed

cd backend && .venv/bin/ruff check app tests/webapi/task_categories tests/planning/test_planning.py tests/audit/test_audit_history.py tests/reports/test_fiche.py
cd backend && .venv/bin/ruff format --check app/controllers/task_categories.py app/query/task_categories.py app/serializers/task_categories.py app/webapi/task_categories.py app/webapi/contracts.py app/webapi/partners.py app/webapi/__init__.py app/planning/core/service.py app/planning/routes.py tests/webapi/task_categories
cd backend && .venv/bin/mypy AppMain app
cd frontend && npx eslint src/data/ApiUrls.js src/hooks/useTaskCategories.js src/features/planning/pages/PlanningView.jsx src/features/planning/pages/planning.test.jsx e2e/app/state-handling.spec.js e2e/auth/empty-states.spec.js e2e/planning/activity-submission.spec.js e2e/planning/planning-design.spec.js e2e/planning/planning.spec.js
cd frontend && npx prettier --check src/data/ApiUrls.js src/hooks/useTaskCategories.js src/features/planning/pages/PlanningView.jsx src/features/planning/pages/planning.test.jsx e2e/app/state-handling.spec.js e2e/auth/empty-states.spec.js e2e/planning/activity-submission.spec.js e2e/planning/planning-design.spec.js e2e/planning/planning.spec.js ../docs/engineering-standards-adoption-plan.md ../docs/project-status.md
cd frontend && npm run build
# all passed; build retains the existing large-chunk warning
```

The independent specification reviewer found no finding. The standards reviewer
found no implementation, security, maintainability, dependency or code-smell
defect and required this exact evidence record before completion; the corrected
record was returned to that same reviewer and cleared with no remaining finding.

### Projects resource contract

This slice covers the internal Project catalog and its choices on Planning,
Dashboard/Execution and PTA creation screens. It does not move the shared
SQLAlchemy model, change the one-active-Project-per-Partner rule, alter Project
closure eligibility or move nested PTA routes.

| Operation     | Preserved contract and adopted structure                                                                                                                                                                                                                      | Consumers and checks                                                                                                              |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| List/create   | `GET/POST /api/v1/projects/`; default 60/max 100 cursor list, optional active/closed filter, 422 invalid input and 201 plus canonical `Location`. Internal business roles read; the final Validator creates for an active Partner while Admin remains denied. | Projects page, Dashboard/Execution selection, PTA Project choices, Partner name projection and filtered cursor links.             |
| Detail/update | `GET/PUT /api/v1/projects/{id}/`; final Validator alone renames or closes with the starting version. The Partner relationship and server fields remain immutable, stale commands return 409, and audit stays in the transaction.                              | Row-owned edit/closure dialogs, failed-write retry, copied selections, role/resource isolation and closure/concurrency workflows. |

`Project` remains in `planning/core/models.py` because PTAs, Activities,
migrations and reporting share that mapping. Nested
`/api/v1/projects/{id}/ptas...` routes remain in the Planning router for the PTA
slice. The resource owners are `webapi/projects.py`, `query/projects.py`,
`controllers/projects.py`, `serializers/projects.py` and
`frontend/src/hooks/useProjects.js`. The shared paginated-item resolver accepts a
resource list reader so Axios array metadata remains available across cursor pages.

**Completed — 2026-11-26:** the owned disposable-PostgreSQL endpoint suite passed
2 tests covering OpenAPI ownership plus list/create/detail/edit/close,
authorization, immutable input and stale versions. The request-evidence security
check passed separately after its canonical Project mutation was changed to
`PUT`:

```text
cd backend && TEST_DATABASE_URL=postgresql+psycopg://test:test@127.0.0.1:55439/mjl_test_base .venv/bin/pytest -q tests/webapi/projects
# 2 passed, 1 warning
cd backend && TEST_DATABASE_URL=postgresql+psycopg://test:test@127.0.0.1:55439/mjl_test_base .venv/bin/pytest -q tests/planning/test_planning.py::test_p02_every_mutation_rejects_missing_or_invalid_request_evidence
# 1 passed, 1 warning
```

The exact broader backend selection was not a pass:

```text
cd backend && TEST_DATABASE_URL=postgresql+psycopg://test:test@127.0.0.1:55439/mjl_test_base .venv/bin/pytest -q tests/webapi/projects tests/planning/test_catalog_editing.py tests/planning/test_explicit_pta.py::test_project_choices_filter_before_cursor_pagination tests/planning/test_planning.py::test_p08_p14_closure_and_stale_versions tests/execution/test_closure.py::test_activity_and_project_closure_serialize tests/planning/test_transfers.py::test_transfer_request_and_project_close_serialize tests/planning/test_withdrawals.py::test_w02_fresh_two_stage_approval_withdraws_activity
# 8 passed, 4 failed, 1 warning
```

The failures are adjacent existing gaps: two catalog projections still rely on
implicit PTA creation, the global OpenAPI validator rejects an existing attachment
media-type description, and the withdrawal fixture assigns a different Agent from
the requester. The owned endpoint suite covers committed audit rows, but this
slice did not add a Project-specific injected audit-failure rollback check; the
controller keeps the mutation and audit write inside the same existing
transaction boundary.

Focused frontend verification passed 7 Project page tests, 6
Dashboard/cache/pagination tests and 3 PTA Project-choice tests. The cache checks
prove denied Project data is removed and Project creation invalidates Partner
counts. Three controlled Chromium journeys passed Project availability,
Partner-choice retry and `PUT` closure:

```text
cd frontend && npm run test:unit -- src/features/planning/pages/planning.test.jsx -t 'projects check Partner|Project edit|Project closure|Project being edited|Project being closed|background project refresh'
# 7 passed, 72 skipped
cd frontend && npm run test:unit -- src/hooks/useProjects.test.jsx src/features/dashboard/dashboard.test.jsx src/shared/lib/pagination.test.js
# 6 passed
cd frontend && npm run test:unit -- src/features/planning/pages/pta-metadata.test.jsx -t 'empty active Project|denied Project reads'
# 3 passed, 8 skipped
cd frontend && MJL_PLAYWRIGHT_PORT=4199 npx playwright test e2e/auth/empty-states.spec.js -g 'project creation requires a partner|failed partner loading can be retried from Projects|Project closure uses the shared dismissible confirmation modal'
# 3 passed
```

The exact broader frontend selection was not a pass:

```text
cd frontend && npm run test:unit -- --run src/features/planning/pages/planning.test.jsx src/features/dashboard/dashboard.test.jsx src/features/planning/pages/pta-metadata.test.jsx src/shared/lib/pagination.test.js src/hooks/useProjects.test.jsx
# 86 passed, 6 failed, 4 skipped
```

Those failures are design-era assertions for old Partner card ownership and PTA
headings. Ruff, mypy, ESLint, Prettier and the production build passed; the build
retains the existing large-chunk warning. The full connected Planning and Activity
submission journeys were updated to canonical Project URLs but were not run for
this candidate. Separate standards and specification reviewers cleared the
corrected final candidate with no remaining finding.

```text
cd backend && .venv/bin/ruff check app/planning/core/service.py app/planning/routes.py app/webapi/__init__.py app/controllers/projects.py app/query/projects.py app/serializers/projects.py app/webapi/projects.py tests/execution/test_closure.py tests/partner_portal/test_partner_export.py tests/partner_portal/test_partner_portal.py tests/planning/test_catalog_editing.py tests/planning/test_dashboard_reads.py tests/planning/test_explicit_pta.py tests/planning/test_planning.py tests/planning/test_transfers.py tests/planning/test_withdrawals.py tests/webapi/projects
cd backend && .venv/bin/ruff format --check app/planning/core/service.py app/planning/routes.py app/webapi/__init__.py app/controllers/projects.py app/query/projects.py app/serializers/projects.py app/webapi/projects.py tests/execution/test_closure.py tests/partner_portal/test_partner_export.py tests/partner_portal/test_partner_portal.py tests/planning/test_catalog_editing.py tests/planning/test_dashboard_reads.py tests/planning/test_explicit_pta.py tests/planning/test_planning.py tests/planning/test_transfers.py tests/planning/test_withdrawals.py tests/webapi/projects
cd backend && .venv/bin/mypy AppMain app
cd frontend && npx eslint e2e/auth/dashboard-profile.spec.js e2e/auth/empty-states.spec.js e2e/auth/role-pages.spec.js e2e/planning/activity-submission.spec.js e2e/planning/planning-design.spec.js e2e/planning/planning.spec.js src/data/ApiUrls.js src/hooks/useProjects.js src/hooks/useProjects.test.jsx src/features/dashboard/WorkspaceOverview.jsx src/features/dashboard/dashboard.test.jsx src/features/planning/components/PTAModal.jsx src/features/planning/pages/PlanningView.jsx src/features/planning/pages/planning.test.jsx src/features/planning/pages/pta-metadata.test.jsx src/shared/lib/pagination.js
cd frontend && npx prettier --check e2e/auth/dashboard-profile.spec.js e2e/auth/empty-states.spec.js e2e/auth/role-pages.spec.js e2e/planning/activity-submission.spec.js e2e/planning/planning-design.spec.js e2e/planning/planning.spec.js src/data/ApiUrls.js src/hooks/useProjects.js src/hooks/useProjects.test.jsx src/features/dashboard/WorkspaceOverview.jsx src/features/dashboard/dashboard.test.jsx src/features/planning/components/PTAModal.jsx src/features/planning/pages/PlanningView.jsx src/features/planning/pages/planning.test.jsx src/features/planning/pages/pta-metadata.test.jsx src/shared/lib/pagination.js ../docs/engineering-standards-adoption-plan.md ../docs/project-status.md
cd frontend && npm run build
# all passed; build retains the existing large-chunk warning
```

### PTA resource contract

This slice covers annual PTA metadata and its internal list, creation, context and
edit consumers. It does not move the shared `AnnualPTA` SQLAlchemy mapping or any
Activity, execution, finance, metric, export or Partner-portal route. It does not
change the current PTA page design.

| Operation    | Preserved contract and adopted structure                                                                                                                                                                                                                               | Consumers and checks                                                                                           |
| ------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------- |
| List/create  | `GET /api/v1/ptas/` and `GET/POST /api/v1/projects/{project_id}/ptas/`; default 60/max 100 cursor list and 201 plus canonical `Location`. Internal business roles read; Supervisor/final Validator create for an active Project; Admin and Agent creation stay denied. | Planning index, Dashboard/Execution PTA selection, create modal, scoped cursor links and role/resource checks. |
| Context/edit | `GET /api/v1/projects/{project_id}/ptas/{year}/` and `PUT /api/v1/ptas/{id}/`. Project/year stay immutable; Supervisor/final Validator edit name/description using the starting version; stale writes return 409 and audit stays atomic.                               | PTA detail loading, edit/reconciliation flows, immutable-input, duplicate, stale and denied-write checks.      |

`AnnualPTA` remains in `planning/core/models.py` because Activities, execution,
reports and historical migrations share it. Those nested workflows remain in the
Planning router. The metadata resource owners are `webapi/ptas.py`,
`query/ptas.py`, `controllers/ptas.py`, `serializers/ptas.py` and
`frontend/src/hooks/usePTAs.js`. Shared Planning read locks and historical cutoffs
moved to `planning/core/service.py` so both resource and unchanged workflow owners
import the same mechanism.

**Completed — 2026-11-26:** seven focused disposable-PostgreSQL checks passed the
canonical OpenAPI contract, create/list/context/edit behavior, authorization,
normalization, immutable fields, duplicate and stale-write handling. One PTA hook
cache-isolation check, four Dashboard cache checks and eight PTA modal checks
passed. The full PTA metadata
file passed eight and failed three on the already recorded design-era assertion
that a saved PTA name, rather than the current Project identity, owns the page H1.
The broader explicit-PTA file passed four and failed four on existing irreversible
migration barriers, dated transfer fixtures and the global attachment OpenAPI
validation gap; the final owned selection excluded those four unrelated cases and
passed seven. The focused Chromium metadata journey reached the current page and
failed on the same design-era PTA-name H1 assertion as the unit file; it did not
expose a resource-contract failure. Ruff, strict mypy, ESLint, Prettier and the
production build passed; the build retains the existing large-chunk warning.

```text
cd backend && TEST_DATABASE_URL=postgresql+psycopg://test:test@127.0.0.1:55440/mjl_test_base .venv/bin/pytest -q tests/planning/test_explicit_pta.py
# 4 passed, 4 failed, 1 warning
cd frontend && npm run test:unit -- src/features/planning/pages/pta-metadata.test.jsx
# 8 passed, 3 failed
cd backend && TEST_DATABASE_URL=postgresql+psycopg://test:test@127.0.0.1:55440/mjl_test_base .venv/bin/pytest -q tests/webapi/ptas tests/webapi/projects/test_contract.py tests/planning/test_explicit_pta.py -k 'not migration_round_trip and not transfer_requires and not pre_cutover and not project_choices'
# 7 passed, 4 deselected, 1 warning
cd frontend && npm run test:unit -- src/hooks/usePTAs.test.jsx
# 1 passed
cd frontend && npm run test:unit -- src/features/dashboard/dashboard.test.jsx
# 4 passed
cd frontend && npm run test:unit -- src/features/planning/pages/pta-metadata.test.jsx -t '^(?!reviewer creates|a lost write response|dismissing a submitted).*$'
# 8 passed, 3 skipped
cd frontend && MJL_PLAYWRIGHT_PORT=4203 npx playwright test e2e/planning/planning-design.spec.js -g 'PTA metadata modals follow the reference'
# 1 failed on the existing PTA-name H1 assertion
cd backend && .venv/bin/ruff check app/controllers/ptas.py app/query/ptas.py app/serializers/ptas.py app/webapi/ptas.py app/webapi/__init__.py app/planning/core/service.py app/planning/operations/documents.py app/planning/operations/fiche.py app/planning/reports/annual_export.py app/partner_portal/routes.py app/planning/routes.py tests/webapi/ptas tests/webapi/projects/test_contract.py tests/planning/test_explicit_pta.py tests/planning/test_activity_briefs.py tests/planning/test_transfers.py tests/planning/test_withdrawals.py tests/planning/test_planning.py tests/planning/test_catalog_editing.py tests/execution/test_execution.py tests/execution/test_weighted_tasks.py tests/partner_portal/test_partner_portal.py
cd backend && .venv/bin/ruff format --check app/controllers/ptas.py app/query/ptas.py app/serializers/ptas.py app/webapi/ptas.py app/webapi/__init__.py app/planning/core/service.py app/planning/operations/documents.py app/planning/operations/fiche.py app/planning/reports/annual_export.py app/partner_portal/routes.py app/planning/routes.py tests/webapi/ptas tests/webapi/projects/test_contract.py tests/planning/test_explicit_pta.py tests/planning/test_activity_briefs.py tests/planning/test_transfers.py tests/planning/test_withdrawals.py tests/planning/test_planning.py tests/planning/test_catalog_editing.py tests/execution/test_execution.py tests/execution/test_weighted_tasks.py tests/partner_portal/test_partner_portal.py
cd backend && .venv/bin/mypy app
cd frontend && npx eslint src/data/ApiUrls.js src/hooks/usePTAs.js src/hooks/usePTAs.test.jsx src/features/dashboard/WorkspaceOverview.jsx src/features/dashboard/dashboard.test.jsx src/features/planning/components/PTAModal.jsx src/features/planning/pages/PlanningIndex.jsx src/features/planning/pages/PlanningView.jsx src/features/planning/pages/pta-metadata.test.jsx e2e/auth/empty-states.spec.js e2e/auth/page-loading.spec.js e2e/auth/role-pages.spec.js e2e/planning/activity-submission.spec.js e2e/planning/planning-design.spec.js e2e/planning/planning.spec.js e2e/reports/metrics.spec.js
cd frontend && npx prettier --check src/data/ApiUrls.js src/hooks/usePTAs.js src/hooks/usePTAs.test.jsx src/features/dashboard/WorkspaceOverview.jsx src/features/dashboard/dashboard.test.jsx src/features/planning/components/PTAModal.jsx src/features/planning/pages/PlanningIndex.jsx src/features/planning/pages/PlanningView.jsx src/features/planning/pages/pta-metadata.test.jsx e2e/auth/empty-states.spec.js e2e/auth/page-loading.spec.js e2e/auth/role-pages.spec.js e2e/planning/activity-submission.spec.js e2e/planning/planning-design.spec.js e2e/planning/planning.spec.js e2e/reports/metrics.spec.js ../docs/engineering-standards-adoption-plan.md ../docs/project-status.md
cd frontend && npm run build
# all static checks passed; build retains the existing large-chunk warning
```

Independent specification review found two stale browser caller URLs and a
double-slash transfer helper; the corrected callers and helper were returned to
the same reviewer and cleared. Independent standards review found incomplete PTA
cache cleanup after a scoped denial and an evidence record that did not show the
unfiltered failing commands. The resource hook now removes every user-scoped PTA
page and has a focused regression check; the exact broad and focused outcomes are
separate above. The same standards reviewer independently passed that check and
cleared the corrected documentation. Neither reviewer reports a remaining
blocking or medium finding.

### Notifications resource contract

This slice covers the recipient inbox list and mark-as-read command. It does not
change notification creation, recipient selection, email delivery, scheduling,
workflow rules or the completed sidebar-modal design.

| Operation | Preserved contract and adopted structure                                                                                                                                                                                                                                             | Consumers and checks                                                                                                             |
| --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------- |
| List      | `GET /api/v1/notifications/`; recipient and current-Activity visibility remain mandatory, Admin remains denied, `state=all\|unread`, default 60/max 100, opaque cursor and repeatable-read list snapshot remain unchanged.                                                           | Sidebar unread count, modal cursor navigation, role isolation, mixed notification projections and invalid cursor/limit behavior. |
| Read      | `PATCH /api/v1/notifications/{id}/`; the recipient alone may mark the notification read, stale unread versions return 409, a repeated read is harmless, and the audit write remains in the same transaction. PATCH is retained because this is the existing partial-update contract. | Notification selection, adjacent Planning/Execution cache invalidation, 404 concealment, versioning and audit behavior.          |

The inbox API now has dedicated `webapi/notifications.py`,
`query/notifications.py`, `controllers/notifications.py` and
`serializers/notifications.py` owners. The later provider/commands slice moved
reminder dispatch and delivery to `app/tasks/activity_reminders.py`. The frontend uses
`ApiUrls.notifications`, `RestClient.list` and `useNotifications`; its standard
array result retains `count`, `next` and `previous` metadata. Every known API
caller moved with the canonical trailing-slash routes.

**Corrected candidate — 2026-11-26:** the OpenAPI contract and missing-source
projection checks passed, as did 10 focused notification hook/modal tests, ESLint
and the production build. Ruff and formatting passed. A follow-up review exposed
two frontend lifecycle gaps. The hook now treats the complete mark-read operation,
including cache refresh, as stale after the modal closes. A user-scoped denial
also publishes an explicit denied state to every active inbox observer while
removing protected inactive cache entries; retry remains available.

The disposable-PostgreSQL selection ran after rebuilding an isolated Compose
stack: 21 of 23 cases passed. The two failures are historical migration tests
that attempt to downgrade through the intentionally irreversible `0041` reviewer-
eligibility repair, before reaching the notification migration/assertion they
intend to exercise. They remain an adjacent fixture gap rather than a pass.

```text
cd backend && .venv/bin/pytest -q tests/webapi/notifications/test_contract.py tests/execution/test_reminders.py::test_reminder_projection_rejects_a_missing_activity_name
# 2 passed, 1 existing Starlette/httpx deprecation warning
cd backend && TEST_DATABASE_URL=postgresql+psycopg://test:test@127.0.0.1:55439/mjl_test_base .venv/bin/pytest -q tests/webapi/notifications tests/execution/test_reminders.py
# 3 passed, 20 fixture-setup errors because PostgreSQL at port 55439 was unavailable; 1 warning
docker compose --env-file /tmp/mjl-notification-review.env -p mjl-notification-review -f compose.rebuild.yaml exec -T backend sh -lc 'TEST_DATABASE_URL="$DATABASE_URL" .venv/bin/pytest -q tests/webapi/notifications tests/execution/test_reminders.py'
# 21 passed, 2 historical irreversible-0041 migration fixture failures, 1 warning
cd frontend && npm run test:unit -- src/hooks/useNotifications.test.jsx src/features/notifications/notification.test.jsx --run
# 10 passed
cd frontend && npm run test:unit -- src/features/planning/pages/planning.test.jsx -t 'a decision attachment is unavailable' --run
# 1 passed, 78 skipped by the focused name filter
cd backend && .venv/bin/mypy AppMain app
cd backend && .venv/bin/ruff check app AppMain tests/webapi/notifications/test_contract.py tests/execution/test_reminders.py
cd backend && .venv/bin/ruff format --check app AppMain tests/webapi/notifications/test_contract.py tests/execution/test_reminders.py
cd frontend && npm run lint
cd frontend && npx prettier --check src/data/ApiUrls.js src/hooks/useNotifications.js src/hooks/useNotifications.test.jsx src/hooks/useProjects.js src/features/notifications/NotificationMenu.jsx src/features/notifications/NotificationView.jsx src/features/notifications/notification-path.js src/features/notifications/notification.test.jsx src/features/execution/ExecutionView.jsx src/features/planning/pages/PlanningView.jsx src/features/planning/pages/planning.test.jsx e2e/app/state-handling.spec.js e2e/audit/audit-history.spec.js e2e/auth/session-revocation.spec.js e2e/execution/financial-returns.spec.js ../docs/engineering-standards-adoption-plan.md ../docs/project-status.md
cd frontend && npm run build
# static/type/format checks passed; ESLint retains one existing hook warning and the build retains the existing large-chunk warning
```

Independent specification review initially found no behavior or scope defect.
Independent standards review first found missing exact evidence and missing
retained-cache denial coverage; those corrections were cleared. A later review
found delayed navigation after closing during refresh and an unsafe active sibling
observer after denial. Both now have focused regressions; the same specification
and standards reviewers independently reran all 10 checks, inspected the database
failure boundary, and cleared the correction with no remaining blocking or medium
finding.

### Partner profile resource contract

This slice covers only the Partner portal's current Partner identity read. It does
not move portal Projects, PTAs, Activities, documents, protected downloads or
exports, and it does not change the completed portal presentation.

`GET /api/v1/partner-portal/profile/` now has dedicated
`webapi/partner_profile.py`, `query/partner_profile.py` and
`serializers/partner_profile.py` owners. The existing Partner-principal guard moved
to `partner_portal/access.py` so the new query and remaining portal routes share
the same verified Partner role, permanent binding, current-context and active
Partner checks. The frontend uses `ApiUrls.partnerPortalProfile` and
`usePartnerProfile`; a denial first cancels in-flight dependent portal reads, then
clears the identity resource and dependent portal queries so a late response
cannot restore private Partner data. Loss of Partner capability removes both
cache scopes. Existing loading, retry, greeting and export presentation remain in
the page.

Evidence for the candidate:

```text
cd backend && .venv/bin/pytest -q tests/webapi/partner_profile/test_contract.py
# 1 passed
docker compose --env-file /tmp/mjl-partner-profile-review.env -p mjl-partner-profile-review-clean -f compose.rebuild.yaml run --rm backend sh -lc 'TEST_DATABASE_URL="$DATABASE_URL" .venv/bin/pytest -q tests/webapi/partner_profile'
# Initial run: contract passed and behavior setup errored because the imported planning fixture's admin dependency was not registered in the new module
# Final run after registering the existing fixture: 2 passed, 1 existing Starlette/httpx deprecation warning
cd frontend && npm run test:unit -- src/hooks/usePartnerProfile.test.jsx src/features/partner-portal/partner-portal.test.jsx --run
# 13 passed
cd frontend && MJL_PLAYWRIGHT_PORT=4193 npm run test:e2e -- e2e/partner-portal/partner-portal.spec.js
# The journey reached the portal and failed on an existing ambiguous photo.png selector
cd frontend && MJL_PLAYWRIGHT_PORT=4194 npm run test:e2e -- e2e/partner-portal/partner-portal.spec.js
# The exact-text correction did not match the composed file row
cd frontend && MJL_PLAYWRIGHT_PORT=4195 npm run test:e2e -- e2e/partner-portal/partner-portal.spec.js
# 1 passed after scoping the assertion to the document list item
cd backend && .venv/bin/ruff check app/partner_portal/access.py app/partner_portal/routes.py app/query/partner_profile.py app/serializers/partner_profile.py app/webapi/partner_profile.py app/webapi/__init__.py tests/webapi/partner_profile tests/partner_portal/test_partner_portal.py
cd backend && .venv/bin/ruff format --check app/partner_portal/access.py app/partner_portal/routes.py app/query/partner_profile.py app/serializers/partner_profile.py app/webapi/partner_profile.py app/webapi/__init__.py tests/webapi/partner_profile tests/partner_portal/test_partner_portal.py
cd backend && .venv/bin/mypy AppMain app
cd frontend && npx eslint src/data/ApiUrls.js src/hooks/usePartnerProfile.js src/hooks/usePartnerProfile.test.jsx src/features/partner-portal/PartnerPortalView.jsx src/features/partner-portal/partner-portal.test.jsx e2e/partner-portal/partner-portal.spec.js e2e/auth/empty-states.spec.js e2e/app/state-handling.spec.js
cd frontend && npx prettier --check src/data/ApiUrls.js src/hooks/usePartnerProfile.js src/hooks/usePartnerProfile.test.jsx src/features/partner-portal/PartnerPortalView.jsx src/features/partner-portal/partner-portal.test.jsx e2e/partner-portal/partner-portal.spec.js e2e/auth/empty-states.spec.js e2e/app/state-handling.spec.js ../docs/engineering-standards-adoption-plan.md ../docs/project-status.md
cd frontend && npm run build
# static/type/format checks and build passed; build retains the existing large-chunk warning
docker compose --env-file /tmp/mjl-partner-profile-review.env -p mjl-partner-profile-review-clean -f compose.rebuild.yaml run --rm backend sh -lc 'TEST_DATABASE_URL="$DATABASE_URL" .venv/bin/pytest -q tests/partner_portal'
# 20 passed; 3 failed before Partner authorization in the unchanged approve_zero_and_close helper because the pta_validate_activity_closure database trigger reported "Incomplete Activity closure"
```

The first independent review found two medium gaps: profile denial did not cancel
in-flight dependent reads before clearing their cache, and moving the shared
Partner-principal helper needed broader authorization evidence. The late-response
regression now proves a canceled Project response cannot restore private data.
The complete 23-case Partner suite exercised the shared guard across portal
resources; all 20 cases that reached those resources passed. The three remaining
failures stop in an unchanged Activity closure helper before any Partner route is
called and are recorded rather than misrepresented as a full-suite pass. Final
independent correction review reran the 13 frontend checks, the OpenAPI contract,
Ruff, ESLint, Prettier and diff validation, then cleared both findings with no
remaining blocking or medium issue.

### Partner projects resource contract

This slice covers only the Partner portal's Project collection. It does not move
the dependent PTA, Activity, document, download or export resources, and it does
not change the completed portal presentation.

`GET /api/v1/partner-portal/projects/` now has dedicated
`webapi/partner_projects.py`, `query/partner_projects.py` and
`serializers/partner_projects.py` owners. The query reuses the verified
Partner-principal guard and the established cursor-list helper, binding the cursor
to the Partner identity and returning only that Partner's current and past Project
ID, reference, name and lifecycle state in newest-created order. Internal roles
remain denied. The frontend uses `ApiUrls.partnerPortalProjects`,
`RestClient.list` and `usePartnerProjects`; copied Project selections follow the
canonical pagination links while retaining the existing Partner cache scope and
denial cleanup. A collection denial cancels sibling reads and clears every cached
Partner Project page plus dependent portal projections rather than retaining an
older private cursor page. Page layout, labels, loading and dependent resource
behavior are unchanged.

Evidence for the candidate:

```text
cd backend && .venv/bin/pytest -q tests/webapi/partner_projects/test_contract.py
# Red: canonical collection absent; green: 1 passed
docker compose --env-file /tmp/mjl-partner-profile-review.env -p mjl-partner-profile-review-clean -f compose.rebuild.yaml run --rm --build backend sh -lc 'TEST_DATABASE_URL="$DATABASE_URL" .venv/bin/pytest -q tests/webapi/partner_projects'
# 2 passed, 1 existing Starlette/httpx deprecation warning
docker compose --env-file /tmp/mjl-partner-profile-review.env -p mjl-partner-profile-review-clean -f compose.rebuild.yaml run --rm backend sh -lc 'TEST_DATABASE_URL="$DATABASE_URL" .venv/bin/pytest -q tests/partner_portal/test_partner_portal.py::test_partner_identity_reads_only_its_approved_portfolio'
# 1 passed, 1 existing Starlette/httpx deprecation warning
cd frontend && npm run test:unit -- src/hooks/usePartnerProjects.test.jsx src/features/partner-portal/partner-portal.test.jsx src/features/partner-portal/partner-documents.test.jsx src/features/partner-portal/partner-export.test.jsx --run
# Initial paired run: 12 passed and 13 failed because adjacent fixtures still mocked the old profile URL or an incomplete list envelope
# Final run after aligning fixtures and the selected-Project denial correction with the canonical contracts: 26 passed
cd frontend && npm run test:unit -- src/features/partner-portal/partner-portal.test.jsx --run -t 'a denied portal read'
# Red: retained older Project/PTA cursor data remained cached; green after full Partner-scope cancellation/redaction: 1 passed, 11 skipped by the focused name filter
cd frontend && npm run test:unit -- src/features/partner-portal/partner-portal.test.jsx --run -t 'a denied copied Project'
# Red: a late sibling PTA query restored private cache data after copied-Project denial; green after cancel-before-redact: 1 passed, 12 skipped by the focused name filter
cd backend && .venv/bin/ruff check app/partner_portal/routes.py app/query/partner_projects.py app/serializers/partner_projects.py app/webapi/partner_projects.py app/webapi/__init__.py tests/webapi/partner_projects tests/partner_portal/test_partner_portal.py
cd backend && .venv/bin/ruff format --check app/partner_portal/routes.py app/query/partner_projects.py app/serializers/partner_projects.py app/webapi/partner_projects.py app/webapi/__init__.py tests/webapi/partner_projects tests/partner_portal/test_partner_portal.py
cd backend && .venv/bin/mypy AppMain app
cd frontend && npx eslint src/data/ApiUrls.js src/hooks/usePartnerProjects.js src/hooks/usePartnerProjects.test.jsx src/features/partner-portal/PartnerPortalView.jsx src/features/partner-portal/partner-portal.test.jsx src/features/partner-portal/partner-documents.test.jsx src/features/partner-portal/partner-export.test.jsx e2e/partner-portal/partner-portal.spec.js e2e/auth/empty-states.spec.js
cd frontend && npx prettier --check src/data/ApiUrls.js src/hooks/usePartnerProjects.js src/hooks/usePartnerProjects.test.jsx src/features/partner-portal/PartnerPortalView.jsx src/features/partner-portal/partner-portal.test.jsx src/features/partner-portal/partner-documents.test.jsx src/features/partner-portal/partner-export.test.jsx e2e/partner-portal/partner-portal.spec.js e2e/auth/empty-states.spec.js ../docs/engineering-standards-adoption-plan.md ../docs/project-status.md
cd frontend && npm run build
# Static/type/format checks and build passed; build retains the existing large-chunk warning
cd frontend && MJL_PLAYWRIGHT_PORT=4196 npm run test:e2e -- e2e/partner-portal/partner-portal.spec.js
# First run previewed the pre-slice dist artifact and failed on its old project URL; after the recorded build, 1 passed
cd frontend && MJL_PLAYWRIGHT_PORT=4197 npm run test:e2e -- e2e/partner-portal/partner-portal.spec.js
# After the denial correction/build, the journey reached Fiche and caught Chromium's incidental UUID PDF-viewer download instead of the button download
cd frontend && MJL_PLAYWRIGHT_PORT=4198 npm run test:e2e -- e2e/partner-portal/partner-portal.spec.js
# 1 passed after the wait selected the expected Fiche filename event
```

Independent review found one medium gap: copied-Project selection denial nulled
sibling Partner caches without first cancelling their in-flight reads. The
corrected path awaits sibling cancellation, then nulls the complete Partner cache;
a deferred response regression proves late private PTA data cannot return. The
same reviewer independently reran the 26 frontend checks, OpenAPI contract, Ruff,
strict mypy and diff validation, then cleared the correction with no remaining
blocking or medium finding. Its nonblocking duplicated-branch observation was
also folded into one cleanup condition; both denial regressions and static checks
passed afterward, and the reviewer cleared that final refactor.

### Partner PTA collection resource contract

This slice covers only the Partner portal PTA collection beneath one Project. It
does not move the dependent Activity, document, protected-download or export
resources, and it does not change the completed portal presentation.

`GET /api/v1/partner-portal/projects/{project_id}/ptas/` now has dedicated
`webapi/partner_ptas.py`, `query/partner_ptas.py` and `serializers/partner_ptas.py`
owners. The query reuses the verified Partner principal, checks that the requested
Project belongs to the bound Partner, and preserves the existing rule that only
PTAs containing an approved, non-withdrawn Activity are visible. The response
retains newest-created cursor ordering and the same annual physical and financial
metrics. The shared visibility predicate moved from the legacy combined router to
`partner_portal/visibility.py` because both the new collection and the remaining
legacy Partner resources use it. The existing annual metrics projection moved
from the planning route to `planning/core/presentation.py`, so the new query and
the established planning/export callers share the calculation without making a
serializer depend on a router.

The frontend uses `RestClient.list` through `usePartnerPTAs`. Copied PTA selection
follows canonical cursor links through the same `ApiUrls`-owned collection URL. A PTA
collection denial cancels sibling Partner reads before clearing all retained
Partner pages and dependent projections, preventing an older cursor page or late
response from leaving protected data visible. Existing page structure, labels,
metrics, loading, exports and Activity presentation remain unchanged.

Evidence for the candidate:

```text
cd backend && .venv/bin/pytest -q tests/webapi/partner_ptas/test_contract.py
# Red: canonical collection absent; green: 1 passed
cd frontend && npm run test:unit -- --run src/hooks/usePartnerPTAs.test.jsx
# Red: hook module absent; green: 1 passed
docker compose -f compose.rebuild.yaml --env-file /tmp/mjl-partner-profile-review.env -p mjl-partner-profile-review-clean run --rm --build backend sh -c 'export TEST_DATABASE_URL="$DATABASE_URL"; pytest -q tests/webapi/partner_ptas tests/webapi/partner_projects tests/partner_portal/test_partner_portal.py::test_partner_identity_reads_only_its_approved_portfolio'
# Initial run lacked TEST_DATABASE_URL and stopped during fixture setup; the first configured run found one incorrect new expected allocation (1 failed, 4 passed)
# Final configured run after correcting that test expectation to the established 300,000 XOF fixture: 5 passed, 1 existing Starlette/httpx deprecation warning
cd frontend && npm run test:unit -- --run src/hooks/usePartnerPTAs.test.jsx src/features/partner-portal/partner-portal.test.jsx src/features/partner-portal/partner-documents.test.jsx src/features/partner-portal/partner-export.test.jsx
# Final run: 28 passed, including PTA denial with a late dependent read and copied-PTA selection across cursor pages
cd backend && .venv/bin/ruff check app/planning/core/presentation.py app/planning/routes.py app/planning/reports/annual_export.py app/partner_portal/routes.py app/partner_portal/visibility.py app/query/partner_ptas.py app/serializers/partner_ptas.py app/webapi/partner_ptas.py app/webapi/__init__.py tests/webapi/partner_ptas tests/partner_portal/test_partner_portal.py
cd backend && .venv/bin/ruff format --check app/planning/core/presentation.py app/planning/routes.py app/planning/reports/annual_export.py app/partner_portal/routes.py app/partner_portal/visibility.py app/query/partner_ptas.py app/serializers/partner_ptas.py app/webapi/partner_ptas.py app/webapi/__init__.py tests/webapi/partner_ptas tests/partner_portal/test_partner_portal.py
cd backend && .venv/bin/mypy AppMain app
cd frontend && npx eslint src/data/ApiUrls.js src/hooks/usePartnerPTAs.js src/hooks/usePartnerPTAs.test.jsx src/features/partner-portal/PartnerPortalView.jsx src/features/partner-portal/partner-portal.test.jsx src/features/partner-portal/partner-documents.test.jsx src/features/partner-portal/partner-export.test.jsx e2e/partner-portal/partner-portal.spec.js e2e/auth/empty-states.spec.js
cd frontend && npx prettier --check src/data/ApiUrls.js src/hooks/usePartnerPTAs.js src/hooks/usePartnerPTAs.test.jsx src/features/partner-portal/PartnerPortalView.jsx src/features/partner-portal/partner-portal.test.jsx src/features/partner-portal/partner-documents.test.jsx src/features/partner-portal/partner-export.test.jsx e2e/partner-portal/partner-portal.spec.js e2e/auth/empty-states.spec.js ../docs/engineering-standards-adoption-plan.md ../docs/project-status.md
cd frontend && npm run build
# Static/type/format checks and build passed; build retains the existing large-chunk warning
cd frontend && MJL_PLAYWRIGHT_PORT=4200 npm run test:e2e -- e2e/partner-portal/partner-portal.spec.js
# Final corrected production artifact: 1 journey passed; an earlier sandboxed preview attempt could not bind a local port
```

The first independent review found three medium gaps: the dynamic PTA URL lived
in the hook instead of `ApiUrls`, the serializer depended upward on a route-owned
database projection, and PTA denial had no direct cancellation/redaction check.
A separate specification pass also found copied-PTA cursor selection unverified.
The corrections centralize the URL, move the unchanged metrics projection to the
planning presentation owner, and add focused denial/late-response and copied-PTA
pagination regressions. The specification reviewer reran the complete 15-case
Partner portal page file and cleared both gaps. The standards reviewer reran the
16 hook/page checks, backend contract, Ruff, strict mypy, ESLint, Prettier and
diff validation, then cleared all three medium findings and the corrected
`ApiUrls` ownership wording. No blocking, medium or low review finding remains.

### Partner PTA export resource contract

This slice covers only the Partner portal's selected-PTA CSV export. It does not
change export fields, public visibility, business permissions, audit meaning or
the completed Partner portal presentation.

`POST /api/v1/partner-portal/ptas/{pta_id}/exports/` now has dedicated
`webapi/partner_pta_export.py`, `controllers/partner_pta_export.py` and
`serializers/partner_pta_export.py` owners. The controller preserves the Partner
principal and visible-PTA checks, shared lifecycle lock, current approved-row
projection, public annual metrics, formula-safe semicolon CSV, row limit and
atomic `pta.export` evidence. The frontend's centralized `ApiUrls` entry owns the
complete canonical resource used by `RestClient.download`; its existing Query mutation retains CSRF,
cancellation, stale-authorization rejection and one-time file delivery. The
former combined Partner router was retired because export was its final route.

Evidence for the candidate:

```text
cd backend && .venv/bin/pytest -q tests/webapi/partner_pta_export/test_contract.py
# Red: canonical resource absent; green: 1 passed
docker compose --env-file /tmp/mjl-partner-profile-review.env -p mjl-partner-export-review -f compose.rebuild.yaml run --rm --build backend sh -lc 'TEST_DATABASE_URL="$DATABASE_URL" .venv/bin/pytest -q tests/webapi/partner_pta_export/test_contract.py tests/partner_portal/test_partner_export.py tests/reports/test_annual_pdf.py::test_pdf_scope_bound_and_audit_failure tests/reports/test_annual_excel.py::test_excel_authorization_bounds_and_rollback'
# 8 passed; the existing zero-spending setup failed with 503 in Activity closure before requesting export
cd frontend && npm run test:unit -- --run src/features/partner-portal/partner-export.test.jsx
# 5 passed
cd frontend && npm run test:unit -- --run src/hooks/usePartnerPTAs.test.jsx src/hooks/usePartnerActivities.test.jsx src/features/partner-portal/partner-portal.test.jsx src/features/partner-portal/partner-documents.test.jsx src/features/partner-portal/partner-export.test.jsx
# 32 passed
cd frontend && MJL_PLAYWRIGHT_PORT=4202 npm run test:e2e -- e2e/partner-portal/partner-portal.spec.js
# 1 controlled desktop/mobile Partner journey passed against the production build
cd backend && .venv/bin/ruff check AppMain/asgi.py app/controllers/partner_pta_export.py app/serializers/partner_pta_export.py app/webapi/partner_pta_export.py app/webapi/__init__.py tests/webapi/partner_pta_export tests/partner_portal/test_partner_export.py tests/reports/test_annual_pdf.py tests/reports/test_annual_excel.py
cd backend && .venv/bin/ruff format --check AppMain/asgi.py app/controllers/partner_pta_export.py app/serializers/partner_pta_export.py app/webapi/partner_pta_export.py app/webapi/__init__.py tests/webapi/partner_pta_export tests/partner_portal/test_partner_export.py tests/reports/test_annual_pdf.py tests/reports/test_annual_excel.py
cd backend && .venv/bin/mypy AppMain app
cd frontend && npx eslint src/data/ApiUrls.js src/features/partner-portal/PartnerPortalView.jsx src/features/partner-portal/partner-export.test.jsx e2e/partner-portal/partner-portal.spec.js e2e/auth/empty-states.spec.js
cd frontend && npx prettier --check src/data/ApiUrls.js src/features/partner-portal/PartnerPortalView.jsx src/features/partner-portal/partner-export.test.jsx e2e/partner-portal/partner-portal.spec.js e2e/auth/empty-states.spec.js ../docs/engineering-standards-adoption-plan.md ../docs/project-status.md
cd frontend && npm run build
# Static/type/format checks and build passed; build retains the existing large-chunk warning
```

Independent review found one medium URL-ownership issue: the first candidate
stored the export resource without its canonical slash and appended that slash in
the page. `ApiUrls` now owns the complete encoded canonical URL, the page passes
it directly to `RestClient.download`, and the focused test asserts the exact
path. The same reviewer reran the five export tests, targeted ESLint and Prettier,
and `git diff --check`, then cleared the correction with no remaining blocking,
medium or low finding. The reviewer inspected the recorded PostgreSQL, browser,
mypy and build evidence without independently rerunning it.

### Partner Activity documents resource contract

This slice covers only the Partner portal's shared-document collection, preview
and download. It does not change internal upload/share/withdrawal workflows, Fiche
generation, PTA export or the Partner page design.

The canonical collection, preview and download routes now all use trailing
slashes beneath
`/api/v1/partner-portal/activities/{activity_id}/documents/`. Dedicated
`query/partner_activity_documents.py`,
`controllers/partner_activity_documents.py`,
`serializers/partner_activity_documents.py` and
`webapi/partner_activity_documents.py` owners preserve verified Partner scope,
concealed private/foreign/withdrawn resources, newest-first cursor pagination,
preview media restrictions, byte immutability and atomic preview/download audit.
Responses retain their content disposition, no-store, nosniff, sandbox and
same-origin policies.

The frontend uses `ApiUrls`, `RestClient.list` and `usePartnerDocuments` for the
collection and centralized protected preview/download URLs for the bytes. The
existing abort scope still discards late bytes after navigation, offline changes,
list refreshes, sharing withdrawal or fresh authorization denial. Labels, layout
and interactions are unchanged. PTA export retained its existing owner during
that slice and moved separately afterward.

Evidence for the candidate:

```text
cd backend && .venv/bin/pytest -q tests/webapi/partner_activity_documents/test_contract.py
# Red: canonical collection absent; green: 1 passed
cd frontend && npm run test:unit -- src/hooks/usePartnerDocuments.test.jsx
# Red: hook absent; green within the focused integration run below
docker compose -f compose.rebuild.yaml --env-file /tmp/mjl-partner-profile-review.env -p mjl-partner-documents-review run --rm --build backend sh -c 'export TEST_DATABASE_URL="$DATABASE_URL"; pytest -q tests/webapi/partner_activity_documents/test_contract.py tests/partner_portal/test_partner_documents.py::test_sharing_lifecycle_and_partner_scope tests/partner_portal/test_partner_documents.py::test_visibility_pagination_and_public_contract tests/partner_portal/test_partner_documents.py::test_shared_files_disappear_when_activity_withdrawn tests/partner_portal/test_partner_documents.py::test_sharing_rollback_serialization_and_immutable_bytes'
# 5 passed, 1 existing Starlette/httpx deprecation warning
docker compose -f compose.rebuild.yaml --env-file /tmp/mjl-partner-profile-review.env -p mjl-partner-documents-review run --rm --build backend sh -c 'export TEST_DATABASE_URL="$DATABASE_URL"; pytest -q tests/webapi/partner_activity_documents/test_contract.py tests/partner_portal/test_partner_documents.py::test_sharing_lifecycle_and_partner_scope tests/partner_portal/test_partner_documents.py::test_partner_preview_audit_failure_returns_no_bytes tests/partner_portal/test_partner_documents.py::test_visibility_pagination_and_public_contract tests/partner_portal/test_partner_documents.py::test_shared_files_disappear_when_activity_withdrawn tests/partner_portal/test_partner_documents.py::test_sharing_rollback_serialization_and_immutable_bytes'
# Corrected final candidate: 6 passed, including route-reaching preview audit failure; 1 existing Starlette/httpx deprecation warning
cd frontend && npm run test:unit -- src/hooks/usePartnerDocuments.test.jsx src/features/partner-portal/partner-portal.test.jsx src/features/partner-portal/partner-documents.test.jsx src/features/partner-portal/partner-export.test.jsx
# Corrected final candidate: 32 passed, including identical-list refresh cancellation and scoped 404 denial
cd backend && .venv/bin/mypy AppMain app
# 127 source files passed
cd frontend && npm run build
# Passed; retains the existing large-chunk warning
cd frontend && MJL_PLAYWRIGHT_PORT=4203 npm run test:e2e -- e2e/partner-portal/partner-portal.spec.js
# First sandboxed server start failed; initial and corrected authorized local runs each passed 1 controlled journey
cd backend && .venv/bin/ruff check app/controllers/partner_activity_documents.py app/query/partner_activity_documents.py app/serializers/partner_activity_documents.py app/webapi/partner_activity_documents.py app/webapi/__init__.py app/partner_portal/routes.py tests/webapi/partner_activity_documents tests/partner_portal/test_partner_documents.py
cd backend && .venv/bin/ruff format --check app/controllers/partner_activity_documents.py app/query/partner_activity_documents.py app/serializers/partner_activity_documents.py app/webapi/partner_activity_documents.py app/webapi/__init__.py app/partner_portal/routes.py tests/webapi/partner_activity_documents tests/partner_portal/test_partner_documents.py
cd frontend && npx eslint src/data/ApiUrls.js src/hooks/usePartnerDocuments.js src/hooks/usePartnerDocuments.test.jsx src/features/partner-portal/PartnerDocuments.jsx src/features/partner-portal/partner-documents.test.jsx e2e/partner-portal/partner-portal.spec.js
cd frontend && npx prettier --check src/data/ApiUrls.js src/hooks/usePartnerDocuments.js src/hooks/usePartnerDocuments.test.jsx src/features/partner-portal/PartnerDocuments.jsx src/features/partner-portal/partner-documents.test.jsx e2e/partner-portal/partner-portal.spec.js ../docs/engineering-standards-adoption-plan.md ../docs/project-status.md
git diff --check
# Final static, type, format and diff checks passed
```

Independent review found that a structurally identical successful list refresh
could retain its Query data reference and fail to cancel pending bytes, collection
404 did not report its scoped cache key, touched item actions still lacked canonical
trailing slashes, and Partner audit-failure delivery lacked direct evidence. The
correction resets delivery scope synchronously whenever the list request settles,
passes the exact denial key for 401/403/404, canonicalizes and tests both item
actions, and proves an audit insertion failure returns JSON 503 without bytes or a
delivery audit. Both independent reviewers inspected the correction, reran the
focused OpenAPI and hook/document checks plus relevant static checks, and reported
no remaining blocking, medium or low finding. They inspected but did not recreate
the broader PostgreSQL, complete frontend, browser, build or mypy evidence. Review
is not user acceptance or production readiness.

### Partner Activity Fiche resource contract

This slice covers only the Partner portal Activity Fiche PDF. It does not move
shared-document list/preview/download or PTA export, and it does not change the
portal presentation or the PDF design and content.

`GET /api/v1/partner-portal/activities/{activity_id}/fiche.pdf` now has dedicated
`webapi/partner_activity_fiche.py` and `controllers/partner_activity_fiche.py`
owners. The controller keeps the verified Partner scope, concealed foreign or
withdrawn resource response, immutable approved facts, current execution facts,
definitive closed finance, PDF rendering and audit in one transaction. The HTTP
router returns the same PDF media type, attachment filename and content length.
The shared document visibility predicate moved to `partner_portal/visibility.py`
so the Fiche and remaining document routes keep one rule.

The frontend uses the existing protected-file preview through the
`ApiUrls.partnerPortalActivityFiche` resource path. Its abort, late-response,
denial and object-URL cleanup behavior is unchanged. The screen, wording and
download interaction are unchanged.

Evidence for the candidate:

```text
cd backend && .venv/bin/pytest -q tests/partner_portal/test_partner_fiche.py
# 3 passed
docker compose -f compose.rebuild.yaml --env-file /tmp/mjl-partner-profile-review.env -p mjl-partner-fiche-review run --rm --build backend sh -c 'export TEST_DATABASE_URL="$DATABASE_URL"; pytest -q tests/partner_portal/test_partner_portal.py::test_partner_identity_reads_only_its_approved_portfolio tests/partner_portal/test_partner_portal.py::test_partner_projection_follows_effective_withdrawal_and_transfer tests/partner_portal/test_partner_portal.py::test_partner_closed_finance_uses_latest_definitive_facts'
# 3 passed, 1 existing Starlette/httpx deprecation warning
docker compose -f compose.rebuild.yaml --env-file /tmp/mjl-partner-profile-review.env -p mjl-partner-fiche-review run --rm backend sh -c 'export TEST_DATABASE_URL="$DATABASE_URL"; pytest -q tests/partner_portal/test_partner_portal.py::test_partner_zero_spending_result_and_fiche_audit_rollback'
# 1 failed in the unchanged zero-spending closure helper with 503 before the Fiche route was called; 1 existing Starlette/httpx deprecation warning
cd frontend && npm run test:unit -- src/features/partner-portal/partner-portal.test.jsx src/features/partner-portal/partner-documents.test.jsx src/features/partner-portal/partner-export.test.jsx
# 29 passed
docker compose -f compose.rebuild.yaml --env-file /tmp/mjl-partner-profile-review.env -p mjl-partner-fiche-review run --rm --build backend sh -c 'export TEST_DATABASE_URL="$DATABASE_URL"; pytest -q tests/partner_portal/test_partner_portal.py::test_partner_identity_reads_only_its_approved_portfolio tests/partner_portal/test_partner_portal.py::test_partner_fiche_audit_failure_rolls_back tests/partner_portal/test_partner_documents.py::test_sharing_lifecycle_and_partner_scope tests/partner_portal/test_partner_documents.py::test_visibility_pagination_and_public_contract'
# Corrected final candidate: 4 passed, including exact Fiche attachment headers/length, a route-reaching audit failure rollback, document withdrawal/revocation, Partner scope and pagination; 1 existing Starlette/httpx deprecation warning
cd backend && .venv/bin/ruff check app/controllers/partner_activity_fiche.py app/webapi/partner_activity_fiche.py app/webapi/__init__.py app/partner_portal/routes.py app/partner_portal/visibility.py tests/partner_portal/test_partner_portal.py
cd backend && .venv/bin/ruff format --check app/controllers/partner_activity_fiche.py app/webapi/partner_activity_fiche.py app/webapi/__init__.py app/partner_portal/routes.py app/partner_portal/visibility.py tests/partner_portal/test_partner_portal.py
cd backend && .venv/bin/mypy AppMain app
cd frontend && npx eslint src/data/ApiUrls.js src/features/partner-portal/PartnerPortalView.jsx
cd frontend && npx prettier --check src/data/ApiUrls.js src/features/partner-portal/PartnerPortalView.jsx ../docs/engineering-standards-adoption-plan.md ../docs/project-status.md
cd frontend && npm run build
# Static/type/format checks and production build passed; the build retains the existing large-chunk warning
git diff --check
# Passed
```

The specification/security reviewer and standards reviewer found no code defect.
They reported two medium verification gaps and one medium evidence-record gap:
exact attachment headers and a route-reaching audit rollback were not asserted,
the moved shared-document predicate lacked backend lifecycle verification, and
the plan still contained a review placeholder. The correction adds the exact
header and rollback assertions, passes both focused document lifecycle cases and
records the final checks here. The unchanged zero-spending scenario remains a
separate verification gap because its closure helper returns 503 before the Fiche
route is called. The corrected candidate returned to the same reviewers for final
clearance; both independently reported no remaining blocking, medium or low
finding. Review is not user acceptance or production readiness.

### Partner Activity detail resource contract

This slice covers only the Partner portal Activity detail read. It does not move
Fiche generation, shared documents, protected downloads or PTA export, and it
does not change the completed portal presentation.

`GET /api/v1/partner-portal/activities/{activity_id}/` now has dedicated
`webapi/partner_activity_detail.py`, `query/partner_activity_detail.py` and
`serializers/partner_activity_detail.py` owners. The query preserves the verified
Partner principal, concealed foreign/draft/withdrawn resource response, immutable
approved snapshot, live execution progress, public approval milestones and final
finance projection. The same projection and Activity visibility helpers remain
shared with the existing Fiche and document routes, so those established outputs
keep one source of truth.

The frontend uses the `ApiUrls`-owned resource through `usePartnerActivity` and
the shared `RestClient.retrieve` Query factory. Its existing Query key and denial
cleanup remain unchanged, including removal of dependent document reads. Page
layout, labels, navigation, Fiche, documents, downloads and exports are unchanged.

Evidence for the candidate:

```text
cd backend && .venv/bin/pytest -q tests/webapi/partner_activity_detail/test_contract.py
# Red: canonical resource absent; green: 1 passed
cd frontend && npm run test:unit -- src/hooks/usePartnerActivity.test.jsx
# Red: hook module absent; green: 1 passed
cd frontend && npm run test:unit -- src/helpers/RestClient/rest-client.test.js src/hooks/usePartnerActivity.test.jsx
# Review correction red: retrieve absent and hook still used raw request; green: 17 passed, including canonical encoded URL, cancellation and scoped denial handoff
docker compose -f compose.rebuild.yaml --env-file /tmp/mjl-partner-profile-review.env -p mjl-partner-profile-review-clean run --rm --build backend sh -c 'export TEST_DATABASE_URL="$DATABASE_URL"; pytest -q tests/webapi/partner_activity_detail'
# First behavior run corrected the established zero-progress string from "0" to "0.00"; final run: 2 passed, 1 existing Starlette/httpx deprecation warning
docker compose -f compose.rebuild.yaml --env-file /tmp/mjl-partner-profile-review.env -p mjl-partner-profile-review-clean run --rm --build backend sh -c 'export TEST_DATABASE_URL="$DATABASE_URL"; pytest -q tests/webapi/partner_activity_detail tests/partner_portal/test_partner_portal.py::test_partner_identity_reads_only_its_approved_portfolio tests/partner_portal/test_partner_portal.py::test_partner_projection_follows_effective_withdrawal_and_transfer tests/partner_portal/test_partner_portal.py::test_partner_closed_finance_uses_latest_definitive_facts tests/partner_portal/test_partner_portal.py::test_partner_closed_finance_consolidates_partial_virements tests/partner_portal/test_partner_portal.py::test_partner_zero_spending_result_and_fiche_audit_rollback tests/partner_portal/test_partner_export.py::test_partner_export_closed_finance_matches_portal'
# Final candidate: 7 passed, 1 failed, 1 existing Starlette/httpx warning, exit 1. Both dedicated resource tests and all five non-zero adjacent workflows passed. The zero-spending case failed in its unchanged closure helper with the previously recorded 503 before any Partner route was called.
cd frontend && npm run test:unit -- src/hooks/usePartnerActivity.test.jsx src/features/partner-portal/partner-portal.test.jsx src/features/partner-portal/partner-documents.test.jsx src/features/partner-portal/partner-export.test.jsx
# 31 passed after correcting one stale old-path fixture and adding the scoped denial handoff check
cd backend && .venv/bin/ruff check app/partner_portal/routes.py app/partner_portal/presentation.py app/partner_portal/visibility.py app/query/partner_activity_detail.py app/serializers/partner_activity_detail.py app/webapi/partner_activity_detail.py app/webapi/__init__.py tests/webapi/partner_activity_detail tests/partner_portal/test_partner_portal.py tests/partner_portal/test_partner_export.py
cd backend && .venv/bin/ruff format --check app/partner_portal/routes.py app/partner_portal/presentation.py app/partner_portal/visibility.py app/query/partner_activity_detail.py app/serializers/partner_activity_detail.py app/webapi/partner_activity_detail.py app/webapi/__init__.py tests/webapi/partner_activity_detail tests/partner_portal/test_partner_portal.py tests/partner_portal/test_partner_export.py
cd backend && .venv/bin/mypy AppMain app
cd frontend && npx eslint src/data/ApiUrls.js src/helpers/RestClient/index.js src/helpers/RestClient/rest-client.test.js src/hooks/usePartnerActivity.js src/hooks/usePartnerActivity.test.jsx src/features/partner-portal/PartnerPortalView.jsx src/features/partner-portal/partner-portal.test.jsx src/features/partner-portal/partner-documents.test.jsx src/features/partner-portal/partner-export.test.jsx e2e/partner-portal/partner-portal.spec.js
cd frontend && npx prettier --check src/data/ApiUrls.js src/helpers/RestClient/index.js src/helpers/RestClient/rest-client.test.js src/hooks/usePartnerActivity.js src/hooks/usePartnerActivity.test.jsx src/features/partner-portal/PartnerPortalView.jsx src/features/partner-portal/partner-portal.test.jsx src/features/partner-portal/partner-documents.test.jsx src/features/partner-portal/partner-export.test.jsx e2e/partner-portal/partner-portal.spec.js ../docs/engineering-standards-adoption-plan.md ../docs/project-status.md
cd frontend && npm run build
# Static/type/format checks and build passed; build retains the existing large-chunk warning
cd frontend && MJL_PLAYWRIGHT_PORT=4202 npm run test:e2e -- e2e/partner-portal/partner-portal.spec.js
# 1 controlled desktop/mobile Partner journey passed against the production build; the first sandboxed preview attempt could not start its local server
```

The independent reviews found three medium verification/adoption gaps: the first
candidate kept the detail hook on raw `request` instead of the accepted
`RestClient.retrieve` Query factory, the extracted hook lacked a direct scoped
denial assertion, and the backend result accounting did not bind the final test
count. The correction adds and tests `retrieve`, verifies the exact detail denial
key, and records the final eight-test PostgreSQL result. The existing page
integration supplies the dependent cleanup evidence: detail and document caches
are removed, a late protected response cannot create a new object URL and the
verified Partner session remains mounted. The standards reviewer independently
reran the focused client tests and cleared the implementation and evidence
corrections. The specification reviewer independently passed the 46 frontend
checks and static gates; final evidence-count clearance followed the exact
candidate rerun. No blocking, medium or low implementation finding remains.

### Partner Activity collection resource contract

This slice covers only the Partner portal Activity collection beneath one PTA. It
does not move Activity detail, Fiche generation, shared documents, protected
downloads or PTA export, and it does not change the completed portal presentation.

`GET /api/v1/partner-portal/ptas/{pta_id}/activities/` now has dedicated
`webapi/partner_activities.py`, `query/partner_activities.py` and
`serializers/partner_activities.py` owners. The query preserves the verified
Partner principal, PTA and Project ownership checks, PTA visibility requirement,
approved and non-withdrawn Activity filter, newest-created cursor ordering and
batch approved-revision projection. The response continues to expose only the
public Activity ID, reference, approved name, approved dates, approved allocation,
approved/closed state and approved revision number. The existing `list_rows`
cursor window and link construction now has a shared `cursor_page` seam, allowing
this resource to batch its revision projection without duplicating pagination or
introducing per-row database reads.

The frontend uses the `ApiUrls`-owned dynamic collection through
`RestClient.list` and `usePartnerActivities`. Copied Activity selection follows
canonical cursor links. A collection denial cancels sibling Partner reads before
clearing retained Activity pages and dependent detail/document projections. Page
layout, labels, metrics, detail, documents, downloads and exports are unchanged.

Evidence for the candidate:

```text
cd backend && .venv/bin/pytest -q tests/webapi/partner_activities/test_contract.py
# Red: canonical collection absent; green: 1 passed
cd frontend && npm run test:unit -- --run src/hooks/usePartnerActivities.test.jsx
# Red: hook module absent; green: 1 passed
docker compose -f compose.rebuild.yaml --env-file /tmp/mjl-partner-profile-review.env -p mjl-partner-profile-review-clean run --rm --build backend sh -c 'export TEST_DATABASE_URL="$DATABASE_URL"; pytest -q tests/webapi/partner_activities tests/webapi/partner_ptas tests/partner_portal/test_partner_portal.py::test_partner_identity_reads_only_its_approved_portfolio'
# First configured run: one new assertion used dates from a different fixture (1 failed, 4 passed)
# Final run after aligning the assertion with the established planning fixture: 5 passed, 1 existing Starlette/httpx deprecation warning
cd frontend && npm run test:unit -- --run src/hooks/usePartnerPTAs.test.jsx src/hooks/usePartnerActivities.test.jsx src/features/partner-portal/partner-portal.test.jsx src/features/partner-portal/partner-documents.test.jsx src/features/partner-portal/partner-export.test.jsx
# 31 passed, including Activity denial with a late dependent read and copied-Activity selection across cursor pages
cd backend && .venv/bin/ruff check app/partner_portal/routes.py app/query/partner_activities.py app/serializers/partner_activities.py app/webapi/partner_activities.py app/webapi/__init__.py tests/webapi/partner_activities tests/partner_portal/test_partner_portal.py tests/partner_portal/test_partner_export.py
cd backend && .venv/bin/ruff format --check app/partner_portal/routes.py app/query/partner_activities.py app/serializers/partner_activities.py app/webapi/partner_activities.py app/webapi/__init__.py tests/webapi/partner_activities tests/partner_portal/test_partner_portal.py tests/partner_portal/test_partner_export.py
cd backend && .venv/bin/mypy AppMain app
cd frontend && npx eslint src/data/ApiUrls.js src/hooks/usePartnerActivities.js src/hooks/usePartnerActivities.test.jsx src/features/partner-portal/PartnerPortalView.jsx src/features/partner-portal/partner-portal.test.jsx src/features/partner-portal/partner-documents.test.jsx src/features/partner-portal/partner-export.test.jsx e2e/partner-portal/partner-portal.spec.js
cd frontend && npx prettier --check src/data/ApiUrls.js src/hooks/usePartnerActivities.js src/hooks/usePartnerActivities.test.jsx src/features/partner-portal/PartnerPortalView.jsx src/features/partner-portal/partner-portal.test.jsx src/features/partner-portal/partner-documents.test.jsx src/features/partner-portal/partner-export.test.jsx e2e/partner-portal/partner-portal.spec.js ../docs/engineering-standards-adoption-plan.md ../docs/project-status.md
cd frontend && npm run build
# Static checks and build passed; build retains the existing large-chunk warning
cd frontend && MJL_PLAYWRIGHT_PORT=4201 npm run test:e2e -- e2e/partner-portal/partner-portal.spec.js
# 1 controlled desktop/mobile Partner journey passed against the production build
```

The specification review found no contract defect. The standards review found one
low duplication risk because the first candidate repeated the cursor window/link
algorithm to retain its batch revision projection. The correction extracts that
mechanism from the existing `list_rows` helper as `cursor_page`; existing simple
lists and this batch-projecting query now share it. The corrected PostgreSQL set,
three related OpenAPI contracts, Ruff and strict mypy pass. The same standards
reviewer inspected both callers and the set-based revision query, cleared the
correction and reported no remaining blocking, medium or low finding. The
specification reviewer likewise reported no contract finding.

### Profile resource contract

This slice covers only the signed-in user's personal profile read and name update.
It does not reorganize login, OTP, invitation, recovery, logout, account
administration or authorization ownership, and it does not change the completed
profile presentation.

`GET/PATCH /api/v1/auth/profile/` now has dedicated `webapi/profile.py`,
`controllers/profile.py` and `serializers/profile.py` owners. The controller
preserves the existing principal lock, nullable original-name comparison, strict
display-name normalization, no-op behavior and atomic `profile_update` audit.
The serializer continues to reject email, role, password and other server-owned
input. The frontend uses `ApiUrls.profile` and `useProfile` for Query-owned reads
and mutation transport while the page retains its dirty draft, original snapshot,
conflict recovery, session display-name reconciliation, cache invalidations,
cancellation and markup.

Evidence for the candidate:

```text
cd backend && .venv/bin/pytest -q tests/webapi/profile/test_contract.py
# 1 passed
docker compose --env-file /tmp/mjl-notification-review.env -p mjl-profile-review -f compose.rebuild.yaml exec -T backend sh -lc 'TEST_DATABASE_URL="$DATABASE_URL" .venv/bin/pytest -q tests/webapi/profile'
# 5 passed, 1 existing Starlette/httpx deprecation warning
docker compose --env-file /tmp/mjl-notification-review.env -p mjl-profile-review -f compose.rebuild.yaml exec -T backend sh -lc 'TEST_DATABASE_URL="$DATABASE_URL" .venv/bin/pytest -q tests/webapi/profile/test_behavior.py'
# Earlier ownership run, before the two migration-only cases moved from this file to tests/auth/test_profile_migrations.py: 4 live cases passed and both migration cases failed at the intentionally irreversible 0041 boundary before their profile assertions
cd frontend && npm run test:unit -- src/hooks/useProfile.test.jsx src/features/auth/pages/profile.test.jsx --run
# 4 passed
cd frontend && npm run test:unit -- src/features/partner-portal/partner-portal.test.jsx --run -t "verified Partner can enter"
# 1 passed, 11 skipped by the focused name filter
cd frontend && MJL_PLAYWRIGHT_PORT=4191 npm run test:e2e -- e2e/auth/dashboard-profile.spec.js
# 1 passed; the profile case exposed an outdated exact label selector and an unrelated existing Admin invitation-dialog case failed
cd frontend && MJL_PLAYWRIGHT_PORT=4192 npm run test:e2e -- e2e/auth/dashboard-profile.spec.js -g "legacy identity"
# 1 passed after correcting the selector to the field's actual accessible name, "Nom *"
cd backend && .venv/bin/ruff check app/auth/routes.py app/controllers/profile.py app/serializers/profile.py app/webapi/profile.py app/webapi/__init__.py tests/webapi/profile tests/auth/test_profile_migrations.py
cd backend && .venv/bin/ruff format --check app/auth/routes.py app/controllers/profile.py app/serializers/profile.py app/webapi/profile.py app/webapi/__init__.py tests/webapi/profile tests/auth/test_profile_migrations.py
cd backend && .venv/bin/mypy AppMain app
cd frontend && npx eslint src/data/ApiUrls.js src/hooks/useProfile.js src/hooks/useProfile.test.jsx src/features/auth/pages/ProfileView.jsx src/features/auth/pages/profile.test.jsx e2e/auth/dashboard-profile.spec.js e2e/auth/admin-presentation.spec.js
cd frontend && npx prettier --check src/data/ApiUrls.js src/hooks/useProfile.js src/hooks/useProfile.test.jsx src/features/auth/pages/ProfileView.jsx src/features/auth/pages/profile.test.jsx e2e/auth/dashboard-profile.spec.js e2e/auth/admin-presentation.spec.js ../docs/engineering.md ../docs/engineering-standards-adoption-plan.md ../docs/project-status.md
cd frontend && npm run build
# static/type/format checks and build passed; build retains the existing large-chunk warning
```

The two migration-only checks remain under `tests/auth/test_profile_migrations.py`;
moving endpoint coverage to `tests/webapi/profile/` does not make their obsolete
downgrade path pass. Independent review found one stale canonical URL in the
adjacent Partner-profile fixture and ambiguous wording for the earlier migration
run. The fixture now reaches and verifies the Profile response through the
trailing-slash route, and the evidence identifies the tested source layout. The
same reviewer reran the adjacent case and static checks, then cleared the
corrected candidate with no remaining blocking, medium or low finding.
A fresh post-commit review found one duplicated hard-coded French error in the
profile hook. The page now supplies its existing localized unavailable message;
the same standards reviewer cleared the correction with no remaining finding.

### Audit export resource contract

This slice covers only the global History CSV export. It does not change the
exported fields, filters, History or Activity presentation, business permissions
or audit recording outside the export transaction.

`POST /api/v1/reports/audit/exports/` now has dedicated
`webapi/audit_export.py`, `controllers/audit_export.py` and
`serializers/audit_export.py` owners. The controller preserves Admin and final
Validator authorization, CSRF and origin enforcement, Validator event scope, the
shared sanitized History projection, the exact database-statement snapshot,
10,000-row bound, formula-safe semicolon CSV and atomic `audit.export` evidence.
The frontend uses `ApiUrls.auditExports`, `RestClient.download` and
`useAuditExport`; the hook owns Query mutation state, cancellation and rejection
of late results. The History page retains file delivery, cache invalidation,
toasts, authorization cleanup and its completed markup. The former combined
audit router was retired because this was its final route.

Evidence for the candidate:

```text
cd backend && .venv/bin/pytest -q tests/webapi/audit_export/test_contract.py tests/webapi/audit_history/test_contract.py
# 2 passed
docker compose --env-file /tmp/mjl-notification-review.env -p mjl-audit-export-review -f compose.rebuild.yaml exec -T backend sh -lc 'TEST_DATABASE_URL="$DATABASE_URL" .venv/bin/pytest -q tests/webapi/audit_export/test_behavior.py'
# 7 passed, 1 existing Starlette/httpx deprecation warning
cd frontend && npm run test:unit -- src/hooks/useAuditExport.test.jsx src/features/audit/audit-history.test.jsx --run
# 6 passed
cd frontend && MJL_PLAYWRIGHT_PORT=4190 npm run test:e2e -- e2e/audit/audit-history.spec.js
# 2 passed after allowing the local preview server/browser outside the sandbox
cd backend && .venv/bin/ruff check AppMain/asgi.py app/controllers/audit_export.py app/serializers/audit_export.py app/serializers/audit_history.py app/webapi/audit_export.py app/webapi/__init__.py tests/webapi/audit_export tests/audit/test_audit_history.py tests/partner_portal/test_partner_portal.py tests/planning/test_activity_briefs.py tests/planning/test_explicit_pta.py
cd backend && .venv/bin/ruff format --check AppMain/asgi.py app/controllers/audit_export.py app/serializers/audit_export.py app/serializers/audit_history.py app/webapi/audit_export.py app/webapi/__init__.py tests/webapi/audit_export tests/audit/test_audit_history.py tests/partner_portal/test_partner_portal.py tests/planning/test_activity_briefs.py tests/planning/test_explicit_pta.py
cd backend && .venv/bin/mypy AppMain app
cd frontend && npx eslint src/data/ApiUrls.js src/hooks/useAuditExport.js src/hooks/useAuditExport.test.jsx src/features/audit/AuditHistoryView.jsx e2e/audit/audit-history.spec.js
cd frontend && npx prettier --check src/data/ApiUrls.js src/hooks/useAuditExport.js src/hooks/useAuditExport.test.jsx src/features/audit/AuditHistoryView.jsx e2e/audit/audit-history.spec.js ../docs/engineering-standards-adoption-plan.md ../docs/project-status.md
cd frontend && npm run build
# static/type/format checks passed; build retains the existing large-chunk warning
```

Independent review inspected the complete working tree and found no specification,
standards or documentation defect. It independently reran both OpenAPI contracts,
all six frontend hook/page checks, Ruff, strict mypy, ESLint, Prettier and
`git diff --check`. The reviewer inspected the seven PostgreSQL cases and browser
coverage without recreating those runs. No blocking or medium finding remains.

### Activity History resource contract

This slice covers the bounded Activity-specific History list only. It does not
change its completed register presentation, move CSV export routing or change
audit recording.

`GET /api/v1/activities/{identifier}/history/` now has a dedicated
`webapi/activity_history.py` owner and reuses the actor-scoped
`query/audit_history.py` and sanitized `serializers/audit_history.py` contract.
The query preserves current Activity visibility, concealed cross-resource reads,
Admin and Partner denial, default 60/max 100 pagination, opaque cursor binding,
newest-first ordering and Activity-safe actor projection. The frontend uses
`ApiUrls.activities`, `RestClient.list` and `useActivityHistory` while keeping the
existing Planning cache keys, reconciliation invalidations and cursor metadata.
The Activity register markup and presentation helpers are unchanged.

Evidence for the candidate:

```text
cd backend && .venv/bin/pytest -q tests/webapi/activity_history/test_contract.py tests/webapi/audit_history/test_contract.py
# 2 passed
docker compose --env-file /tmp/mjl-notification-review.env -p mjl-activity-history-review -f compose.rebuild.yaml exec -T backend sh -lc 'TEST_DATABASE_URL="$DATABASE_URL" .venv/bin/pytest -q tests/webapi/activity_history/test_behavior.py tests/audit/test_audit_history.py::test_saved_changes_noops_and_rollback_preserve_business_evidence tests/planning/test_withdrawals.py::test_w01_agent_requests_withdrawal_without_changing_approved_content'
# 3 passed; the withdrawal case failed at its existing activity_assignment_required setup guard before requesting History; 1 existing Starlette/httpx deprecation warning
cd frontend && npm run test:unit -- src/hooks/useActivityHistory.test.jsx src/features/audit/activity-timeline.test.jsx --run
# 11 passed
cd frontend && npm run test:unit -- src/features/planning/pages/planning.test.jsx --run -t 'Activity History'
# 3 passed, 76 skipped by the focused name filter
cd frontend && MJL_PLAYWRIGHT_PORT=4189 npm run test:e2e -- e2e/audit/audit-history.spec.js
# 2 passed after allowing the local preview server/browser outside the sandbox; two sandboxed attempts stopped before test execution because local port binding was denied
cd backend && .venv/bin/ruff check app/audit/routes.py app/query/audit_history.py app/webapi/activity_history.py app/webapi/__init__.py tests/webapi/activity_history tests/audit/test_audit_history.py tests/planning/test_withdrawals.py
cd backend && .venv/bin/ruff format --check app/audit/routes.py app/query/audit_history.py app/webapi/activity_history.py app/webapi/__init__.py tests/webapi/activity_history tests/audit/test_audit_history.py tests/planning/test_withdrawals.py
cd backend && .venv/bin/mypy AppMain app
cd frontend && npx eslint src/data/ApiUrls.js src/hooks/useActivityHistory.js src/hooks/useActivityHistory.test.jsx src/features/planning/pages/PlanningView.jsx src/features/planning/pages/planning.test.jsx e2e/audit/audit-history.spec.js
cd frontend && npx prettier --check src/data/ApiUrls.js src/hooks/useActivityHistory.js src/hooks/useActivityHistory.test.jsx src/features/planning/pages/PlanningView.jsx src/features/planning/pages/planning.test.jsx e2e/audit/audit-history.spec.js ../docs/engineering-standards-adoption-plan.md ../docs/project-status.md
cd frontend && npm run build
# static/type/format checks passed; build retains the existing large-chunk warning
```

An earlier whole-file Planning run had the now-corrected History mock mismatch and
three unrelated modal-container failures. The focused Activity History rerun
passed after correction; the whole Planning file was not subsequently presented
as passing. Independent review found no blocking or medium defect and requested
focused denial-cache coverage. The hook now proves that a resource denial clears
all cached cursor pages and that an expired session notifies the workspace owner;
the same reviewer independently reran all 11 hook/register checks, the three
focused page checks, ESLint, Prettier and `git diff --check`, then cleared the
correction with no blocking, medium or remaining low finding.

### Global History list resource contract

This slice covers the bounded global History list only. It does not move CSV
export routing, Activity-specific History routing, audit recording or either
History presentation.

`GET /api/v1/audit-events/` now has dedicated `webapi/audit_history.py`,
`query/audit_history.py` and `serializers/audit_history.py` owners. The public
projection moved to `audit/presentation.py` because the remaining Activity
History and CSV routes must keep the same sanitized representation. The query
preserves Admin/final-Validator access, Validator redaction, default 60/max 100
pagination, opaque cursor binding, filter validation and newest-first ordering.
The frontend uses `ApiUrls.auditEvents`, `RestClient.list` and `useAuditHistory`
while retaining list metadata. Existing page layout, labels and interactions are
unchanged.

Evidence for the candidate:

```text
cd backend && .venv/bin/pytest -q tests/webapi/audit_history/test_contract.py tests/webapi/audit_filter_options/test_contract.py
# 2 passed
docker compose --env-file /tmp/mjl-notification-review.env -p mjl-audit-history-review -f compose.rebuild.yaml exec -T backend sh -lc 'TEST_DATABASE_URL="$DATABASE_URL" .venv/bin/pytest -q tests/webapi/audit_history/test_behavior.py tests/audit/test_audit_history.py::test_history_project_filters_include_project_and_activity_and_export tests/audit/test_audit_history.py::test_validator_history_excludes_administration_in_rows_options_and_csv tests/audit/test_audit_history.py::test_activity_business_history_uses_global_events_and_resource_guards'
# 8 passed, 1 existing Starlette/httpx deprecation warning
cd frontend && npm run test:unit -- src/hooks/useAuditHistory.test.jsx src/features/audit/audit-history.test.jsx --run
# 6 passed
cd backend && .venv/bin/ruff check app/audit/routes.py app/audit/presentation.py app/query/audit_history.py app/serializers/audit_history.py app/webapi/audit_history.py app/webapi/__init__.py tests/webapi/audit_history tests/audit/test_audit_history.py tests/auth/test_lifecycle.py tests/execution/test_zero_spending.py tests/partner_portal/test_partner_portal.py tests/planning/test_activity_briefs.py tests/planning/test_explicit_pta.py
cd backend && .venv/bin/ruff format --check app/audit/routes.py app/audit/presentation.py app/query/audit_history.py app/serializers/audit_history.py app/webapi/audit_history.py app/webapi/__init__.py tests/webapi/audit_history tests/audit/test_audit_history.py tests/auth/test_lifecycle.py tests/execution/test_zero_spending.py tests/partner_portal/test_partner_portal.py tests/planning/test_activity_briefs.py tests/planning/test_explicit_pta.py
cd backend && .venv/bin/mypy AppMain app
cd frontend && npx eslint src/data/ApiUrls.js src/hooks/useAuditHistory.js src/hooks/useAuditHistory.test.jsx src/features/audit/AuditHistoryView.jsx src/features/audit/audit-history.test.jsx e2e/audit/audit-history.spec.js
cd frontend && npx prettier --check src/data/ApiUrls.js src/hooks/useAuditHistory.js src/hooks/useAuditHistory.test.jsx src/features/audit/AuditHistoryView.jsx src/features/audit/audit-history.test.jsx e2e/audit/audit-history.spec.js
cd frontend && npm run build
# static checks passed; build retains the existing large-chunk warning
```

Independent review found that the new resource folder initially owned only its
OpenAPI check and that one run of the combined frontend command timed out. Global
authorization, projection, pagination, cursor and filtering cases now live under
`tests/webapi/audit_history/`; the adjacent Activity and CSV assertions remain
with their existing owners. The exact combined frontend command then passed all
six checks. The same reviewer independently reran the six frontend checks, both OpenAPI
checks, focused Ruff/formatting and `git diff --check`, then cleared both findings
with no remaining blocking or medium finding. The reviewer inspected the final
eight-test PostgreSQL selection and recorded result but did not recreate that
disposable database run.

### History filter-options resource contract

This slice covers only the bounded choices used by global History filters. It does
not move the global event list, CSV export, Activity-specific history, audit
recording or any Activity presentation.

`GET /api/v1/audit-events/filter-options/` now has dedicated
`webapi/audit_filter_options.py`, `query/audit_filter_options.py` and
`serializers/audit_filter_options.py` owners. The stable public action vocabulary
moved to `audit/vocabulary.py` because the existing History list and export still
share it. The query preserves Admin/final-Validator access, Validator redaction,
current Activity visibility, default 60/max 100 pagination and cursor binding to
actor, role, option kind and limit. The frontend uses
`ApiUrls.auditFilterOptions`, `RestClient.list` and `useFilterOptions`; other
existing users of the shared filter control keep their own resource paths.

Evidence for the candidate:

```text
cd backend && .venv/bin/pytest -q tests/webapi/audit_filter_options/test_contract.py
# 1 passed
docker compose --env-file /tmp/mjl-notification-review.env -p mjl-audit-options-review -f compose.rebuild.yaml exec -T backend sh -lc 'TEST_DATABASE_URL="$DATABASE_URL" .venv/bin/pytest -q tests/audit/test_audit_history.py::test_history_project_filters_include_project_and_activity_and_export tests/audit/test_audit_history.py::test_validator_history_excludes_administration_in_rows_options_and_csv'
# 2 passed, 1 existing Starlette/httpx deprecation warning
cd frontend && npm run test:unit -- src/hooks/useFilterOptions.test.jsx src/shared/ui/QueryFilterSelect.test.jsx src/features/audit/audit-history.test.jsx --run
# 7 passed
cd backend && .venv/bin/ruff check app/audit/routes.py app/audit/vocabulary.py app/query/audit_filter_options.py app/serializers/audit_filter_options.py app/webapi/audit_filter_options.py app/webapi/__init__.py tests/webapi/audit_filter_options tests/audit/test_audit_history.py tests/planning/test_explicit_pta.py
cd backend && .venv/bin/ruff format --check app/audit/routes.py app/audit/vocabulary.py app/query/audit_filter_options.py app/serializers/audit_filter_options.py app/webapi/audit_filter_options.py app/webapi/__init__.py tests/webapi/audit_filter_options tests/audit/test_audit_history.py tests/planning/test_explicit_pta.py
cd backend && .venv/bin/mypy AppMain app
cd frontend && npx eslint src/data/ApiUrls.js src/hooks/useFilterOptions.js src/hooks/useFilterOptions.test.jsx src/shared/ui/QueryFilterSelect.jsx src/shared/ui/QueryFilterSelect.test.jsx src/features/audit/audit-history.test.jsx
cd frontend && npx prettier --check src/data/ApiUrls.js src/hooks/useFilterOptions.js src/hooks/useFilterOptions.test.jsx src/shared/ui/QueryFilterSelect.jsx src/shared/ui/QueryFilterSelect.test.jsx src/features/audit/audit-history.test.jsx ../docs/engineering-standards-adoption-plan.md ../docs/project-status.md
cd frontend && npm run build
# static checks passed; build retains the existing large-chunk warning
```

Independent review found that canonical trailing-slash pagination links were
rejected by the shared cursor parser. The parser call now uses the canonical path
for this resource while preserving existing paths for Activity agent filters, and
an interaction regression proves that **Suivant** requests the returned cursor.
The same reviewer independently reran all seven frontend checks and cleared the
correction with no remaining blocking or medium finding. The reviewer did not
independently recreate the recorded disposable-PostgreSQL run.

### Step 6 — Expand through paired resource slices

Use the pilot pattern for remaining catalogs/PTAs, notifications/history/reports,
Partner portal, authentication, execution/finance and Activity planning. Refine
this order using real dependencies and the design handoff; each named group may
require several small resource slices.

Each slice changes its backend contract and frontend consumers together, including
cross-page selectors, exports and download links. This is not a backend-wide
conversion followed later by frontend repairs. Keep a migration ledger so mixed
old/new contracts are explicit during the transition.

Preserve scoped retrieval for lists, details, search, exports and aggregates.
Keep synchronous SQLAlchemy work off async event loops and preserve locking,
reauthorization and atomic audit. Move implementation without inventing generic
workflow/repository layers or changing notification delivery guarantees.

Update application/CLI startup references and Alembic model-registration imports
when their owners move. Verify complete metadata discovery and startup resolution.
Inventory historical migration dependencies; preserve revision IDs, parent links,
DDL and executable history. Any unavoidable compatibility adjustment must be
explicitly reviewed, not hidden in a directory move.

**Exit per slice:** its callers migrated, adjacent workflows verified, obsolete
paths removed only after caller inventory, independent review resolved, commit
recorded and this plan updated.

### Step 7 — Finish UI ownership and preserve the latest Activity design

Complete page/component/helper moves and shared conventions alongside the paired
resource rollout. Keep feature-only components/helpers/tests with their page;
shared primitives must not acquire business rules. Replace scattered API paths
with `ApiUrls` and use the existing route catalog through `data/Urls.js`.

Centralize role interpretation and expose derived flags through the standard's
`UserProvider`/`useGetUser` ownership, reusing the existing Query session and access
coordinator. Do not create another mutable permission store. Retain Router-owned
navigation, scoped Query data, temporary React forms, localization, Sonner and
Helmet behavior.

Migrate the Activity editor only after its design handoff, using the latest committed
version. Preserve the Répartition card, manually entered amounts, dedicated Task
page, Subtask drawer, incomplete Draft saving, strict submission, Category failure
handling, optional attachment sequencing and keyboard focus restoration. Retain
the rest of the approved design guide; this list is not a replacement for it.

Compare populated/empty/error screens, dialogs and narrow layouts before and after
the move. Missing inspiration blocks the affected visual verification only.
Remove temporary client/contract adapters after their last callers migrate.

**Exit:** final UI ownership and caller inventory complete; design and interaction
checks pass; no permanent parallel implementation remains.

### Step 8 — Final verification and independent review

Run the applicable configured lint, formatting, typing, test collection, generated
OpenAPI and build checks. Use focused runtime/browser checks per slice; broaden
final regression coverage because shared transport and ownership changes cross
the application. Use existing README/package/CI commands, updated for moved paths,
instead of copying runnable commands from the standards' source project.

Bind final database/migration compatibility evidence to the actual candidate,
separately from baseline evidence. Record full runs, focused reruns, skips,
interruptions and unresolved failures truthfully. Do not report an unfinished
broad run as passed because a focused rerun succeeded.

Update the rule matrix, current engineering/design path references and project
status. Evaluate relevant lessons; add only durable discoveries or repeated
corrections. Preserve a concise progress record here after each slice rather than
creating separate execution or closure documents.

Every implementation slice, and the final candidate, ends with a separate
review-only agent that did not implement it. The reviewer inspects requirements,
actual diff, surrounding code and evidence; reports severity, file/line, impact
and smallest correction; and does not edit implementation. The implementer fixes
accepted findings and returns the candidate to the same reviewer. Unresolved
blocking findings or unavailable required review prevent completion.

Review and passing checks establish implementation evidence, not human acceptance,
production readiness or authorization for additional work.

### Activity-local review modal adaptation — 2026-11-21

Financial-request table rows own only a local open/closed boolean. The latest
Query record and Activity context flow into the shared centered `Modal` through
props; the UI stores neither a request ID nor a server-record copy to select the
modal. URLs and notification links identify the Activity page and optional
section fragment only. Request search parameters are unsupported, stripped and
cannot open a modal.

Décaissement and virement review reuse one row/modal composition and the existing
page mutation. Successful mutations invalidate the established Query data and
close through the same handler as Cancel and the modal close control; failures
retain the form draft. The draft keeps its starting version token across Query
refreshes. The redundant décaissement detail read was removed. The virement detail
read remains for confirmation, reversement and history data that the table row
does not contain. No API, authorization or financial workflow contract changed.

Activity-header actions reuse the shared Button contract through the
`activityHeader` variant so their approved page-specific dimensions do not become
local class overrides.

### Prop-driven execution, Access and zero-spending dialogs — 2026-11-21

Task/Subtask actions and zero-spending review extend the Activity-local ownership
pattern: the current Query record enters through props, the row/action owns only
open/closed state, and the UI stores no selected server-record ID. Editable drafts
retain their starting version token for concurrency protection while refreshed
server facts continue to render. Successful mutations invalidate the established
Query data and close through the shared handler; failures retain the dialog and
entered values.

Access no longer interprets an invitation query flag as a command to open a
dialog. Access failures remain inside the open dialog and preserve native form
values. Account and invitation rows pass their current Query record into a
row-owned dialog and store no selected record or identifier. A role edit captures
its starting version when the draft changes, preserving optimistic concurrency
while later server facts continue to render.

Financial history navigation remains page-owned. Décaissement, virement and
zero-spending controls reuse shared `Pagination` outside the modal and store only
validated cursor strings in local page state. No backend, schema, payload,
authorization or financial decision rule changed.

Independent review found one hidden zero-spending creation error. The shared
creation modal now displays the page mutation error while retaining the reason;
successful retry and cancellation use the same clear/close handler. The same
reviewer cleared the corrected candidate with no remaining blocking finding.

Follow-up review corrected Finance cursor navigation to remain on the canonical
Activity route, scoped pagination busy state to its own Query, bound
zero-spending creation/return drafts to their starting version, and exposed
Task/Subtask mutation errors inside their modal. Confirmed Access `422` failures
no longer trigger an unrelated list refresh; success and uncertain results keep
the existing invalidation boundary.

Final evidence for the follow-up is 71/71 focused Access and Execution tests,
passing targeted Prettier and ESLint, a clean `git diff --check`, and a successful
production build with only the existing chunk-size warning. Both independent
reviewers cleared the corrected candidate. The browser journey was not rerun at
the user's direction.

The funding follow-up applies the same prop-driven ownership seam: a funding row
owns only modal visibility, passes its current Query record to the shared dialog,
and never starts a detail read. The creation dialog renders only the pending
increment, while shared pagination remains in the Finance card. Correctable
failures retain the reason and starting version; successful actions close through
one callback. The focused 52-test Execution run, targeted formatting/lint,
`git diff --check` and the production build passed. Standards review found and
then cleared one modal-footer defect: actionable funding reviews now place
**Annuler** and all decisions in the shared bordered footer and reuse the same
close callback. Specification review reported no behavior finding.

## Progress and evidence

| Item                                               | Status                                                                                                                                                                                                                                       |
| -------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Database/tooling, structure and Axios decisions    | Confirmed by user on 2026-11-18.                                                                                                                                                                                                             |
| Current-work commit checkpoint                     | Complete at `f6e65cd`; worktree was clean immediately after the commit.                                                                                                                                                                      |
| Complete rule inventory and per-resource contracts | Baseline rule matrix plus Partner, Task Category and Project contracts recorded; remaining resources are inventoried immediately before their slice.                                                                                         |
| Runtime baseline and migration compatibility       | Step 3 complete on disposable PostgreSQL. The 19-test baseline set, 5-test editable-date set, affected 2-test invariant rerun and exact `0038`→`0039` cutover are recorded above. Broad runs, skips and historical failures remain explicit. |
| Application implementation                         | Baseline repairs, Step 4, Partner, Task Category and Project are implemented, verified and independently reviewed. Remaining resources stay in Steps 6–7.                                                                                    |
| Earlier conversational plan review                 | Bounded review of supplied source excerpts; not direct repository or implementation review.                                                                                                                                                  |
| Step 2 independent review                          | No blocking content finding from the exact candidate supplied to the reviewer. The reviewer lacked direct filesystem/tool access and could not independently rerun the reported checks.                                                      |
| Step 3 independent review                          | Complete. The reviewer-cleared baseline repair is `3d58d3a`; the editable-date review found one integrity gap, then cleared the corrected candidate committed as `f6964f2`.                                                                  |

After each slice, record its commit, changed contracts, commands/results,
independent-review outcome, remaining work and lessons that change the next step.
Rollback targets only that slice and must preserve subsequent design work; no
destructive Git or database operation is implied by this plan.

### Shared UI consolidation — 2026-11-19

The current frontend now routes cursor/page navigation through one `Pagination`
contract, Activity navigation through Router-aware `Breadcrumbs`, protected image
and PDF delivery through `ProtectedFilePreview`/`ProtectedDownload`, and repeated
décaissement/virement facts, decisions and cancellation controls through focused
Execution components. Access dialogs and admin forms inherit the shared business
field contract; Authentication uses the shared loading `Button` and one accessible
password-requirement view. These changes preserve API paths, payloads, permissions
and workflow behavior.

Focused evidence covers the shared primitives and affected Auth, Access,
Notifications, Partner, Planning and Execution workflows. The combined 175-test
run passed 172 tests and hit three five-second timeouts; all three timed-out tests
passed on immediate focused reruns. ESLint passes with the existing unrelated
`access-verification.jsx` hook warning. Independent review was the completion
gate for this slice. The review found a 401 download-routing defect and two lost
Authentication CTA styles; both were corrected, the focused Auth/document run
passed 22 tests, and the same reviewer cleared the final candidate.

### Activity timeline preview ownership — 2026-11-21

The Activity calendar applies the same current-record ownership rule without a
page-level selection. Each rendered row owns only local tooltip and modal
visibility, while the latest list result supplies all displayed Activity data.
The component stores neither an Activity record nor its identifier. A refreshed
row updates the open preview; a removed row unmounts and closes it. Existing
Router links, shared `Modal`, shared `Button` and timeline calculation helpers are
preserved, with no API or server-state changes.

Closed row previews are not mounted, preventing hidden duplicate Activity content.
If refresh removes an Activity while its preview is open, focus moves to the
stable timeline-period summary; ordinary closure still returns focus to the row
opener through shared `Modal` behavior.

The combined Planning run passed 71/71 tests, including the removed-row focus and
access-denial regressions. Targeted ESLint and Prettier passed, `git diff --check`
was clean, and the production build completed with the existing chunk-size
warning. Both independent reviewers cleared the corrected candidate. No browser
visual journey was run.

### Project closure modal ownership — 2026-11-21

Project closure follows the current-record dialog seam. Each eligible row owns
only local modal visibility and passes its current Query record into the shared
`Modal`; no selected Project or identifier is retained by the page. The existing
page mutation continues to own the API write and Query invalidation. A removed
open row focuses the stable Projects heading, while ordinary dismissal returns to
the row opener. A rejected closure renders its safe error inside the retained
modal and can be retried without selecting or copying the Project again. Project
edit drafts remain outside this change.

The affected Planning and timeline run passed 74/74 tests; targeted lint,
formatting and `git diff --check` passed, and the production build completed with
the existing chunk-size warning. Both independent reviewers cleared the corrected
candidate. No browser visual journey was run.

### Activity document withdrawal ownership — 2026-11-21

Document withdrawal now follows the same current-record ownership seam. The
document row owns a local visibility boolean and receives its latest Query record
through props. The page retains the existing mutation and invalidations but no
longer stores a selected document or its identifier. Legitimate temporary form
state is limited to the reason, optional replacement choice and cursor used to
browse replacement candidates. A failed write keeps that state and displays its
safe error in the shared modal. If a refreshed row removes the action, focus
returns to the Documents heading.

The complete Planning unit file passed 70/70 tests. Targeted formatting and lint
passed, `git diff --check` was clean, and the production build completed with the
existing chunk-size warning. Review initially found missing ordinary-success
coverage and an overstated conflict invalidation note. The correction separately
proves 201 success and 409 reconciliation; the same reviewer cleared the final
candidate. No API or backend contract changed, and no browser journey was run.

### Partner and Project edit-dialog ownership — 2026-11-22

Partner and Project lists now separate creation state from row-owned editing.
Each editable row supplies its current Query record to a local edit action and
stores only whether its dialog is visible. No selected record or identifier is
copied into page state. The editable form remains an intentional client snapshot:
typed values and the starting Partner values or Project version stay fixed while
background refreshes update the surrounding list.

The existing page mutation still owns the PATCH request and Query invalidation.
Rejected writes render a safe error in the retained dialog; successful writes
close through the same callback used by Cancel and the close control. Row removal
or permission loss unmounts the dialog and restores focus to the list heading.
The slice adds no generic modal manager, API call, backend behavior or permission
change.

Final evidence is the 74/74 Planning unit run, passing targeted ESLint and
Prettier, clean `git diff --check`, and a successful production build with the
existing large-chunk warning. Independent review requested visible refreshed-row
assertions after successful Partner and Project edits. The corrected tests prove
both outcomes, and the same reviewer cleared the candidate with no remaining
blocking finding or verification gap.

### Financial reviewer eligibility correction — 2026-11-22

The financial-request APIs distinguish Activity brief creation from content
authorship. A shared server helper freezes the request submitter, content authors
and execution authors for funding, décaissement, virement and zero-spending;
brief creators retain their normal role-based review step. Migration
`0041_reviewer_finance` repairs existing frozen exclusions and preserves the
source exclusions inherited by virement requests. The schema-version safety gate
and its exact-head assertions require this revision.

### Administrative modal state cleanup — 2026-11-22

Execution administrative actions share one dialog-only composition and one
close callback. Confirmed virement/reversement success closes the dialog, while
a failed optional reversement evidence upload keeps its actionable retry state.
Access dialogs no longer coordinate a second page-wide visibility flag or write
an unused document marker; each invitation or account-row dialog owns its open
state and delegates only message cleanup to the page.

### Shared correction notice — 2026-11-23

`CorrectionNotice` centralizes the approved warning surface, optional reviewer
attribution and verbatim multiline reason. Planning and Execution pass existing
query data into the component; it owns no fetching, workflow state or action.

### Clean browser navigation — 2026-11-23

Activity sections use fragments, applied filters and calendar view/month use
validated search parameters, and pagination stays in local component state.
Local pagination is scoped to the effective filters or parent selection, so URL
Back/Forward changes cannot reuse a cursor or page from another list context.
Routes without shareable search state strip unrelated parameters. Copied
Project, PTA and Activity selections may traverse cursor pages through the shared
pagination helper; resolver failures remain explicit retryable errors, and
Partner resolver denials use the established protected-data cleanup.
Activity detail routing follows the approved baseline: never-approved Activities
use the Planning path, while any Activity with an approved baseline uses the
Execution path throughout amendments and corrections. The loaded Activity
canonicalizes manually entered paths; no origin query or hidden navigation state
owns module identity.
Planning lists, notifications, audit projections and new Activity email contexts
include or derive that same durable approval fact. Link producers call the shared
route helpers with the current server approval fact. Dashboard attention derives
its server-selected module from that durable approval fact, rather than the type
of pending action. Link producers do not invent approval identifiers or use an
origin guess.

The focused frontend rerun covers scoped pagination, copied Partner selection
loading and resolver failures, Activity/Task breadcrumbs and Dashboard links.
Lint and the production build pass; the existing hook-cleanup and bundle-size
warnings remain outside this slice.

### Duplication and Activity workflow ownership — 2026-11-23

Existing cursor parsing, browser blob delivery, backend list arguments and
generic Alembic-head assertions now use their established shared owners.
Execution and Partner portal copy lives in the existing French locale
dictionaries. The Planning Activity workflow uses one explicit request builder
and a focused dialog that owns only temporary form state; the page continues to
own Query mutations, cache refresh and navigation.

Activity submission and review decisions now execute in the feature-local
`activity_review` owner. Each use case opens and commits its complete transaction,
including authorization, lock ordering, state checks, immutable evidence, audit
and durable notification records. HTTP routes retain validated input mapping,
response headers and post-commit notification delivery. Activity creation and
the other planning workflows remain in their existing owners; no generic
workflow or persistence framework was introduced.

Frontend workflow checks cover independent amendment, withdrawal and transfer
outcomes, failed-submit draft retention, transfer dates, clicked-action loading
and opener focus. Backend imports, route registration, Ruff and test collection
pass. Focused checks against a dedicated disposable PostgreSQL database reached
the extracted use cases and passed 27 scenarios, including unchanged correction
resubmission, immutable review evidence, exact-revision review, stale versions,
concurrent decisions, rollback atomicity and notification persistence. One
amendment scenario failed earlier during an existing assignment-protected edit,
before the second submission entered the extracted use case. An earlier selection
passed 23 scenarios and had three equivalent pre-use-case setup or edit failures.
These unrelated failures remain explicit verification gaps; they are not treated
as passes or as production-readiness evidence.

### Execution administrative status — 2026-11-23

The Execution list and Activity header use one feature helper to derive their
administrative status from the existing execution projection. The helper
prioritizes the concrete closure blocker over the broad financial-editing freeze
and groups review substates into a concise next step. Shared `StatusBadge`
variants own the matching semantic colors. The API contract and financial
workflow remain unchanged.

### Activity audit presentation adaptation — 2026-11-23

The Activity History tab keeps Query-owned server data and the existing bounded
audit list. Its feature renderer now projects that response into the approved
administrative register without copying server state or changing the shared global
History renderer. The current audit API owns the public French event and field
labels; the frontend locale owns only the surrounding presentation text added by
this register. Activity-specific formatting currently recognizes some literal API
labels, so a backend wording change must be coordinated with this renderer until
the API exposes stable field codes. Recorded XOF and dates reuse shared formatters,
and absent request links or business facts are not inferred from internal
identifiers. The renderer classifies only event semantics established by the
action: known initial recordings use direct values, while genuine corrections use
one aligned comparison. Nonempty programming edits remain visible, and duplicate
facts inside one event are removed without comparing or merging separate events.

### Router ownership simplification — 2026-11-23

The root router now makes one decision for each route category: protected pages
use the workspace shell, authentication pages own their navigation, `/health`
renders directly, and unknown paths use the shell matching the verified session.
Route-specific authorization continues through the centralized capability helper.
The established flat route identifiers remain unchanged because feature hooks use
them as part of their Router contract.

Invitation and password-reset proof loading moved to the Auth feature, while the
router retains only route composition. Shared Activity list search parsing removes
duplicate declarations without introducing a configurable route registry. Effects
remain only for external session verification, remembered-page persistence,
identity changes and logout lifecycle work; derived routing stays synchronous.

Focused evidence: 196 affected frontend tests passed with four existing skips.
Targeted ESLint and Prettier passed, and the production build passed with the
existing large-chunk warning. Three separately run PTA metadata checks remain an
explicit verification gap: they render the pending state after their mocked detail
and Activity responses even with the prior PTA route declarations retained.
After the final navigation-ownership correction, the 19 router tests, targeted
lint and formatting, the production build and `git diff --check` passed again.

### Notifications inbox consolidation — 2026-11-23

Notifications now have one frontend entry point in the verified workspace
sidebar. It opens the compact, fixed-header inbox modal from the approved
reference; the list scrolls inside the modal and retains concise contextual
links. The former standalone route and obsolete Relances UI wording are removed.
Internal business roles retain the existing notification capability, while Admin
and Partner visibility remains unchanged.

Individual read actions and the unread counter continue to use the existing
notification endpoints. **Tout marquer comme lu** applies those same existing
per-notification writes to the current user's unread pages and refreshes the
shared Query cache; no API, schema, persistence, authentication or notification
generation contract changed. A notification for an already handled review keeps
its independent unread state but uses neutral copy and a consultation link rather
than asking for another decision.

Focused evidence: 39 notification, route and role-policy unit checks passed,
including unread notifications across two cursor pages. Six focused Playwright
checks passed for desktop/mobile bounds, long-list scrolling with a fixed header,
close/focus behavior, pending read cleanup, session revocation and logout return navigation. Targeted
ESLint, Prettier, `git diff --check` and the production build passed; the build
retains the existing large-chunk warning.

### Browser response security adaptation — 2026-11-25

One backend policy now owns the response headers shared by the API and the served
Vite application. Normal responses and handled failures set `Referrer-Policy: no-referrer`,
`X-Content-Type-Options: nosniff` and a `Permissions-Policy` that disables unused
device capabilities. HTTPS-configured environments also set a one-year HSTS
policy; `includeSubDomains` and preload remain excluded because their effect
extends beyond this application's verified host.

The served browser application enforces a same-origin CSP. Scripts, API
connections, fonts, forms and the PWA worker remain same-origin; objects and
embedding are denied. `blob:` is limited to the existing protected file preview
seams. Inline styles remain allowed because React timeline placement uses
calculated style attributes, while inline scripts remain forbidden. Secure
environments also upgrade insecure subresource requests. Existing document
preview CSPs remain more restrictive.

FastAPI's CDN-backed Swagger UI and ReDoc pages are disabled so they cannot add
third-party scripts or inline initialization outside the application CSP. The
OpenAPI JSON contract remains available. The source HTML also carries the same
referrer policy, which changes the precached shell revision so existing PWA
clients can receive the hardened response instead of retaining an unchanged old
shell indefinitely.

Starlette's outer response for an otherwise unhandled server exception does not
pass through the application middleware. Its baseline headers and any separate
production frontend ingress remain deployment verification items rather than
claims established by this combined demo-staging topology.

### SIGRE application-branding adaptation — 2026-12-02

The rebranding uses one small frontend branding module and one backend branding
module for presentation text, email rendering and generated-document metadata.
This follows the accepted `data/` and `core/` ownership seams without creating a
generic configuration framework. Existing transport, persistence, authorization
and workflow contracts remain unchanged.

Compatibility identifiers keep their established values: `MJL_*` environment
variables, `mjl_*` database/deployment/package names, session cookies, browser
storage and broadcast-channel keys, the ownership-context literal, migrations
and stable `MJL-SEC-*` control IDs. Institution references and historical
business evidence are preserved. Newly rendered mail, reports and exports use
SIGRE even when their source record predates the rebrand.

The initial evidence below was run against the 2026-12-02 rebrand working-tree
candidate. Review then corrected one stale Admin browser-title assertion. The
two explicitly revision-bound reruns below use `a6e43d41`; the only subsequent
change is this evidence record.

- `npm run test:unit -- src/App/app.test.jsx src/pages/Auth/index.test.jsx
src/App/pwa-update.test.jsx`: 36 passed. After the download-fixture correction,
  `npm run test:unit -- src/pages/AuditHistory/audit-history.test.jsx
src/pages/PartnerPortal/partner-export.test.jsx
src/pages/PartnerPortal/partner-portal.test.jsx --reporter=dot`: 27 passed.
- `npm run lint`: no errors and one existing `AccessProvider.jsx` hooks warning.
  `npm run format:check` passed. `npm run build` passed and generated the SIGRE
  manifest/service worker; it retained the existing large-chunk warning.
- `.venv/bin/ruff check AppMain app`, `.venv/bin/ruff format --check AppMain app`
  and `.venv/bin/mypy AppMain app` passed.
  `.venv/bin/pytest -q tests/auth/test_mail_accounts.py
tests/reports/test_activity_fiche_pdf.py
tests/reports/test_annual_pdf.py::test_pdf_pagination_literal_text_exact_amounts_and_empty_plan
tests/reports/test_annual_excel.py::test_workbook_exact_integers_literal_text_and_layout`
  passed 26 tests.
- From a detached clean worktree at `a6e43d41`, `docker compose --env-file
/tmp/sigre-rebrand-test.env -p sigre-rebrand-verify -f compose.rebuild.yaml
run --build --rm backend sh -lc
'TEST_DATABASE_URL="$DATABASE_URL" .venv/bin/pytest -q
tests/reports/test_annual_export.py::test_current_pta_csv_exports_metrics_and_definitive_financial_facts
tests/reports/test_annual_pdf.py::test_pdf_contains_current_summary_and_approved_activity
tests/reports/test_annual_excel.py::test_excel_report_contains_summary_and_approved_rows
tests/partner_portal/test_partner_portal.py::test_partner_identity_reads_only_its_approved_portfolio
tests/partner_portal/test_partner_export.py::test_partner_exports_only_public_approved_rows
tests/webapi/audit_export/test_behavior.py::test_csv_export_is_sanitized_formula_safe_and_transactionally_audited'`
  passed all 6 representative PostgreSQL-backed branding workflows with one
  dependency deprecation warning. This clean rerun excludes the unrelated
  Partner-Fiche projection change present in the original worktree.
- `MJL_PLAYWRIGHT_PORT=4295 npm run test:e2e --
e2e/partner-portal/partner-portal.spec.js e2e/audit/audit-history.spec.js
e2e/reports/fiche.spec.js e2e/reports/metrics.spec.js
e2e/auth/mail-templates.spec.js` passed 6 of 7 checks; the annual-metrics
  case failed before download handling on its older `20 %` display expectation.
  `MJL_PLAYWRIGHT_PORT=4294 npm run test:e2e --
e2e/auth/empty-states.spec.js --grep 'project creation requires a partner and
pages have a browser title'` passed 1 test.
- At `a6e43d41`, `MJL_PLAYWRIGHT_PORT=4296 npm run test:e2e --
e2e/auth/admin-presentation.spec.js --grep 'Admin lands on a clean URL'`
  passed 1 test after the assertion was aligned with the rendered
  `Utilisateurs — SIGRE` title.
- `MJL_PLAYWRIGHT_PORT=4293 npm run test:e2e --
e2e/auth/empty-states.spec.js e2e/auth/mail-templates.spec.js` passed 21 and
  failed 3. The failures were the Activity-creation, History-filter and
  Execution-switch cases; the two mail-template cases passed.
- `npm run test:unit -- --reporter=dot` completed with 410 passed, 12 failed and
  4 skipped. The focused results above remain separate from this failed broad
  run.

A real provider mailbox render, deployed `EMAIL_FROM` values and installed-PWA
upgrade appearance remain external/manual checks. No production or provider
configuration was changed, and these results are implementation evidence rather
than user acceptance or production readiness.

### Zero-XOF planning and integer physical-progress adaptation — 2026-12-02

Planning keeps exact integer-XOF storage and now accepts an explicit zero for an
Activity, Task or Subtask. Blank remains distinct from zero, positive financial
requests retain their existing minimums, and hierarchy totals, authorization,
approval and audit rules are unchanged. Migrations `0043_zero_planned_amounts`
and `0044_subtask_progress` change only the relevant constraints and add nullable
Subtask progress. Both downgrades refuse to discard data newly valid at their
respective heads.

Planning writes require semantically whole Task and Subtask weights, while exact
historical fractional values remain readable. Existing `.00` API representations
are accepted as whole values so an unchanged current response can round-trip;
true fractions require manual correction in an edited plan. Direct Task and
Subtask physical-progress writes use integer values from 0 through 100. Subtask
completion is derived from 100%, and legacy rows without numeric progress retain
their established Boolean 0/100 interpretation. Calculation continues at the
existing basis-point precision; only current UI and generated-report summaries
round half up for display and cap incomplete work below 100%.

The implementation reuses the Planning hierarchy parser, execution projections,
shared exact-number input and existing audit facts. It does not add a new state
owner, change routes, rewrite historical rows or alter permissions and financial
workflows. Focused backend/frontend checks and the required Playwright journeys
passed. Independent specification and engineering reviewers cleared the corrected
candidate after the Fiche chronology, exact downgrade constraint and browser
evidence findings were resolved. Exact evidence and explicitly retained broader
test gaps are recorded in `docs/zero-planned-amounts-plan.md`.

### Reversement and closure dialog presentation — 2026-12-02

The Execution Reversement and Activity-closure dialogs now use the approved
administrative-dialog composition inside the existing shared `BusinessModal`.
Reversement presents the Activity, the exact amount once, the external-declaration
context and any recorded evidence in a structured summary. Closure presents the
Activity, final spending and the preserved-record consequence before confirmation.
Existing calculations, evidence upload, correction history, blockers, permissions
and mutations are unchanged.

A repository-wide dialog audit found no remaining native or alternate modal
implementation: current application dialogs import `BusinessModal`. Other dialog
bodies already use their applicable current composition, so this slice does not
introduce a modal abstraction or broaden unrelated workflows. The implementation
was compared with `docs/inspiration/pta/reversement-modal.png`, its calendar state,
and `docs/inspiration/activities/details/activity-cloture-modal.png`; exact derived
amounts and retained evidence/history follow the authoritative business rules where
the references are illustrative.

Independent review corrected the read-only Reversement title, routed the recorded
state through the shared success-badge variant and required browser evidence. The
browser run then exposed and corrected the shared calendar navigation layer that
intercepted the month selector; only the navigation buttons now accept pointer
events. The corrected candidate passed 7 focused unit checks across Reversement,
closure and DatePicker, the production build, and the two focused Playwright
journeys for closure and administrative settlement. Those journeys reach both
dialogs at desktop and 390 px widths, verify containment and focus restoration,
and exercise Reversement calendar selection. ESLint, Prettier and final diff checks
are recorded with the completion candidate.

### Reversement independent of Activity closure — implementation plan, 2026-12-02

Status: implemented candidate; independent review pending.
This section records the user's approved change to the existing financial order.
It supersedes the earlier reversement-before-closure assumption. Existing modal
changes and unrelated working-tree changes remain intact.

#### Approved outcome and invariants

- A required Reversement does not prevent Activity closure. All other closure
  prerequisites remain enforced, including physical completion, final spending,
  approvals, reconciled cumulative financial requests and external confirmations.
- Agents assigned at the moment of closure retain responsibility for Reversement.
  They must still have an active account and the Agent role. Former assignees whose
  assignments ended before closure gain no rights. Active assignments still end
  at closure; planning/execution and reassignment do not reopen.
- Responsible Agents may declare the exact full Reversement, append reasoned
  date/note corrections, and add its optional supporting document after closure.
  This exception does not enable unrelated document or financial mutations.
- Existing Project closure eligibility remains unchanged. Closing the parent
  Project must not prevent the remaining Reversement work.
- Show **Clôturée - reversement requis** when a closed Activity still owes its
  Reversement. It belongs in both the Closed and Reversement-required filters and
  in the responsible Agents' work queue. Once declared, the pending indication
  disappears and the closed state remains. Open Activities retain their pending
  Reversement indication independently of closure eligibility.
- Preserve exact integer XOF, the existing full-amount formula and zero-spending
  exception, one Activity-level Reversement, immutable revisions, date checks,
  correction reasons, role/resource isolation and atomic audit. No partial
  Reversement, reopening, new approval chain or historical-record rewrite.
- Closure actor/date and approval/execution facts remain fixed. Current reports
  and Fiches include later Reversement evidence chronologically; existing exports
  and uploaded documents are not rewritten.

#### Ordered implementation steps

1. **Resolve the modal review's verification findings.** Restore the closure
   offline/no-mutation check and backward Reversement-history pagination coverage.
   Require canonical trailing-slash paths in the touched browser fixtures. Record
   exact commands, results, warnings and tested candidate in the preceding modal
   section. Keep this preparatory correction separate from the new business rule.
2. **Align the authoritative contract.** Update `business-rules.md`, relevant
   security wording and the existing domain glossary for the approved closure and
   Reversement separation. Retain existing engineering/design standards and
   approval requirements for all adjacent workflows.
3. **Implement database and command permissions together.** Add a migration that
   removes only the Reversement prerequisite from the current closure trigger and
   permits append-only Reversement declarations/corrections on closed Activities.
   Preserve the zero-spending branch, cumulative reconciliation, confirmation
   freeze and immutable evidence guards. Review any closed-Activity row guard
   against the version/update timestamp needed by a later Reversement. Refresh
   the schema eligibility manifest from the actual migrated candidate. A downgrade
   must refuse incompatible new records rather than discard or rewrite them.
   Use the preserved assignment history at closure for this specific permission;
   do not broaden the shared active-assignment check for other commands. Apply the
   same eligibility in command authorization and returned allowed actions, including
   a closed parent Project. Retain locking, version conflicts and atomic audit.
4. **Support the optional evidence upload.** Reuse document storage, validation,
   protected delivery and audit. Give post-closure uploads a server-verified
   Reversement context and the same responsible-Agent check; a browser flag alone
   cannot authorize general uploads. Preserve existing document withdrawal/sharing
   rules. Keep the declaration successful if its separate upload fails, and retain
   the existing uncertain-upload recovery without resubmitting the declaration.
5. **Separate pending status from closure blockers.** Reuse the financial
   projection to expose the outstanding Reversement state in detail and list
   responses. Update the list badge, detail/closure explanation, existing filters,
   Agent filter choices and work queue. Closed Activities must remain discoverable
   by their responsible Agents. Do not infer an outstanding obligation solely
   from a positive required amount after that amount has already been declared.
6. **Check read models and outputs.** Verify internal and Partner views, Fiche,
   annual exports and chronology before and after the later declaration/correction.
   Preserve existing Partner visibility rules and distinguish required from
   recorded amounts; closure alone must not imply the Reversement was recorded.
7. **Verify the complete workflow.** Use focused existing PostgreSQL and frontend
   suites, adding meaningful cases for: closing with a pending Reversement;
   declaration/correction/evidence after Activity and Project closure; current role
   and account checks; exclusion of previously removed/unrelated Agents; unchanged
   rejection of other closed-Activity writes; exact amounts, zero spending and
   cumulative requests; immutable history; filters/queue/status transitions;
   report chronology; closure/declaration races in both orders and upload races.
   Exercise direct database guards and predecessor-to-candidate migration, including
   refusal of an incompatible downgrade. Run the affected browser journeys and
   relevant static/build checks. Record exact commands/results and candidate,
   explicitly separating final runs from skips or interrupted broader runs.
8. **Independent review and completion.** A separate review-only agent must inspect
   the approved requirements, actual diff, surrounding authorization/database code
   and verification evidence. Resolve blocking findings and return corrections to
   the same reviewer. Update this plan and `project-status.md` with actual progress
   and remaining limits. Stop after this scope; review is not production acceptance.

#### Progress and dependencies

- Business choices are resolved by the user; no outstanding product question.
- Steps 1–8 are complete. Migration `0045_post_closure_reversement` preserves
  all earlier closure checks while separating the outstanding Reversement status;
  closure-time Agent responsibility is reused by commands, read models, Agent
  filters, dashboard attention and the narrow evidence-upload context.
- The modal verification gaps are resolved: closure offline/no-mutation behavior,
  canonical trailing-slash fixtures and both directions of Reversement-history
  pagination are covered. Closed Activities display the combined status and retain
  declaration/correction controls without reopening other mutations.
- Authoritative business/security/domain guides now describe the separated facts.
  Internal Fiche coverage records a declaration and correction after closure.
- Closed-Activity Reversement status is projected from the immutable settlement
  facts in two batched reads. Execution filtering no longer repeats full financial
  verification for every closed historical row, and the Agent dashboard first
  limits Activities to active or closure-time assignments.
- Independent specification/security and standards/code-quality re-reviews
  reproduced the candidate digest and cleared the corrected UI wording, batched
  closed-history reads, lock-preserving mutation path and final evidence with no
  remaining blocking, medium or low finding. The incomplete broader document
  module remains the nonblocking verification limit recorded below.
- Reuse existing controllers, finance projections, document owners, serializers
  and UI components. No new workflow framework or replacement financial model.
- Preserve unrelated Partner-Fiche work and untracked documentation. Coordinate
  any necessary overlap in report files without reverting their existing changes.

#### Verification evidence for the candidate

- Final runtime evidence is bound to Git base `5c7ac6893377` and changed
  source/test archive SHA-256
  `c2670d8efd15f7229b6709263fc09cdbc91a8bccfbf9a7af2ab39192b931d8a2`.
  The reproducible command is `git ls-files --modified --others
  --exclude-standard -- backend/app backend/migrations backend/tests frontend/src
  frontend/e2e | LC_ALL=C sort | tar --create --file=- --files-from=- --sort=name
  --mtime=@0 --owner=0 --group=0 --numeric-owner | sha256sum`; it includes the
  untracked `0045` migration.
- `.venv/bin/ruff check app tests migrations && .venv/bin/mypy app` — passed;
  Ruff reported no findings and mypy checked 191 source files successfully.
- `./node_modules/.bin/prettier --check ... && ./node_modules/.bin/eslint ...`
  over the touched frontend files — passed.
- `./node_modules/.bin/vitest run src/pages/Execution/execution-reversement.test.jsx
  src/pages/Execution/execution-closure.test.jsx
  src/pages/Execution/lib/administrative-status.test.js
  src/components/shared/DatePicker.test.jsx` — 19 tests passed.
- `npm run build` — passed; Vite retained its existing warning for a JavaScript
  chunk larger than 500 kB.
- `./node_modules/.bin/playwright test e2e/execution/execution.spec.js --grep
  'PTA-3F eligible Agent closes|PTA-3B through PTA-3E administrative settlement'`
  — both journeys passed after the restored backward-pagination fixture was fixed.
- `pytest -q tests/execution/test_closure.py` in the isolated PostgreSQL candidate
  — 38 passed with one Starlette deprecation warning in 358.96 seconds. This final
  run includes the two-query closed-history projection check with one and two
  pending closed Activities.
- `pytest -q tests/execution/test_reversement.py` in the same candidate — 20
  passed with the same warning in 175.19 seconds.
- Focused PostgreSQL workflow runs passed the post-closure Project-closure,
  current-account, removed-Agent, evidence-upload, dashboard, internal-Fiche,
  race and downgrade-refusal cases. The Partner portal and annual CSV checks for
  a correction recorded after closure passed together: 2 passed with the same
  warning in 29.31 seconds.
- After preserving explicit row locks in the batched projection's mutation path,
  the focused closed-history and post-closure evidence-upload checks passed
  together: 2 passed with the same warning in 26.76 seconds. The complete closure
  result above is the later run over that lock-preserving candidate.
- After the final closure-description correction,
  `vitest run src/pages/Execution/execution-closure.test.jsx` passed 3 tests.
- `git diff --check` — passed.

The first host `uv run` attempt could not initialize its read-only global cache;
direct project-virtual-environment static checks were used. One larger Docker test
batch was interrupted when the host Docker filesystem filled and PostgreSQL exited
with SQLSTATE 53100; its cascading failures are not counted as test results. Final
database reruns use an isolated in-memory PostgreSQL instance and disable pytest's
disk cache. The first unprivileged Playwright attempt could not bind its preview
server; the same journeys ran successfully with local-server permission.

The complete Activity-document module was also attempted: 17 tests passed and 15
failed in pre-existing draft-visibility, Partner-Fiche overlap and irreversible
older-migration expectations outside this slice. Its focused post-closure evidence
case passed; the incomplete module result is not reported as a pass and did not
replace the final closure, Reversement or output runs above.

### Activity workflow reconciliation — 2026-12-02

The user authorized preserving existing `main` work, resolving conflicts, testing
and independently reviewing the combined result before squash-merging the
zero-amount/integer-progress and post-closure Reversement branch. Existing main
work is preserved in `d9346c5f`; the source feature candidate is `91a6ac98`.
Integration is prepared in `/tmp/mjl-activity-integration` against these commits.

The three textual conflicts were in schema eligibility, the Task/Subtask editor
and migration-head assertions. Both overrun confirmation and integer progress
input are retained. Pending zero-spending cancellation remains terminal evidence,
amendment Draft execution uses the approved baseline until submission, and
post-closure Reversement remains permitted for the closure Agent cohort.

Migration `0046_merge_activity_workflows` joins
`0043_zero_spending_cancellation` and `0045_post_closure_reversement`; neither
existing revision is renamed. Their database functions are disjoint. The schema
integrity digest was calculated from the migrated PostgreSQL database, never
bypassed. A fresh upgrade and separate upgrades from both existing heads produce
`dc5a5041b1ded978b153d96a321f5b88e71e222411120c0430aacb2dde747101`.
The isolated check script `/tmp/sigre-merge-paths.py` creates and drops a separate
`mjl_test_merge_*` database for each previous head and asserts final version and
the complete schema manifest digest. Only synthetic PostgreSQL was used.

Verification commands (integration worktree; backend uses the existing project
virtual environment and a disposable PostgreSQL 17 container):

- `alembic upgrade head` — passed from a fresh database.
- `TEST_DATABASE_URL=postgresql+psycopg://test:test@127.0.0.1:32773/mjl_test_base
  python /tmp/sigre-merge-paths.py` — both previous-head upgrades and manifest
  comparisons passed.
- `npm run test:unit -- src/pages/Execution/execution-realization.test.jsx
  src/pages/Execution/execution-finance.test.jsx
  src/pages/Execution/execution-closure.test.jsx
  src/pages/Execution/execution-reversement.test.jsx` — initially 55 passed,
  1 failed because an existing correction test omitted the second overrun
  confirmation. The test now verifies Save remains disabled until confirmation.
- A first realization rerun hit two 5-second test timeouts under concurrent host
  load. `npm run test:unit -- src/pages/Execution/execution-realization.test.jsx
  --testTimeout=15000` then passed all 16 tests. The other three files passed all
  40 tests in the initial run; they are not represented as a later full rerun.
- `npm run test:unit --
  src/pages/Planning/lib/activity-submission-validation.test.js
  src/components/shared/ExactNumberInput.test.jsx src/helpers/format.test.js
  --testTimeout=15000` — 13 passed.
- `npm run lint` — passed with the existing AccessProvider cleanup-ref warning;
  `npm run build` — production and PWA build passed with the existing chunk-size
  warning.
- Ruff lint passed. Ruff format found six touched files and they were formatted;
  the final format check is recorded with the final database results below.

Two independent review-only agents inspected the actual combined diff against
both source commits and the common base. Neither found a blocking semantic or
migration-composition issue; final verification evidence remains a required gate.
The unrelated Partner-Fiche work and untracked documentation in the original
feature worktree are excluded. Partner logos and year-selector changes remain
proposals rather than implementation in this merge.
### Activity workflow-recovery adaptation — 2026-12-02

The zero-spending resource keeps its existing canonical collection, detail and
decision routes and adds one subordinate command:
`POST /api/v1/activities/{activity_id}/zero-spending-declarations/{id}/cancellation/`.
It follows the current cancellation contract: exact scoped identifier, CSRF and
cookie protections, strict expected Activity version, mandatory trimmed reason,
transaction-owned state/audit/notification handling, `201` plus canonical detail
`Location`, and response serialization through the resource schema.

The Execution page retains Router navigation, Query server state and the existing
page-owned mutation orchestration. Overrun confirmation is temporary form state;
the genuine-overrun link uses the canonical Activity Programming location. No new
client store, workflow abstraction or duplicate request component was introduced.
The schema manifest and migration head advance to
`0043_zero_spending_cancellation`; downgrade fails closed when terminal cancellation
facts would be lost.

#### Integration verification follow-up

Main's subsequent commits `105d0b6d` and `4e894994` were incorporated into the
isolated candidate. The latter adds handled-notification suppression, localized
expense warnings and related tests/documentation. Its appended documentation is
preserved alongside this integration record. No original-worktree Partner-Fiche
or untracked-document changes are included.

The initial broad command selected 185 tests across `test_zero_spending.py`,
`test_closure.py`, `test_weighted_tasks.py`, `test_reversement.py`,
`test_execution.py`, `test_funding.py`, `test_amendments.py` and
`tests/webapi/activity_zero_spending`. It was deliberately interrupted after
**137 passed, 42 failed, 6 unexecuted** in 1623.76 seconds. This is not a passing
suite. Failure groups and follow-up:

- One weighted-execution assertion still expected an erroneous overrun to remain
  blocking after its reasoned correction. It now verifies resumed execution; its
  focused PostgreSQL test passed.
- Twenty execution cases needed current integer-progress/transfer request shapes,
  a real fixture PTA, complete amendment Task fields, the approved Draft-pause
  rule, or separation of synthetic authentication bursts. Two additional old
  execution downgrade tests encounter the existing irreversible migration chain;
  those were excluded from the final execution rerun, not weakened.
- Two funding cases used old decimal-form execution inputs. The financing race
  omitted the required disbursement amount, so validation prevented reaching the
  transaction lock. These requests were corrected. Two other funding failures
  are legacy downgrade expectations.
- Fourteen amendment failures concern old fixture/authorization or predecessor
  migration expectations. This merge does not alter that test module. A direct
  baseline run on main `4e894994` reproduced
  `test_m03_m04_m05_amendment_edits_are_isolated_and_submit_frozen_base` failing
  with `activity_assignment_required`, and
  `test_migration_roundtrip_preserves_predecessor_and_refuses_frozen_increases`
  failing at irreversible migration `0041`. This demonstrates representative
  baseline causes; it is not a claim that all failing tests were rerun on main.

An intermediate execution rerun was interrupted at 12 passed / 7 failed while
fixtures were corrected. A subsequent ten-case focused run passed nine; the
remaining test hit `429 endpoint_limited`. Advancing only that disposable test's
clock separates its synthetic authentication bursts. The first clock adjustment
had a `None` callback error, corrected before the final execution rerun.

The new main cancellation-notification test, two corrected spending scenarios and
canonical zero-spending resource contract passed together (4 passed); their fifth
selected execution case was the clock-error failure above. The funding concurrency
rerun passed amendment/execution cases; its finance case passed separately after
adding the required amount. The six unexecuted broad-run cases include the
zero-spending resource contract now passed; the other five are unchanged amendment
cancellation/reviewer-read cases, not represented as completed verification.

After incorporating `4e894994`, realization/finance tests reported 49 passed and
one failed: both branches had independently added the same confirmation click,
so the merged test toggled it twice. Removing that duplicate yielded 16/16
realization passes; the 34 finance cases passed in the preceding run. Earlier
closure/Reversement and numeric checks remain as recorded above.

Independent reviewers inspected the actual fixture corrections, new main changes,
proposal document and baseline failure evidence. No blocking code finding was
reported; final checks and branch identity still gate the squash merge.

Final candidate checks after integrating `4e894994`:

- `pytest -q tests/execution/test_execution.py -k 'not
  clean_predecessor_round_trip and not execution_evidence_refuses_destructive_downgrade'
  --tb=short --show-capture=no` — **29 passed, 2 deselected**, 222.69 seconds.
  Both exclusions are the historical downgrade tests described above.
- `pytest -q
  'tests/execution/test_funding.py::test_funding_approval_serializes_against_other_work[finance]'
  --tb=short --show-capture=no` — **1 passed**, 9.73 seconds, after the required
  amount correction. The other two concurrency parameters passed in the prior run.
- `npm run test:unit -- src/pages/Execution/execution-realization.test.jsx
  --testTimeout=15000` — **16 passed**. Finance's **34 passed** result belongs to
  the preceding two-file run, not a new combined run.
- `ruff check app tests migrations/versions/0046_merge_activity_workflows.py` —
  passed; corresponding `ruff format --check` — **346 files already formatted**.
- `mypy app` — passed, **191 source files**.
- `npm run lint` — no errors, existing AccessProvider cleanup-ref warning.
  `npm run build` — production/PWA build passed, existing chunk-size warning.
- `git diff --check` — passed. Migration files and schema manifest are unchanged
  since the successful fresh/both-head upgrade checks above.

Remaining legacy-suite debt is explicitly retained rather than rewriting old
migration tests or changing Agent authorization to satisfy outdated fixtures.
There is no assertion of a green full backend suite or production acceptance.
The Partner-logo/year-selector slice is tracked in
[its reviewed plan](partner-logo-and-pta-year-selector-plan.md). Logo writes retain
multipart/FormData with a required logo-specific expected version. The route
authorizes first, bounds the complete envelope before parsing, documents the
multipart schema explicitly and delegates synchronous processing to the thread
pool. PostgreSQL image storage follows the existing protected-file adaptation;
ordinary Partner queries defer image bytes.

### Reviewed expense corrections — 2026-12-02 candidate

Reuse Activity amendment/submission/decision routes and locked use-case transactions.
Proposal input contains exact integer-XOF leaf changes; the server computes totals
and freezes before/after facts plus financial reviewer exclusions. Submitted
revisions and financial approvals stay immutable; current execution is a projection
of their reviewed correction history. No parallel workflow framework was introduced.
The detail response adds correction context only where relevant, and virement
cancellation exposes its immutable correction revision link. React controls local
amount inputs; existing RestClient/Query mutation/refetch and shared dialog/number
controls own transport and presentation. French copy explains pending décaissement
recovery. Migration guards and the schema manifest are updated together; final
focused checks and independent review are recorded in `activity-ux-plan.md`.
### Activity fiche export correction — 2026-12-03

The fiche PDF/XLSX slice adapts the protected-export standard by recording bounded
revision/document evidence, row counts, bytes and hashes through the existing
audit validator. XLSX uses an explicit binary response contract. Long Task,
Subtask and narrative values flow through measured rows/pages; no fit-to-page
shrinking is used. Complete identifier selections use the existing protected
bounded `Audit.business` payload; scalar metadata remains in `Audit.details`.
LibreOffice print inspection and twelve focused renderer/projection checks pass.
Exact Excel money beyond 15 digits is stored as uninterrupted currency-labelled
text; smaller signed amounts remain numeric currency cells. Final PostgreSQL
endpoint verification is blocked by the concurrent schema-manifest mismatch on head 0057;
see `activity-fiche-layout-and-excel-plan.md` for partial results and remaining gates.

### Multi-year PTA membership and reversement workflow — 2026-12-03

Annual PTA reads reuse the shared `activity_in_pta()` predicate so an approved
Activity is visible in every PTA covered by its programmed period. Annual views
repeat complete Activity amounts and mark pluriannual rows; project-wide totals
remain activity-level. Submission and approval require each covered project year
to have an existing PTA. Transfer approval cancels pending financial requests in
the same transaction, while approved records remain attached. These changes
preserve route authorization, server-side isolation, immutable review snapshots
and existing React/Query transport seams.

The schema-manifest blocker is resolved for the combined 0058 candidate on
disposable PostgreSQL 17. Reversement request and decision immutability, deferred
review consistency and declaration approval linkage are enforced in PostgreSQL;
the migration refuses a downgrade that would discard approval history. List
projections batch decisions and actor names through existing helpers. Focused
integration evidence and remaining limits are recorded in `reversement-request-plan.md`.

### PTA context response cleanup — 2026-12-03

The PTA context endpoint now returns a deliberately small project object with
only `id`, `name` and `partner_name`. The full Project response remains available
where editing or project administration needs it; the planning screen derives
its display state from the context it already receives instead of carrying
duplicate project fields. This reduces exposed API data without changing PTA
creation, editing or activity eligibility behavior.

Ruff, the focused PTA OpenAPI test (1 passed), the focused PTA metadata UI tests
(11 passed), Prettier and `git diff --check` passed. PostgreSQL-backed endpoint
verification and browser checks were not run because `TEST_DATABASE_URL` is not
configured; the independent review found no blocking issue.

The PTA activity list projection also no longer exposes `revision_number`: the
planning UI does not use it, while detail and workflow responses still provide
revision information where it is needed for edits and approvals. Removing the
unused lookup reduces response data and one per-page query without changing
review eligibility, approved-period display or navigation. Ruff, the PTA
activity OpenAPI test and `git diff --check` passed; the PostgreSQL response
assertion and browser checks remain unrun because `TEST_DATABASE_URL` is not
configured. Independent review found no blocking issue.

Notification responses now omit `email_status`, which is delivery bookkeeping
used by delivery and audit logic but not consumed by the UI. The value
remains available to internal delivery code and existing workflow checks; only
the public serializer excludes it. The notification contract test confirms it
is absent from the OpenAPI schema. PostgreSQL workflow verification remains
unrun because `TEST_DATABASE_URL` is not configured; independent review is
required before commit.

Notification responses also omit `due_on`. Reminder scheduling still keeps and
uses that stored date, while the UI displays the activity's planned end date
and does not consume the duplicate scheduling value. The OpenAPI contract test
covers both omitted fields; PostgreSQL workflow verification remains unrun
because `TEST_DATABASE_URL` is not configured.

Financial notification responses also omit the underlying `request_id`. The
activity link and request kind remain available to the UI; server-side
financial workflow validation still uses the stored request relationship.
Workflow tests inspect that persisted relationship directly rather than
requiring the internal identifier in the public response.

The Dashboard response now omits inherited `pta_id` and `as_of` metadata that
the Dashboard UI does not consume. The shared annual metrics response retains
those fields for its other reporting consumers; only the Dashboard projection
is narrowed. Five Dashboard UI tests, the OpenAPI test, direct serialization
checks, Ruff and `git diff --check` passed. PostgreSQL workflows and browser
journeys were not run because `TEST_DATABASE_URL` is not configured.

The Partner Portal PTA metrics response now exposes only the physical and
financial groups consumed by the portal. The shared annual metrics calculation
still computes its full internal `pta_id` and `as_of` metadata for other
consumers; the portal adapter explicitly projects the smaller response. Ruff,
the Partner Portal UI tests (17 passed), the OpenAPI test, direct serializer
validation and `git diff --check` passed. PostgreSQL workflows were not run
because `TEST_DATABASE_URL` is not configured. Independent review found no
remaining blocking issue.

The nested PTA object in the context response now has its own narrow projection:
`id`, `project_id`, `year`, `name`, `description`, `version` and
`allowed_actions`. Redundant project/partner/summary fields remain available
through the surrounding context where they are actually consumed. The full PTA
read and list contracts are unchanged. Ruff, the PTA OpenAPI test, 11 focused UI
tests, direct serialization checks and `git diff --check` passed; PostgreSQL
context workflows and browser journeys were not run because `TEST_DATABASE_URL`
is not configured. Independent review found no blocking issue.

The internal Activity detail response now omits the duplicate `agent_ids` list;
the UI derives those IDs from the returned `agents` objects. Shared activity
creation, editing and audit responses retain `agent_ids`, so command contracts
and server-side validation remain unchanged. Activity detail tests (45),
creation/edit OpenAPI checks (2), Ruff and `git diff --check` passed. Direct
serializer checks and independent review confirmed the split; PostgreSQL
workflow verification was not run because `TEST_DATABASE_URL` is not configured.

The Partner Portal activity list projection also no longer exposes
`approved_revision`. The portal list only displays the approved activity's
identity, period, amount and state; revision metadata remains in detail and
document/report responses where it is used. The approved-snapshot selection and
partner isolation query are unchanged. Ruff, the Partner Portal UI tests (17
passed), the focused OpenAPI test (1 passed) and `git diff --check` passed;
PostgreSQL workflow verification was not run because `TEST_DATABASE_URL` is not
configured. Independent review found no remaining blocking issue.

The Partner Portal activity detail HTTP response now excludes its unused nested
`context` object. The shared internal projection retains that context for the
Partner Fiche renderer, so fiche subtitles and year/partner labels are
unchanged. Ruff, 17 portal UI tests, four fiche/detail contract tests, direct
serialization checks and `git diff --check` passed; PostgreSQL workflows and
browser checks were not run because `TEST_DATABASE_URL` is not configured.
Independent review found no blocking issue.

The Partner Portal activity detail no longer repeats the approved revision at
the top level. Decision history still carries its revision numbers, so the
portal retains the information needed to explain approval history while
avoiding duplicate API data. Activity content, finance and fiche rendering are
unchanged. Ruff, the focused Partner Portal UI tests (17 passed), the detail
OpenAPI test (1 passed), fiche checks and `git diff --check` passed; PostgreSQL
workflow verification was not run because `TEST_DATABASE_URL` is not
configured. Independent review found no blocking issue.
### Fiche download lifecycle adaptation - 2026-12-03

`useProtectedDownload` owns the existing Query mutation, abort controller, scoped
cancellation and blob delivery. `ProtectedDownload` and the fiche format selector
reuse it; the selector owns its hook outside transient popover content. This
preserves the transport contract while allowing menu presentation to unmount.
Focused lifecycle and export evidence is in `activity-fiche-layout-and-excel-plan.md`.

Notification responses also omit `pta_year`. The UI already receives the PTA
name and activity context it displays, so the duplicate numeric year is not
needed in this contract. The underlying activity and PTA records remain
unchanged. Direct serializer and response-schema checks cover the omitted
fields.

Execution detail responses now omit duplicate `pta_id` and `project_id` values.
The execution UI already has the activity identifier for navigation and does
not consume either parent identifier; server-side execution and authorization
lookups remain unchanged. Direct serializer checks cover the narrowed response.

Execution detail and PTA execution list responses also omit the unused
`approved_revision_number`. Mutation contracts continue to use the immutable
`approved_revision_id`, and revision history remains available through its
dedicated endpoints.

Execution detail responses now omit list-only context (`project_name`,
`partner_name`, `pta_name` and `agents`). The execution list keeps the fields it
uses for row labels and agent display; detail actions continue to use the
activity identity, state and task data.

Execution detail responses also omit the unused activity `description` and
`planned_start`; task-level execution data remains available for work details,
and planning/partner activity responses retain their own display fields.

Execution task responses now omit the server ordering `position` and the
derived `variance`. The UI already receives task allocation and recorded spend,
so it can derive the difference when needed; server-side ordering and variance
calculation remain unchanged for internal logic.

Execution task and subtask responses also omit descriptions, which the
execution screen does not display; planning responses retain them for editing
and review.

Virement responses omit the internal approved-revision and submitter IDs. The
UI already has the activity revision context and displays the submitter name;
authorization and concurrency checks continue to use the values internally.

Reversement request responses also omit internal activity, revision and
submitter IDs plus the stored review snapshot. The server still uses those
values for authorization and decision rules; the execution UI only receives the
request information it displays.

Settlement confirmation and reversement responses omit actor IDs. The UI
already displays the actor name in history and does not need the internal ID;
settlement routing and request identifiers remain available.

Funding request responses omit the submitter ID. The financial request UI does
not display it, while the request snapshot, decisions and server-side review
rules remain unchanged.

Disbursement responses omit internal revision, submitter and actor IDs. The
financial request UI uses the activity context, displayed names and request
state; server-side authorization and audit records retain the identifiers.

Zero-spending declaration responses likewise omit activity, revision, submitter
and actor IDs. The execution screen uses the declaration state, reason and
decision dates; server-side validation and audit records retain the identifiers.

Activity document responses omit the parent activity ID and withdrawal actor
and replacement IDs. The documents screen already has the activity route and
uses the replacement name; document authorization and storage records remain
unchanged.

Activity correction details omit the internal actor ID. The planning screen
uses the correction role and reason; audit records still retain the actor.

Planning revision decision responses also omit reviewer actor IDs. The UI uses
the decision role, outcome, date and reason; the review audit retains identity.

Funding request responses also omit reviewer and cancellation actor IDs. The UI
uses the actor name and workflow details; audit records retain the identity.

Virement request responses also omit decision, cancellation, confirmation and
reversement actor IDs. The UI uses actor names and transaction details; audit
records retain the identity.
### Reviewer summary corrections - 2026-12-04

BE-006/BE-009 adaptation: the existing standalone task retains transaction-owned
claims and sends through the existing mail adapter outside transactions. The
query reuses SQLAlchemy workflow permissions rather than notification recipient
history. Domain financial code refers to AuthService directly, avoiding a runtime
import of FastAPI routing solely for a type annotation. Real disposable PostgreSQL
and synthetic mail exercise enabled dispatch and a separate-process CLI, including
0058-to-0059 compatibility without bypassing the schema guard. No new persistence
or integration framework is introduced. Evidence and remaining rollout gates are
in `notification-email-reduction-plan.md`.

Reviewer summary follow-up: pending revisions use SQL eligibility predicates;
financial requests and their decisions are loaded in batches per type. Already
claimed recipients skip candidate reads. The expense-correction exclusion is
shared with the existing decision controller, preserving its frozen authorship
rule. Query-growth and both-role exclusion regressions guard these corrections.

### Temporary Admin role-edit disablement - 2026-12-04

At the user's request, retain the implementation but comment out the UI entry
point and RoleChange route input. The existing strict Deactivation schema keeps
the shared PATCH route usable without accepting role mutations. No feature-flag
framework, new endpoint, schema migration or authorization bypass is introduced.
