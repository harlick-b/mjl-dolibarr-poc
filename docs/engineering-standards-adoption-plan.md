# Engineering standards adoption

Updated 2026-12-07. This page records current project adaptations and remaining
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

- VM integration retains the pure ASGI security middleware so document responses
  stream without buffering. Safe form errors coexist with generic authentication
  failures and `Retry-After`; the grouped history endpoints share the existing
  request budget and private-response cache policy.
- The VM settings boundary validates an explicit mapping from the future Vault
  adapter, with no environment/file fallback. It reuses the auth policy and SMTP
  transport, hides secret inputs in errors, and adds no HTTP/API contract or
  provider framework. Startup integration remains separately gated.
- Activity document byte storage uses one injected PostgreSQL implementation
  for internal and Partner delivery. Use cases retain transactions/authorization
  and audit, and storage errors become safe 503 responses at the HTTP layer.
  This introduces no schema or frontend contract change; remote IO needs a later
  transaction/reauthorization design before MinIO activation.

## Remaining adoption work

- Apply the accepted API/UI standards to newly modified modules and keep their
  local references valid when they change.
- Keep project status concise and update it when a capability or operational
  boundary changes.
- Recheck the production VM, backup/restore and notification procedures against
  the exact `preprod` release candidate before any deployment claim.

The standards, business rules and security guide are the authorities. This page
does not authorize a feature, migration or deployment.
