# General History — architecture review and implementation plan

2026-12-04. Plan reconciled with confirmed grouping and supplied History designs.
H2 backend changes have focused verification on this isolated worktree.
H4 UI review corrections are implemented on this isolated worktree, with rendered
Admin/Validator browser checks. See the latest correction evidence below; these
checks are not user acceptance or staging validation. H3's full CSV journey
remains outside this correction slice.
Source baseline: main `82043415`, plus reusable simplification skill `e87efde1`
and future-work routing `0447900d`. Work branch: `plan/general-history`, based on
that updated main. The existing `refactor/example-guided-cleanup` work remains
separate. This feature may ship first; do not depend on cleanup-branch changes.
Local main changes have not been pushed or deployed by this task.

## Outcome and invariants

Admin keeps an authorized chronological event list. Validator gets records
grouped by stable identity, ordered by latest significant event. Both use the
same append-only Audit evidence. Financial requests remain distinct from their
parent Activity and from each other. Grouping neither merges nor rewrites rows.
Keep exact amounts, reasons, dates, actors and meaningful changes; missing facts
remain unknown. Preserve retention, security logging and Activity-tab permissions.
Use the supplied `docs/inspiration/history/` screenshots and the final
“General business register” section of `docs/inspiration/mjl-prototype.html`.
The screenshots are `history.png`, `history-details.png`, `history-filter.png`
and `history-filtered.png`. The prototype supplies the additional Admin states.
These ignored assets are available in the original checkout, not this isolated
worktree. Read them there; do not change that checkout or commit the assets.
Backend-first sequencing is confirmed. Designs are now supplied for both role
presentations; Admin's drawer remains in scope.

## Current architecture: already supported

- `backend/app/auth/models.py::Audit` stores event ID, timestamp, action, actor,
  target, details, business facts and a technical correlation `request_id`.
  The latter is not a financial business-request identity.
- `backend/app/audit/vocabulary.py::BUSINESS_ACTIONS/visible_actions` defines
  business-history visibility. `backend/app/query/audit_history.py::history_page`
  authorizes Admin/Validator, filters before pagination and orders by timestamp
  plus event ID descending. Validator additionally uses
  `query/audit_filter_options.py::visible_audit_condition` for hidden Activities.
- `GET /api/v1/audit-events/` uses `serializers/audit_history.py::AuditList`.
  Its rows already contain sanitized details: actor, Activity context, changes,
  subject, reason, milestone, revision/amendment links and facts. There is no
  standalone event-detail endpoint; a drawer can reuse a loaded event payload.
- `GET /api/v1/audit-events/filter-options/` supports actor, Activity, Project
  and action. `audit/filters.py::history_filters/history_conditions` supports
  those filters, search and date bounds in Africa/Porto-Novo. Cursor scope binds
  filters, user and role; default limit is 60, maximum 100, invalid values 422.
- Activity History uses the same query/projection through its separate route
  and resource authorization. Its actor projection differs from the global one.
  Keep this distinction rather than replacing all history with one permission.
- `POST /api/v1/reports/audit/exports/` calls
  `controllers/audit_export.py::create_audit_export`. It reauthorizes, shares
  event filters, captures a bounded coherent event-ID selection under the
  existing lifecycle lock and audits the export. More than 10,000 events is
  rejected. CSV retains event rows, French headings, UTF-8 BOM, semicolons and
  formula protection. It does not export just the visible page.
- `frontend/src/pages/AuditHistory/AuditHistoryView.jsx` and
  `hooks/useAuditHistory.js` currently present the same flat view to both roles.
  `EventDetails.jsx` and `auditPresentation.js` already format safe event details;
  `ActivityTimeline.jsx` and `hooks/useActivityHistory.js` serve the Activity tab.

## Confirmed gaps: backend/API work

1. There is no group identity, group list/count, group cursor, or record-type
   filter, or paginated group-event retrieval. Grouping one event page would
   split records and produce incorrect counts/order; downloading all pages is
   unsuitable. Group on the server before paginating groups.
2. Project filtering resolves Project-target or Activity-linked events, but not
   PTA-target events (`audit/filters.py::history_conditions`). PTA context and
   subjects also need resolution: `audit/presentation.py::projected_rows` loads
   User/Project/Partner/category subjects, not AnnualPTA.
3. Global business selection includes `activity.replace`, contrary to excluding
   routine draft edits. Apply significance rules to the general view and CSV
   without deleting evidence or inadvertently changing Activity History.
4. `subtask.execution_*` has labels and producers but is absent from the
   BUSINESS_ACTIONS prefix selection. Stored execution `progress` is absent
   from `presentation.py::CHANGE_FIELDS`. Significant subtask/progress changes
   therefore need explicit visibility/projection coverage, not invented facts.
5. Current event output lacks an explicit business-record type/ID and current
   status. Actor names come from current User records; absent users and missing
   historical roles cannot be reconstructed. Keep current context separate from
   recorded event facts and do not imply a current label was recorded historically.

## H1 — settled event meaning and producer mapping

H1 records a source-based mapping. The mapping is deliberately explicit:
the future grouping query must select from these facts and must not derive an
identity from an action label, display name, timestamp or current value.

### General-history significance

The general History and its CSV use the following significance boundary. Every
listed event remains append-only evidence; “hidden” means excluded only from
the general projection and CSV, never deleted and never removed from Activity
History. In this plan, “full group history” means all significant authorized
events for that group, independently of the active list search/date filters;
it does not reintroduce draft saves hidden from general History.

| Producer/event | General significance | Record type and identity | Parent/context | Current status source |
| --- | --- | --- | --- | --- |
| `pta.create`, `pta.update` (`controllers/ptas.py`) | Significant | `pta`, `target` | `Project` by `AnnualPTA.project_id` | Not applicable (`N/A`) |
| `project.create`, `project.update`, `project.close`, reviewer/supervisor updates | Significant | `project`, `target` | None | `Project.state` (`active`/`closed`) |
| `partner.create`, `partner.update` | Significant | `partner`, `target` | None | `Partner.active` |
| `partner.logo.update`, `partner.logo.delete` | Outside current `BUSINESS_ACTIONS`/global History projection; preserve evidence and do not add to grouped Validator History without a separate visibility decision | No grouped identity in this slice | None | Not exposed by the current business-history contract |
| `operation_type.create` | Significant | `operation_type`, `target` | None | `OperationType.active` |
| `activity.create`, `activity.assign_agents`, lifecycle submit/prevalidate/return/approve, withdrawal and transfer lifecycle, `activity.closed`, amendment open/cancel | Significant | `activity`, `business.activity_id` or validated `target` | `Activity.request_project_id` and `Activity.pta_id` | `Activity.state`, plus `current_revision_id`/`approved_revision_id` and pending `amendment_id`, `withdrawal_id`, `transfer_id`; do not flatten an approved baseline with a pending amendment |
| Plain `activity.replace` while editing a draft | Not significant in general History/CSV; retained in Activity History | `activity`, as above | Activity Project/PTA | Same Activity joins when shown in Activity History |
| `activity.replace` carrying an explicitly recorded amendment link | Significant | `activity`, as above | Activity Project/PTA | Same Activity joins; distinguish writer input (`before.amendment`) from persisted compact facts (`amendment`/recorded amendment ID); inspect retained shapes before implementing the predicate, never infer from current Activity state |
| `operation.execution_started`, `operation.execution_recorded`, `operation.execution_corrected` | Significant | `activity`, `business.activity_id`; operation ID is a detail, not a group | Activity Project/PTA | Activity state; execution completion/progress are event facts, not Activity status |
| `subtask.execution_recorded`, `subtask.execution_corrected` | Significant | `activity`, `business.activity_id`; task/subtask IDs remain event facts | Activity Project/PTA | Activity state; progress/completion remain event facts |
| `funding.*`, `disbursement.*`, `virement.*`, `zero_spending.*` request lifecycle | Significant | `funding_request`, `disbursement_request`, `virement_request`, or `zero_spending_declaration`; `business.request_id`/`declaration_id` | `business.activity_id`, then Activity Project/PTA | The corresponding request/declaration row `state` (`submitted`, `prevalidated`, `returned`, `approved`, `cancelled`) |
| `virement_confirmation.declared`, `.corrected` | Significant | `virement_request`, from trusted business `request_id` or the exact confirmation's persisted request link; confirmation ID remains event evidence | Activity, Project/PTA | Virement request state; confirmation remains a recorded completion fact, not a new approval state |
| `reversement.submit`, `.prevalidated`, `.returned`, `.approved`, `.cancel` | Significant | `reversement_request`, `business.request_id` | `business.activity_id`, then Activity Project/PTA | Reversement request `state` |
| `reversement.declared`, `.corrected` | Significant | `reversement_request`, through the exact `ReversementDeclaration.reversement_request_id`; declaration ID remains event evidence | Activity; retain Virement request/confirmation links | Reversement request state; missing legacy request link yields an individually identified ungrouped event with unknown status |

The request families above are intentionally separate. Two disbursement or
Virement requests for one Activity produce two groups. Each request's approvals
and completion stay together; a reversement declaration never becomes a Virement
group. `Audit.request_id` is a technical correlation
value and is never a group key. Events whose trusted business link is missing
remain individually identified as unavailable/ungrouped with unknown status.

### State vocabulary and evidence rules

The query displays the current business situation separately from the state named
in an old event. Financial-request state values remain available in the record
context. Activity situation uses existing derived codes for display; its stored
state and revision pointers are source context, not a second competing filter.
PTA status is not applicable. Settlement events use their request group's
current state without converting “approved” into a fabricated “paid” state.
An Activity exposes its current state and revision pointers separately so an
approved baseline with `amendment_draft`, submitted or returned amendment work
cannot be presented as simply “approved”. A latest event is selected only from
significant, authorized rows matching the active event filters; opening a group
then loads its full authorized history. Missing legacy links are displayed as
unavailable and never repaired from labels, dates, amounts or current state.

For the Activity dossier, **Situation actuelle** is the existing business
situation, not merely `Activity.state`. Reuse the current programming, execution,
financial review and settlement calculations and canonical French labels. Retain
the approved baseline and pending change context. Relevant stored programming
states are `draft`, `amendment_draft`, `submitted`, `prevalidated`,
`returned_supervisor`, `returned_validator`, `approved`, `withdrawn`, `closed`;
execution already distinguishes not started, in progress, completed awaiting
validation and validated. Do not create a separate realization approval workflow
to reproduce prototype sample labels. H2 must map the existing situation codes
to the same filtering and display semantics, including simultaneous pending work,
closure and remaining reversement, using current workflow precedence.

Admin-only catalog/account/document events retain the current explicit visibility
selection and flat presentation. Their entries above do not grant Validator access
or create extra Validator dossier types. Existing account/invitation/profile and
document events remain in Admin History/CSV, using their trusted target/context.

The producer matrix used for implementation review is:

| Source of truth | Evidence checked for H1 |
| --- | --- |
| `AuthService.business_audit` | Required business keys and target validation for Activity, execution, financial, confirmation and reversement events |
| `audit/vocabulary.py` | Advertised business action set and role-specific selection |
| `audit/facts.py` and `audit/presentation.py` | Compact planning facts, safe change fields and event fact projection |
| `planning/core/models.py` | Persisted request identities, foreign-key links and current state constraints |
| Controller producers under `controllers/activity_*`, `controllers/ptas.py` and `controllers/activity_planning.py` | Actual action names and write targets |

The focused fixture matrix for H2 is also settled:

| Fixture | Required grouping outcome |
| --- | --- |
| One Activity with two disbursement, Virement or reversement requests | Two distinct request groups per request type/ID; no merge through the Activity or technical correlation ID |
| Virement confirmation plus its Virement request | One request group containing submission, decisions, confirmation and corrections |
| Reversement declaration with and without `reversement_request_id` | Linked declaration and corrections belong to the Reversement request group; missing link remains an individually identified ungrouped event |
| Activity draft with ordinary `activity.replace` and a separate amendment change | Ordinary draft save absent from general History/CSV; amendment event remains significant; Activity History keeps both according to its existing contract |
| Legacy event with null/invalid business link | Individually identified by its immutable event ID as unavailable/ungrouped, unknown status, retained detail and CSV eligibility; no invented shared group |
| Equal event timestamps across different records | Deterministic event-ID and typed-identity tie-breakers; no record disappears from counts or pagination |

This mapping is the H1 contract for H2 query work. It does not add a grouping
table, mutate existing audit rows or authorize a new role.

## Recommended grouping and minimum contract proposal

Reuse flat event list, safe detail projection, filter utilities and CSV delivery.
Add two read resources, provisionally:

- `GET /api/v1/audit-groups/`: Validator's authorized record summaries.
- `GET /api/v1/audit-groups/{record_type}/{record_id}/events/`: authorized,
  independently paginated event rows for one group, using existing detail fields.

These are proposed contracts, not implemented endpoints. No separate event-detail
resource is necessary for the supplied requirement: list/group-event rows already
carry safe detail. Add one later only if an approved interaction needs direct
event addressing or a deliberately smaller row contract.

Use an explicit mapping per event family, not a prefix-only guess:

| Event family | Group identity | Parent/context |
| --- | --- | --- |
| PTA create/update | PTA ID from the established target | Project via PTA |
| Activity programming/review/execution/closure, Task/Subtask execution | Activity ID from validated business facts/established target linkage | Project/PTA context |
| Funding, disbursement, virement, zero-spending and reversement requests | Request type plus actual request ID | Activity and Project |
| Virement confirmation | Its virement request | Activity |
| Reversement declaration/correction | Its reversement request when resolvable | Preserve Activity and related virement linkage |

Audit technical `request_id` must never become the group key. In reversement
declaration facts, business `request_id` can identify the virement request;
resolve `ReversementDeclaration.reversement_request_id` rather than placing the
return in a virement group accidentally. Legacy null links need the policy below.

A group summary should contain typed identity, display context, parent references,
nullable current status, latest significant matching event summary and matched
event count. Do not embed its whole event collection. If a type has no persisted
status, expose it as unavailable/not applicable rather than inventing a lifecycle.
Validate supported record-type combinations. Narrow actor fields to actual
presentation needs; never expose raw business/details JSON or diagnostic metadata.

Compute authorized significant event membership first, resolve group identity and
parent linkage, apply approved filters, aggregate, then paginate. Order by the
latest eligible `(occurred_at, event_id)` pair with typed group identity as an
explicit deterministic tie-breaker. Group cursor scope includes user, role,
filters and view mode; group-event cursor also includes group identity. Count
groups, not events, on the group endpoint. Preserve reverse traversal and exact
filtered counts from one request-consistent selection.

Current status must be obtained through authorized joins to the record, not by
treating the last audit action as authoritative status. Reuse domain models;
do not add stored group tables, duplicate events or a workflow framework.
Each page reauthorizes. As in current cursor lists, new events may move records
between requests; there is no promised frozen multi-page snapshot. Test and
document refresh behavior rather than inventing a snapshot service.

## Authorization, CSV and legacy behavior

Reuse the same authorization/significance base in list, groups, group detail,
filter options and CSV; active filters versus full group history follow the
explicit semantics below. Check group membership and Activity visibility on the server, including
direct guessed IDs. General History remains unavailable to other roles. Admin
does not acquire Activity-page permissions merely by viewing audit context.

Extend the existing export selection with the approved type/date semantics.
Export individual eligible events, once each, not group summaries or only loaded
groups. Keep the 10,000-event bound and existing coherent export/audit mechanism.
Reauthorization, CSV escaping and recorded reasons remain unchanged. Confirmed:
CSV includes only events matching active event filters, even when the drawer can
show a group's full history; label that distinction clearly.

Inventory current producer shapes and representative legacy fixtures before final
mapping. Resolve missing parent/record identity only from trustworthy existing
links. Never infer identity from labels, timestamps, action similarity or current
values. Confirmed fallback for unresolved legacy events: an individually identified
event entry marked as ungrouped, with unknown status, retaining authorized detail
and CSV inclusion. Never put all unknown events in one invented business group.
Do not lose such events silently under an unfiltered view. Explicit Project
filters cannot match unavailable facts; communicate that limitation.

No production-data audit was performed. Legacy incidence and real data volume are
unknown. No history or retention rewrite is proposed.

## Supplied presentation and human-readable evidence

Keep Admin's chronological query. Give Validator a group query and fetch only
the opened group's event pages. Use Query for server state, Router for filters,
and local state for selected drawer context. Reuse `ActivityTimeline.jsx`,
`auditPresentation.js`, existing shared controls and protected export behavior.
The supplied HTML's final `gh*` functions and four History screenshots determine
composition; earlier HTML implementations are superseded. Specifically:

- Admin retains chronological events: date, event, concerned record, author and
  “Consulter”. Its drawer shows the selected event and authorized context.
- Validator lists dossiers: identity/context, current situation, latest matching
  event, date and “Consulter”. Its drawer loads the full significant authorized
  group history, newest first, with authorized request/Activity/PTA links.
- Both use the floating filter panel, Apply/Reset and removable chips. Admin
  filters: dates, Project, author, event category and concerned record. Validator
  filters: dates, Project and dossier type. Current situation remains visible on
  each dossier but is not a filter, because calculating it adds unbounded work
  before pagination. Both retain search.
  Map categories explicitly from known action codes; use existing filter/query
  seams and keep existing clients compatible where filters are extended.
  **Current delivery boundary:** Admin still uses the existing exact Action and
  Activity filters. Broader event-category and concerned-record filtering is not
  implemented; it is not part of the five-finding correction below. The user's
  instruction permits reducing filter scope rather than adding redesign work.
- First recordings show direct values (for example “Budget initial”). Actual
  modifications use Information/Avant/Après. Omit empty comparisons, redundant
  success labels and duplicated facts within an event. Preserve meaningful
  changes and reasons, including line breaks.
- Use readable Task/Subtask names and existing business references. Internal IDs,
  raw codes and snapshots are not user-facing labels. Missing historical names
  are explicitly unavailable; current names/roles must not masquerade as recorded
  historical facts. Do not introduce the prototype's fictional numbering scheme.
- Label exact amounts by their meaning: requested, authorized, spent, transferred
  or returned. Use French dates and F CFA formatting. Apply the same safe readable
  projection to CSV while preserving its event selection and exact values.
- Long titles, reasons, unbroken strings and many Task/Subtask changes must remain
  readable within a bounded, scrollable drawer, with wrapping/reflow and accessible
  comparisons. Do not discard evidence merely to fit a row or the first page.

The HTML uses sample data and convenient local algorithms. Keep recorded IDs and
relationships rather than its text/date request matching. Keep event-level search
and date filtering before grouping and CSV selection rather than its broader
group-search export behavior. Keep repository cursor pagination (60 default/100
maximum), not the prototype's 12-row client-side pagination. Reuse current
workflow rules rather than its illustrative realization approvals or priorities.

The approved design determines layout and interaction;
do not build the drawer or grouped screen in this planning task. Preserve access
loss cleanup, loading/error/empty states, mobile/keyboard behavior and existing
Activity-tab navigation. New group retrieval depends on backend work; moving the
already-loaded Admin detail into a drawer is presentation-only.

Human-readable projections are required regardless of role or drawer layout.
Checks must include Admin and Validator viewing the same event, creation versus
correction, missing legacy names, exact large amounts, long content and many tasks.

## Performance and data handling

Avoid per-group database lookups and full snapshot loading. Resolve context in
bounded joins/batches and return only current page summaries or event rows.
Aggregation/filtering of JSON facts may need indexes; choose them only after
inspecting query plans on representative disposable data, including many events
per record. Check count and export plans as well as first-page latency. This is
focused implementation validation, not a broad benchmark or production scan.
No new index/schema is assumed now; any justified index migration needs normal
compatibility checks. Do not introduce persisted summaries or background workers.

## Sequence by module

### UI review correction plan — 2026-12-04

Outcome: deliver the already-approved Admin and Validator History screens against
the four History screenshots and final prototype `gh*` functions. The review
confirmed missing implementation, not a new visual design decision. No new
business workflow, historical-data rewrite, migration or deployment is planned.
Keep the current-situation filter removed. Reuse existing drawer, filter, event
formatting and protected download components wherever their contracts fit.

1. **H4a — Connect the role-specific lists.** Keep Admin chronological events;
   connect Validator to the existing grouped endpoint. Render dossier identity,
   current situation, latest matching event, date and Consulter. Count dossiers
   for Validator and events for Admin. Preserve server pagination and permission
   cleanup. Do not group only the currently loaded flat event page.
2. **H4b — Implement both readable drawers.** Consulter opens the shared bounded
   right drawer. Admin sees the selected event; Validator sees the dossier's
   paginated significant history and authorized related links. Reuse existing
   direct-value and Information/Avant/Après formatting; remove redundant Succès
   labels, preserve reason line breaks and historical Task/Subtask names. Check
   long titles, unbroken text and many changes without clipping or hiding evidence.
3. **H4c/H3 — Finish filter presentation and export alignment.** Replace the
   expanding panel with the supplied floating panel, temporary selections,
   Apply/Reset and removable chips. Use the role-specific fields listed above,
   excluding situation. Check which agreed fields the API already supports;
   complete only necessary selection/CSV parity through existing query seams.
   Export matching events, independently of the full history opened in a drawer.
4. **H5 — Verify the delivered screen.** Run focused frontend checks for both
   roles, drawer pagination, filters/export and access loss. Run backend checks
   only for changed query/export behavior. Render populated, empty and filtered
   lists plus both drawers; compare directly with references at desktop, narrow
   width and 200% zoom. Check keyboard open/close/focus return and loading/error
   states. Record the source branch and artifact actually inspected.
5. **Independent review.** A separate review-only agent checks the actual diff,
   approved requirements, rendered comparisons and verification evidence. Fix
   concrete findings and return the candidate to that same reviewer before
   reporting the UI complete. No commit, merge or deployment is implied.

### Preventing another incomplete UI handoff

The earlier delivery stopped at H2 although the approved feature also required
H3/H4. Backend tests could not establish that the designed screens existed.
This is a delivery-boundary and reporting issue, not a reason for more abstraction.

- Keep each module explicitly marked implemented, verified or remaining. A backend
  milestone must say “backend ready; UI pending”, not “History complete”.
- For each visible requirement, identify its component, API connection and
  rendered comparison. An unchanged frontend cannot satisfy a redesigned screen.
- Finish the authorized feature through the visible user journey. If a genuine
  blocker prevents it, state the exact missing outcome rather than silently
  treating the current module boundary as completion.
- Compare screenshots during implementation, before final review. Automated tests
  and lint supplement this check; they do not establish visual conformity.
- Report local implementation, merge and deployment separately so the user knows
  which version they can actually see. No new product decisions are needed here.

| Module | Deliverable and dependencies | Checks |
| --- | --- | --- |
| H1 — Meaning and event mapping | **Documented and reconciled.** Confirmed grouping, significance, current situation and supplied presentation recorded. | Independent document review; retained producer shapes and fixtures must still be verified in H2. |
| H2 — History query and projections | After H1, implement typed grouping, group pagination/detail and filter options; fix PTA Project linkage and meaningful progress/subtask projection. Preserve flat Admin contract unless a concrete required addition is agreed. | PostgreSQL role isolation, hidden drafts, guessed groups, equal timestamps, pagination both ways/counts, invalid cursors/filter combinations, legacy fallback, source changes and current statuses. |
| H3 — CSV parity | After H2, extend existing selection to the same approved filters and grouping membership while retaining event rows. | Matching filtered event set, no duplicates/omissions, permission changes, bounds, formula safety, exact amounts/reasons and coherent audit evidence. |
| H4 — Role presentations | After H2, wire Admin drawer and Validator groups/group events using supplied designs and readable existing History formatting; integrate H3 export before completion. Preserve Activity History. | Role journeys, filter resets, progressive group pagination, readable details, long content/many tasks, export, denial cleanup, responsive/keyboard design checks. |
| H5 — Integrated review and release candidate | Review combined History work on main-based branch; reconcile only actual overlap with later cleanup. No merge/deploy authorized by this plan. | Admin/Validator/other-role API+browser paths; Activity timeline regression; export reconciliation; any migration against the tested candidate; separate independent review and correction loop. |

Reuse `backend/tests/audit/test_audit_history.py`,
`backend/tests/webapi/audit_export/test_behavior.py` and related contract tests;
frontend `pages/AuditHistory/*test.jsx`, `hooks/useAuditHistory.test.jsx` and
`hooks/useActivityHistory.test.jsx`, plus existing audit browser journeys.
Runtime tests are planned evidence, not claimed results. Each module ends with a
review-only agent inspecting actual requirements/diff/checks; fix findings and
return the candidate to the same reviewer before declaring the module complete.

Coordination: History is independent of cleanup M1–M5. Its query vocabulary and
event changes may interact with execution tests; compare changed files when later
integrating cleanup, without merging that whole branch merely for the skill.
The reusable skill and its routing already live on local main so new work gets
the same clarity/data-ownership guidance.

## Confirmed decisions and remaining choices

1. Confirmed: a group qualifies when any significant authorized event matches the
   selected dates. Proposed ordering uses its latest matching event; opening it
   retrieves its full authorized history, clearly separated from matched events.
2. Confirmed: display current record status separately from recorded event state.
   A status filter is not exposed because deriving it for all candidates before
   pagination adds unbounded work. PTA status remains not applicable, and an
   Activity's approved baseline and pending amendment are still shown separately.
3. Confirmed: hide routine draft saves only from general History, keeping
   Activity-tab behavior. Apply the same significance policy to its CSV.
   Preserve the significant-edit
   boundary: plain draft `activity.replace` saves versus recorded amendment changes, corrections,
   submission/resubmission and decisions. Do not suppress all modifications.
4. Confirmed: legacy unresolved events remain individually identified entries
   marked as record unavailable, preserving authorized evidence without guessing.
5. Confirmed: CSV contains matched event rows only under active date/search filters, rather
   than every historical event of each matching group.

6. Confirmed: Virement confirmations/corrections belong with their Virement request;
   reversement declarations/corrections belong with their linked Reversement request.
7. Confirmed: Admin keeps chronological events and adopts the readable drawer and
   shared filter styling. Its drawer is included in the first delivery.
8. Confirmed: backend first; designs followed and are now available in the original
   checkout. Reuse existing business facts/components; no new workflow is authorized.

No unresolved user choice currently blocks implementation. Verify retained audit
shapes and reuse current situation rules during H2; surface a concrete conflict
if source inspection reveals one. This report is source-based;
documentation checks and independent review do not establish runtime readiness.

## Remaining effort and ways to shorten delivery

These are provisional human engineering effort ranges, based on source inspection,
not measured comparable delivery. They are not an agent runtime or calendar promise.
Each implementation module includes focused tests, independent review and fixes.

| Module | Remaining effort | Confidence / main uncertainty |
| --- | --- | --- |
| H1 reconciliation | Included in this document update | Source mapping still needs runtime fixtures in H2 |
| H2 query, filters and readable projections | 2–3 days | Medium: legacy shapes and historical execution-name projection |
| H3 CSV parity | ½–1 day | Medium: existing export is reusable; selection parity needs checking |
| H4 both role screens | 1½–2½ days | Medium: supplied designs and existing timeline help; long content and role differences need verification |
| H5 combined verification | 1–2 days | Medium-low: cross-module integration and shared branch changes |

Total remaining implementation effort: **5–8½ engineering days**. H5 covers
combined journeys and integration findings only, not a second charge for module
reviews. Sequence H2 first, then H3/H4, then H5; H3/H4 can overlap only with actual
independent ownership and agreed contracts. No staffing or calendar saving is
assumed. External waits are excluded.

Time-saving choices already settled: grouping stays with requests, Admin uses the
shared presentation, and supplied designs remove the visual-input wait. Reuse
existing safe projections, timeline formatting, filter controls and CSV delivery.
Check disposable PostgreSQL setup early and coordinate overlapping audit files
with other agents. Narrow tests while iterating, then run the required combined
checks. Do not skip permission, exact-money or review gates to meet the estimate.
Refresh ranges after H2 establishes actual data/query costs; do not ask the user
again about settled scope merely to improve the estimate.

## H1 progress and verification

- Latest reconciliation: request completion grouping, both role drawers, supplied
  designs, human-readable details/CSV, current-situation display and remaining
  effort estimates are recorded. A separate reviewer checked the plan, owning
  History rules, source models/vocabulary and final HTML reference. One ambiguity
  between stored Activity state and derived situation display was corrected;
  re-review found no remaining concrete findings. `git diff --check` passed.
  This is documentation evidence only; no runtime suites were run for this update.
- Inspected the actual audit writer/validator, action vocabulary, compact-fact
  and safe-presentation helpers, planning controllers, and persisted PTA,
  Activity, financial-request, settlement and reversement models.
- Recorded the producer-to-record mapping, parent links, current-status source,
  significance boundary and unresolved-legacy fallback above. The mapping keeps
  Activity History broader than general History and keeps each financial request
  distinct on one Activity.
- Updated `docs/business-rules.md` and `docs/engineering.md` with the accepted
  rules. No runtime suite was run because this slice changes documentation only;
  `git diff --check` passed and the diff was reviewed directly.
- Remaining work is H2 query/projection implementation and its PostgreSQL,
  authorization, pagination and legacy-fixture checks. H1 does not claim those
  checks passed.

## H2 progress — review corrections, 2026-12-04

- Added the typed grouped-history response models and validator-only routes for
  group lists and paginated group-event retrieval. The existing Admin flat
  `/api/v1/audit-events/` contract is unchanged.
- Added server-side grouping for Activities, PTA records, financial
  requests, Virement confirmations and linked Reversement declarations. Group
  rows reuse the existing sanitized event projection and validator visibility
  predicate; guessed or hidden group identities return no data/404 rather than
  exposing audit payloads.
- Replaced the in-memory scan/cap with SQL grouping, counts and bidirectional
  keyset pagination. A repeatable-read transaction keeps each response coherent.
  Only the selected event/page projection is loaded. A regression fixture retains
  a four-event drawer with more than 10,000 unrelated events; the existing CSV
  limit is unchanged. Empty/malformed legacy links remain distinct event entries.
- Added `subtask.execution_*` to business-history selection and projected
  progress changes, including recorded Task/Subtask names from the approved
  revision. Historical names remain stable after later renames; missing revision
  evidence is shown as unavailable.
- PTA Project filtering/name search, significant-event filter choices, readable
  creation details, zero-spending identity and request/completion grouping are
  corrected. Activity rows distinguish current administrative situation from
  recorded workflow states; PTA and unavailable records have no invented status.
- Coverage now exercises hidden drafts, role isolation, four-page navigation in
  both directions, equal timestamps, invalid filters/cursors, legacy evidence,
  virement confirmation and approved/recorded reversement in their request groups.
  Activity-tab history remains unchanged; routine draft saves are omitted only
  from general History and its CSV selection.
- Current Activity situation remains visible on each page, but its filter and
  status filter-options endpoint were removed because deriving it for every
  candidate before pagination adds unbounded work. Record-type, Project, search
  and date filters remain. No financial rules are duplicated in History.
- H3 CSV filter parity and H5 acceptance remain outside this correction slice.
  H4 frontend implementation is present in this worktree but has not passed
  browser visual acceptance. No migrations, deployment, commit or merge performed.
- Final verification results are recorded below; earlier interrupted/failed runs
  are not substitutes for a completed final run.

Final focused verification on the corrected candidate: `31 passed` across
`tests/webapi/audit_history`, `tests/webapi/audit_export` and
`tests/audit/test_audit_history.py` against disposable PostgreSQL 14
(`TEST_DATABASE_URL`, 2026-12-04). Ruff and `git diff --check` pass. The suite
emits one existing Starlette/httpx deprecation warning. Focused mypy still reports
nine pre-existing errors in `authentication.py` and `planning/core/service.py`;
the touched typed modules add no errors. No broad suite, browser acceptance,
query-plan measurement or staging validation was run.

## Latest History correction slice — 2026-12-04

Resolved the startup `Query` import, filter-option counts/search cursor binding,
cross-account drawer placeholder scope, and filter draft reset/removal. Admin
keeps its chronological table with a right-hand consultation column and headers
when empty. Validator request rows identify their parent Activity. Both use a
bounded 700px drawer, shared readable attribution, shared filter controls and
an anchored dismissible filter panel. Long unbroken comparison values wrap;
many changes remain scrollable within the drawer. Financial navigation uses the
existing Activity finance route, explicitly labelled “Voir les demandes
financières”; no unsupported precise-request deep link is invented.

Activity situations now load page-level execution evidence in bounded collection
queries and reuse existing funding/closure checks. This is a read-only input
seam, not a second financial rules engine; mutation callers retain their existing
database/locking path. A three-Activity regression compares History with the
execution API for incomplete, completed and overspent work, asserting both the
expected situations and equal SQL counts at page sizes one and three.

Candidate: `/tmp/mjl-history-plan`, branch `plan/general-history`, uncommitted.
Current evidence (supersedes earlier results only for these checks):

- `npm run test:unit -- src/pages/AuditHistory/audit-history.test.jsx
  src/pages/AuditHistory/activity-timeline.test.jsx src/hooks/useFilterOptions.test.jsx`:
  **16 passed**.
- `npm run build`: passed; final visual artifact `index-9ftShbB8.js`.
  Existing large-chunk warning remains.
- `MJL_PLAYWRIGHT_PORT=4283 npm run test:e2e -- e2e/auth/history-presentation.spec.js`:
  **5 passed** against that rebuilt artifact. Screenshots cover Admin and Validator,
  filters, drawer, desktop/mobile and 30 long comparisons. API responses are
  isolated browser fixtures; this is not a live-backend browser acceptance run.
- Frontend lint: zero errors, existing AccessProvider cleanup warning.
- Backend query/status focused mypy: nine existing errors in authentication/core
  service, none in the selected changed modules. Including the web router expands
  imported modules and reports 79 errors in 19 files; no clean typecheck claimed.
- Final disposable PostgreSQL run: **29 passed, 38 deselected**, using
  `pytest -q --tb=short tests/webapi/audit_history tests/webapi/audit_export
  tests/audit/test_audit_history.py tests/execution/test_disbursement.py
  -k 'history or group or execution_names or agent_submits_and_distinct_reviewers_authorize
  or submission_rejects_incomplete or historical_overspending'`.
  This is a selected run, not the full export/financial suite. Existing
  Starlette/httpx deprecation warning remains. The new three-Activity parity and
  query-count test also passed independently before this run.
- Ruff and `git diff --check` pass. Separate standards and UI reviewers closed
  their concrete findings after reinspection; reviews are not user acceptance.

One adjacent financial test used a truthy string `"0"` as its request amount and
hit schema validation before its intended business guard. Its payload now uses
`"1"` to exercise the zero-spending rejection; production rules are unchanged.
Earlier setup failures and stale-preview browser runs are not final evidence.
Lesson: rebuild before preview-based visual tests and inspect overflow screenshots,
not just dialog dimensions. No migration, commit, merge or deployment in this slice.

## Five-finding follow-up — 2026-12-04

Scope: fix only the five findings from the fresh review. Search text is separate
from the temporary filter-panel draft: opening the panel preserves typed text;
search Enter uses applied filters, never dismissed edits. Reversed date ranges
stay in the panel with a readable error, and a rejected Validator list offers
Reset. Search entry is limited to the existing API's 200-character bound.

Existing `activity_context` now supplies readable pending modification, withdrawal
or transfer context alongside the current execution situation, retaining the
approved baseline without displaying revision identifiers. Searchable Activity
and author selectors use their own labels instead of Agent wording. Flat History,
grouped History and CSV share the typed record filter and reject unknown types.
No schema, financial-rule or authorization changes; broader Admin filter redesign
remains excluded as noted above.

Each new regression was run failing before its correction. The record-type API
test then passed on isolated PostgreSQL, comparing actual list and CSV event IDs.
The first corrected browser run passed all nine tests; a final rerun additionally
checks clearing a date error with Reset. Focused frontend unit checks passed 16
tests. Final suite/build results are recorded after completion below.
Separate specification and standards reviewers rechecked these corrections and
reported no blocking findings; neither review is user acceptance.

Lesson affecting future checks: cover typing search → opening/dismissing filters →
Enter, and test invalid-filter recovery. Standalone Apply/Reset checks did not
exercise the shared-draft bug. Existing draft/applied-state rules remain unchanged.

Final verification for this follow-up, on the same isolated uncommitted candidate:

- Disposable PostgreSQL: `pytest -q --tb=short tests/webapi/audit_history
  tests/webapi/audit_export tests/audit/test_audit_history.py` — **33 passed**,
  no deselection, 224.32 seconds. Existing Starlette/httpx deprecation warning.
- `npm run build` — passed, final browser artifact `index-CkSybasv.js`;
  existing large-chunk warning remains.
- `MJL_PLAYWRIGHT_PORT=4283 npm run test:e2e -- e2e/auth/history-presentation.spec.js`
  — **9 passed**, including the final date-error Reset assertion. Controlled
  browser fixtures, not staging acceptance.
- Focused History/ActivityTimeline/filter-option unit command recorded above —
  **16 passed**. Touched-file ESLint, Ruff and `git diff --check` passed.
- Both independent reviewers cleared the five-finding fixes; the UI reviewer
  also rechecked the final Reset adjustment and explicit filter-scope boundary.

No migration, commit, merge or deployment. No full-project test or new full
typecheck run is claimed; earlier documented typecheck limitations still apply.

## Main integration verification — 2026-12-04

Candidate: History `38c6301d` merged without conflicts into main `b7900bd2`
in `/tmp/mjl-history-merge.dVWOEE`. Main's newer slim Activity/execution
contracts and disabled account role changes are retained. No migration changes.
Separate specification and standards reviewers inspected the combined source.

- `npm run build` passed; tested artifact `index-C_4cEVIJ.js`.
- `MJL_PLAYWRIGHT_PORT=4283 npm run test:e2e -- e2e/auth/history-presentation.spec.js`:
  **9 passed**, final rerun 24.6 seconds.
- Full `npm run test:unit`: **446 passed, 13 failed, 5 skipped** (78 files).
  Every failing test reproduced on unchanged main using focused runs of
  `execution-finance`, `planning-projects-ptas`, `planning-documents`,
  `planning-workflow`, `ActivityBriefModal`, `state-handling` and `usePTAs`.
  These existing failures remain unresolved; this is not a green full suite.
- Disposable PostgreSQL expanded check with `pytest --import-mode=importlib -q
  --tb=short`: **45 passed, 4 failed**. Included complete `webapi/audit_history`,
  `webapi/audit_export`, `audit/test_audit_history.py`, `webapi/activity_detail`,
  `webapi/activity_execution_detail`, `webapi/activity_disbursements`,
  `webapi/activity_reversement`, `webapi/account_administration`, plus focused
  disbursement submission/overspending, mistaken shortfall recovery, zero-spending,
  reviewed correction and closure scenarios. All four failures reproduced on
  unchanged main: Activity-detail projection/review, both reviewed-itemized-
  correction variants and atomic closure. Initial default-import collection
  failed on duplicate `test_contract` module names; no tests ran in that attempt.
- API import, touched backend Ruff and staged whitespace checks passed.

No merge-specific regression was detected by these checks. Existing main failures
limit regression confidence and need separate follow-up; they are not silently
fixed or counted as passes. No push, deployment or staging acceptance is included.
