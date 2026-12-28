# Engineering standards adoption

Updated 2026-12-24. This page records current project adaptations and remaining
adoption work. Historical implementation logs and test transcripts belong in
Git history or the relevant review record.

## Accepted adaptations

- SIGRE uses React/Vite JavaScript and FastAPI/SQLAlchemy/PostgreSQL while
  retaining the ownership, authorization, transaction and verification rules in
  the accepted API and UI standards.
- Existing feature modules may be migrated incrementally. New code follows the
  current feature ownership and shared-helper rules in
  [engineering](engineering.md); no generic workflow or repository framework is
  introduced.
- Controlled forms use submit-time validation, inline French field errors and a
  plain summary. API messages are preserved when safe; authentication failures
  stay generic. See the reusable
  [form-error skill](../skills/form-error-experience/SKILL.md).
- Planning and execution lists use actor-scoped reads, bounded pagination and
  separate temporary form state. Browser-local selection memory does not change
  server authorization.
- Reports and exports keep exact XOF values and human-readable local dates.
  Private API responses and authenticated documents remain network-only in the
  online-only PWA.
- The shared mobile sidebar subscribes to Router navigation completion to close
  its disclosure, with keyboard dismissal and focus return. Automatic table
  sizing wraps descriptive content while preserving atomic dates, amounts and
  actions; detail task names retain a readable minimum, not a fixed column width.
  Horizontal overflow belongs to the table container. Existing badge tokens stay
  unchanged. See the [phase 1 review](client-meeting-plan.md#phase-1--corrections-après-revue)
  for the browser evidence and remaining client refinements.

The Phase 2 Project/PTA selector shares presentation only: routes retain selection,
pagination and Query ownership. Financial dialogs omit empty history and redundant
type labels while preserving amounts, documents and decision evidence. Filter drafts
remain in their owner; closed popovers unmount so they cannot intercept dialog Escape.
The reviewer creation shortcut navigates through an effect with stable dependencies,
avoiding repeated redirects caused by newly allocated navigation props.

The consolidated Dashboard reuses the existing authenticated read transaction,
shared cursor signing, RestClient/useAPI, Router/Query and dialog/filter primitives.
Ordering tuples keep pagination usable after an action leaves a queue. Exact XOF
strings, availability/coverage and mean numerator/count are server-owned facts;
UI formatting performs only the final exact physical rounding. The shared
execution evidence loader now belongs to `planning/operations` for use by History
and batched settlement projections. Approved historical evidence is loaded only
where existing integrity checks require it; no reporting schema is added.
Dashboard follow-up reuses Radix Popover for label help and one availability-aware
metric renderer for cards, tables and drawer totals. Authorized selected-option
lookup reconciles incompatible years without discarding valid or unresolved
legacy PTA selections. Desktop and stacked narrow tables share one renderer.

## Remaining adoption work

- Apply the accepted API/UI standards to newly modified modules and keep their
  local references valid when they change.
- Keep project status concise and update it when a capability or operational
  boundary changes.
- Recheck the production VM, backup/restore and notification procedures against
  the exact `preprod` release candidate before any deployment claim.

The standards, business rules and security guide are the authorities. This page
does not authorize a feature, migration or deployment.
