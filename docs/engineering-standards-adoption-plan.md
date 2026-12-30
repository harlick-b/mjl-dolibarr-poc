# Engineering standards adoption

Updated 2026-12-14. This page records current project adaptations and remaining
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

- VM integration retains the pure ASGI security middleware so document responses
  stream without buffering. Safe form errors coexist with generic authentication
  failures and `Retry-After`; the grouped history endpoints share the existing
  request budget and private-response cache policy.
- The VM settings boundary validates an explicit mapping from the Vault
  adapter, with no environment/file fallback. It reuses the auth policy and SMTP
  transport, hides secret inputs in errors, and adds no HTTP/API contract or
  provider framework. The web factory now loads fixed records from the protected
  bootstrap mount; client activation and job CLI integration remain gated.
- Activity document and Partner-logo byte storage use injected PostgreSQL or
  S3-compatible implementations. Use cases retain authorization and audit;
  remote writes occur before the final database commit and delivery rechecks the
  current reference before returning bytes. PostgreSQL remains staging's default;
  Vault startup and client-service verification remain gated. Local real-MinIO
  coverage now verifies protected delivery and outages. Remote document readers
  use captured scalar references outside the database session and reauthorize
  before delivery; no API contract or additional abstraction is introduced.
- Financial attachments reuse the same object client for décaissement, virement
  and reversement. Submission preauthorizes before remote writes, then rechecks
  financial rules in its existing atomic transaction. Reads use scalar snapshots
  and fresh authorization after remote I/O. Migration `0061_financial_storage`
  preserves PostgreSQL rows and protects immutable remote references; no frontend
  contract or financial approval rule changes.
- Schema integrity uses two exact whole-manifest fingerprints for the current
  migration head: freshly migrated and independently reviewed PostgreSQL 17
  restored definitions. Repeated and populated restores establish the second
  representation; altered rules remain rejected. No runtime normalization,
  learning or per-object mixing is allowed. Revalidate both expectations after
  schema changes, including real dump/restore checks.

VM configuration composition reuses the existing auth service, SMTP transport and
job/operator use cases. The VM policy supplies the existing security-log bound
explicitly; legacy staging retains its environment setting. No API/data contract
or additional service layer is introduced.

The isolated Vault protocol client accepts bootstrap values explicitly in memory,
uses one AppRole token per retrieval session, bounds streamed responses, disables
environment transport settings and returns sanitized errors. It does not read
files/environment, wire VM startup or choose credential delivery; those remain
caller responsibilities. The VM adapter now reads the agreed owner-only bootstrap
file and composes the fixed service/application records. PostgreSQL uses
`verify-full` and a fixed read-only CA mount; SMTP requires an explicit mode.
No environment fallback, new provider framework or public API contract is added.

The first Keycloak slice validates the client-supplied VM record and carries it
through the existing application factory without changing staging or standard
authentication. The standalone OIDC client uses Authlib's code-flow claims
validation and joserfc signatures, restricts discovery endpoints to the configured
HTTPS origin, and disables environment transport settings and redirects. Provider
errors and token representations omit secrets. The protocol boundary is consumed by `KeycloakLogin`, which owns short database
transactions around external calls. The existing auth middleware renews SSO
sessions; transactional guards independently reject expired provider authority.
No role mapping is guessed from configuration field names. An explicit verified
claim adapter remains absent in production until the ministry contract is known.

Account separation uses the existing User model and credential workflows:
an immutable login-type column and database checks preserve standard accounts
and prevent password credentials on Keycloak accounts. Existing email uniqueness
and user IDs remain shared. Guards reuse existing invitation/recovery/OTP errors;
no new public API or provider abstraction is added. Schema integrity includes
the new constraints and trigger in both fresh and restored database manifests.

The browser journey reuses opaque app cookies, CSRF, rate limits, existing
security headers and audit. Three additive tables bind external identity, consume
login state once and encrypt refresh credentials with a domain-separated key
from the existing app key. One committed renewal claim prevents concurrent reuse
of a rotating token; uncertain renewal requires signing in again. React uses the
shared RestClient/Query and a small auth-owned component; it stores no provider
tokens. Session verification retries only `sso_renewing`, within its existing
ten-second deadline. Renewed identity changes reuse the established 401/cache
purge flow rather than introducing another browser identity notification contract.
Logout closes local access before opening the provider confirmation page.

The VM-only login presentation follows the supplied login reference without
changing staging or local sign-in. Known SSO failures keep bounded reason codes
in server logs and expose a request reference for support; provider payloads,
tokens and personal details remain excluded. Existing API and security-log
boundaries own the implementation; no diagnostic framework is added.

The VM `/auth/callback` alias is an exact Nginx internal rewrite to the existing
versioned API handler. It reuses the API proxy protections; the backend retains
the externally configured redirect URI and exact same-origin validation.

## Remaining adoption work

- Apply the accepted API/UI standards to newly modified modules and keep their
  local references valid when they change.
- Keep project status concise and update it when a capability or operational
  boundary changes.
- Recheck the production VM, backup/restore and notification procedures against
  the exact `preprod` release candidate before any deployment claim.

The standards, business rules and security guide are the authorities. This page
does not authorize a feature, migration or deployment.


### Early SSO admission — 28 December 2026

The existing authentication/controller and cookie/CSRF boundaries remain owners.
The verified OIDC result carries access claims only on the backend. A single
ministry mapper supplies existing login transactions; no provider framework or
browser token state. The existing immutable `auth_type` column is exposed as
`identity_source` in session/account projections, aligning the future permission
contract without adding duplicate stored identity sources. `AuthorizedUser` reuses
the permission branch's static narrowing after the non-null role guard; no second
ORM entity or runtime wrapper. Nullable-role account display and the shared waiting
screen use the existing Router/Query, locales, Helmet and fallback components.
Historical Partner labels remain displayable without authorizing Partner entry.
Existing account-list pagination is unchanged by this bounded SSO slice.


### Main/preprod integration — 28 December 2026

Retain preprod's applied schema lineage, immutable `auth_type`, storage references,
PDF validation and token verification. Main's standard-account UI/API uses the
same projected `identity_source`, backed solely by `auth_type`; no second column
or permission framework is imported. `0065_vm_attachment_limit` raises size checks
without changing storage backend/reference completeness or immutability. Gateway
request allowance becomes 31 MiB so the 30 MiB file limit can pass with request
metadata; actual file validation remains 30 MiB. Account lists retain the existing
legacy pagination contract from both source branches; no unrelated rewrite.


### Saved percentage normalization — 28 December 2026

Reuse the existing whole-percentage conversion at the saved Activity validation
boundary and in the editor. Preserve the API's decimal string contract and strict
integer form validation; fractional values must not be rounded into valid input.
Routed regression checks cover task and subtask weights and the actual
submission/version-refresh flow. No new standard exception is needed.


### Ministry deployment compatibility — 30 December 2026

Reuse the Vault settings adapter and existing SMTP transport; accept ministry
text `"true"` only as STARTTLS on port 587, retaining explicit encrypted modes.
The fixed private Compose gateway identity is deployment-owned rather than a
ministry Vault field. Keep generic forwarding trust disabled and preserve public
HTTPS origins, cookie/CSRF protections and callback routing behind internal HTTP.
Share gateway request handling between explicit legacy TLS and ministry HTTP
build targets; staging and business API/UI contracts are unchanged. No new
API/UI standard exception or data migration is introduced.
