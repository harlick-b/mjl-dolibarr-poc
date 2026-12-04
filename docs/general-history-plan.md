# General History — architecture review and implementation plan

2026-12-04. Planning only; no application, API, schema or UI changes made.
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
Approved visual designs are required before implementing the new presentation.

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

1. There is no group identity, group list/count, group cursor, record-type/status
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
Validate supported record-type/status combinations. Narrow actor fields to actual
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

Extend the existing export selection with the approved type/status/date semantics.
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
Do not lose such events silently under an unfiltered view. Explicit Project/status
filters cannot match unavailable facts; communicate that limitation.

No production-data audit was performed. Legacy incidence and real data volume are
unknown. No history or retention rewrite is proposed.

## Frontend-only work, after designs

Keep Admin's chronological query. Give Validator a group query and fetch only
the opened group's event pages. Use Query for server state, Router for filters,
and local state for selected drawer context. Reuse EventDetails formatting and
protected export behavior. The approved design determines layout and interaction;
do not build the drawer or grouped screen in this planning task. Preserve access
loss cleanup, loading/error/empty states, mobile/keyboard behavior and existing
Activity-tab navigation. New group retrieval depends on backend work; moving the
already-loaded Admin detail into a drawer is presentation-only.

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

| Module | Deliverable and dependencies | Checks |
| --- | --- | --- |
| H1 — Meaning and event mapping | Apply confirmed choices below; define event mapping and type-specific status vocabulary, including each producer's significant event/record identity/parent and source of current status. Update owning business/engineering guides with accepted decisions. | Producer/legacy fixture matrix; distinct requests on one Activity; no guessed facts; separate general/Activity significance policy. |
| H2 — History query and projections | After H1, implement typed grouping, group pagination/detail and filter options; fix PTA Project linkage and meaningful progress/subtask projection. Preserve flat Admin contract unless a concrete required addition is agreed. | PostgreSQL role isolation, hidden drafts, guessed groups, equal timestamps, pagination both ways/counts, invalid cursors/filter combinations, legacy fallback, source changes and current statuses. |
| H3 — CSV parity | After H2, extend existing selection to the same approved filters and grouping membership while retaining event rows. | Matching filtered event set, no duplicates/omissions, permission changes, bounds, formula safety, exact amounts/reasons and coherent audit evidence. |
| H4 — Role presentations | After H2/H3 and approved designs, wire Admin drawer and Validator groups/group events; preserve Activity History. | Role journeys, filter resets, progressive group pagination, details, export, denial cleanup, responsive/keyboard design checks. |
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
2. Confirmed: filter by current record status, explicitly distinguished from recorded
   event state. Historical/as-of status would require a separate reconstruction
   contract and is not assumed. H1 must also define type-specific values: PTA
   status is not applicable, and an Activity's approved baseline and pending
   amendment must not be flattened into a misleading single lifecycle value.
3. Confirmed: hide routine draft saves only from general History, keeping
   Activity-tab behavior. Apply the same significance policy to its CSV.
   H1 must specify the significant-edit
   boundary: plain `activity.replace` saves versus separately recorded corrections,
   submission/resubmission and decisions. Do not suppress all modifications.
4. Confirmed: legacy unresolved events remain individually identified entries
   marked as record unavailable, preserving authorized evidence without guessing.
5. Confirmed: CSV contains matched event rows only under active date/search filters, rather
   than every historical event of each matching group.

The user confirmed choices 1–5 on 2026-12-04. H1 still defines the concrete
event/significance mapping and type-specific status vocabulary within those
choices; any remaining business ambiguity must be resolved before dependent code.
Designs remain a separate input for H4. This report is source-based;
documentation checks and independent review do not establish runtime readiness.
