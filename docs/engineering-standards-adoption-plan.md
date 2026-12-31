# Engineering standards adoption

Updated 2026-12-30. This page records current project adaptations and remaining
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
  use bounded, non-sensitive explanations and otherwise remain generic. See the reusable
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

## Remaining adoption work

- Apply the accepted API/UI standards to newly modified modules and keep their
  local references valid when they change.
- Keep project status concise and update it when a capability or operational
  boundary changes.
- Recheck the production VM, backup/restore and notification procedures against
  the exact `preprod` release candidate before any deployment claim.

The standards, business rules and security guide are the authorities. This page
does not authorize a feature, migration or deployment.

### Phase 3 — attachment and external-access adaptation

The existing bounded raw-body attachment readers and four database constraints
share the 30 MiB file ceiling; financial metadata keeps its separate 20,000-byte
bound. Migration 0060 updates the schema-integrity manifest, preserves evidence
and refuses a destructive downgrade. FileSelection reuses the existing form
feedback seam for associated submit-time errors. Partner denial is centralized
in authentication context resolution and login, with invitation validation and
direct document-sharing rejection; no new permission framework is introduced.
Existing pagination and immutable response contracts are preserved.

### Phase 4 — première étape : admission indépendante

L’entrée dans SIGRE reste contrôlée par `AuthService.context` et `principal` dans
la transaction existante. Un rôle absent est autorisé pour la session d’attente,
jamais pour un principal métier. `AuthorizedUser` est uniquement un raffinement
de type après ce contrôle ; à l’exécution il reste le même objet ORM `User`.
Aucun nouveau modèle de persistance ni copie de l’utilisateur n’est créé par ce
type. La mutation d’accès garde le verrou/version et l’audit atomique existants.
Le GET historique Utilisateurs conserve son contrat de pagination existant ; le
nouveau PATCH n’ajoute pas de collection. La future gestion des rôles utilisera
le contrat curseur du guide. L’attente intercepte l’arbre protégé avant montage,
sans requête métier et sans nouveau cache de permissions côté navigateur.

### Phase 4 — affectation des rôles existants

Le PATCH de compte réutilise `RoleChange | Deactivation`, le cas d’usage existant,
son verrou, sa version et son audit atomique. Le formulaire réutilise BusinessModal,
RestClient/Query, les erreurs de champ et Sonner ; aucune collection ni migration
n’est ajoutée. L’audit accepte une valeur nulle uniquement pour `before_role` de
`account_role_change`, afin de représenter honnêtement la première affectation.
Cette adaptation du contrat JSON ne change pas le schéma SQL. Le catalogue de
rôles personnalisés et les exceptions restent une étape suivante.


### Saved percentage normalization — 28 December 2026

Reuse the existing whole-percentage conversion at the saved Activity validation
boundary and in the editor. Preserve the API's decimal string contract and strict
integer form validation; fractional values must not be rounded into valid input.
Routed regression checks cover task and subtask weights and the actual
submission/version-refresh flow. No new standard exception is needed.

### Phase 4 — S1 permission foundation

The pure catalogue/evaluator owns action defaults, ceilings and dependencies;
`permissions_for` loads current actor rights once per protected read, without
committing or caching across requests. Existing PTA queries retain principal and
resource checks, cursor contracts and response shapes. Three minimal tables and a
frozen migration seed precede public administration; the user-role constraint
continues to prevent assignment of new profiles. Role lifecycle metadata and write
APIs belong to S5, provider identities to S6. No generic policy engine is added.

PTA list/detail denial reuses the shared fallback and clears protected Query data
while preserving the active observer. Recovery derives from the current query
result rather than a permanent local flag. RestClient, localization, Router and
existing mutation ownership remain unchanged. See the S1 bilan in the meeting
plan for migration, runtime and independent-review evidence and the known baseline
schema discrepancy.


### Phase 4 — S2 programming and responsibilities

Action checks reuse existing controllers and transaction/audit ownership. A finite
SQL predicate shares the catalogue's profiles, exceptions and dependencies with
the pure evaluator; candidate lists apply it before count and pagination. Business
state, visibility, responsibility and contribution safeguards remain in their use
cases. There is no generic workflow engine. Review-stage constraints and strict
response models preserve the actual historical actor role across profiles.

Session projection carries current effective actions. The existing access coordinator
coalesces session reads following protected responses, fences late results by access
generation and invalidates business queries only when actions change. This extends
the existing session owner rather than adding a permissions store; resource actions
still determine record commands. No visual redesign or new administrative UI.
S3 replaces financial correction recipient rules with current action checks.
Final evidence and remaining baseline failures belong to the S2 bilan in the meeting
plan; public configurable roles remain closed until the coverage gate in S5.

### Phase 4 — S3 execution and financial actions

Execution keeps its combined form and API, but authorizes progress/completion/
observation separately from spending. Unchanged fields preserve their stored
values; an actor with neither action cannot create a normalization-only write.
Financial controllers retain transactions, frozen author exclusions and review
stages. One finite action selector shares stage/action checks between projections
and commands; each workflow still owns its financial guards and audit.
Migration 0064 separates the historical actor role from the review stage without
rewriting decisions or weakening immutable evidence guards.

Assignment/reviewer candidate SQL groups catalogue actions only when their profile
ceilings, prerequisites and Admin defaults match. This avoids the observed request
timeout from repeating the entire correlated expression for every action, while
filtering before count/pagination and retaining per-action denial. SQL/evaluator
parity is checked with grouped grants, exceptions, dependencies and inactive roles.
Financial notices and delivery recheck the specific request action; review queues
include expense-correction permissions. Existing UI forms, Router/Query ownership,
French feedback and modal layouts remain. Protected reads/documents and new
reader profiles remain S4; role administration remains S5.

### Phase 4 — S4 protected reads and document publication

Existing queries retain their transaction, cursor and export boundaries. Protected
readers use submitted snapshots for facts, filters and counts; permission denials
also gate existing document/export controls. No new page or client state owner.
Migration 0065 records immutable document/revision publication, keeps unknown
legacy origin unclassified and permits only the first PTF Partner binding. The
binding use case shares Admin authorization, lifecycle serialization and atomic
audit; its public endpoint belongs to S5. Financial attachments reuse upload
permission in their existing transactions. The December 30 PTF modal reuses
BusinessModal, Button and Radix Popover inside the native dialog, with localized
French labels and a separate confirmation. React owns only the temporary choice
and confirmation; its future S5 host owns Query search/pagination/mutation and
RestClient, authorization, conflict refresh and success feedback. No route or
permission-management framework is introduced by the prepared modal.

### Permission split — mixed read responses (December 30)

The approved catalogue split reuses the S1–S4 evaluator and query/controller
seams. Shared execution responses disclose `readable_sections`; unavailable
physical, expense and finance values are `null`, never fabricated zero values.
Execution context can authorize physical **or** financial consultation, while
mutations retain their independent action, assignment and workflow safeguards.
React suppresses denied sections and their requests/actions. Document metadata
and byte delivery (including previews) use separate permissions; financial
attachments follow the same rule. History filtering occurs before pagination,
including financial corrections recorded under existing Activity event names;
cursor totals use that same authorized set. PTA metadata remains readable without
activity access, with nullable child summaries/plans. State filters use the same
financial-read projection as detail responses. React excludes denied child queries
from both fetching and loading-state dependencies.
Frozen migrations map stored grants/exceptions rather than effective privileges,
and refuse a lossy downgrade. These are adaptations of the approved API/UI
contracts, not new workflows or an authorization for S5 screens.


### S5 step 1 — Roles administration (December 30)

Roles reuse the existing evaluator, admission guard, account lifecycle lock and
atomic audit. Migration 0067 stores role names, stable directory keys, optimistic
versions and creation time; downgrade refuses to discard custom/configured metadata.
Role entities use cursor 60/100 pagination ordered by creation time and ID, with
batched counts/grants. The bounded, code-owned permission catalogue is configuration,
returned as `{permissions: [...]}` rather than a cursor entity list. No separate
permission evaluator is added. Existing Users page/size semantics remain; its role
filter accepts a bounded ID so role counts can link to it without opening assignment.

Router owns role selection, Query owns server data and React owns unsaved permission
choices. BusinessModal supplies focus/dialog behavior to the small shared
ConfirmationModal, reused for Roles and the existing PTF confirmation only. Existing
forms, helpText rules, tokens and reference composition govern the screens. The
header-only role-ID reference does not replace the rest of the approved layout.

### S5 step 2 — Users and individual permissions (December 30)

The existing Users page/size contract remains; source/admission filters apply before
count/pagination. Role options reuse the actor-scoped role Query cache; partner
options use cursor 60/100 pagination. The Users projection supplies human role and
partner names and eligible actions; the server still authorizes every command.
Migration 0068 uses the existing role FK and immutable profile to open assignment,
protects partner bindings at database level, and separates permission versioning
from session revocation. Exceptions and their preview use the same evaluator;
transactions and atomic audit stay in the use case under the existing lifecycle lock.

The individual drawer reuses BusinessModal and existing form controls. React owns
only its draft, Query owns persisted data and previews, and RestClient owns requests.
Transient refresh/preview errors preserve drafts; explicit conflict reload starts
from the latest saved state. Existing invitations/lifecycle actions remain, with
SSO source restrictions enforced on server and UI. Custom roles use their profile
for protected visibility/routing and their name for display, retaining their own ID
for assignment. The Users table locally keeps words intact and scrolls when its
content cannot fit; no fixed cell widths or shared table redesign are introduced.

### Shared SSO/storage integration — 30 December 2026

The existing S1–S5 adaptations above remain the main baseline. Preprod's
historical choice to exclude the permission framework is superseded for this
integration; its implementation is not copied over main's evaluator.

The reusable SSO flow keeps verified provider responses on the backend and uses
the existing authentication transactions, session owner, cookie/CSRF protections,
Router/Query and localized UI. The login screen and safe diagnostics reuse those
seams. Support references connect public failures to predefined log outcomes;
no tokens or raw provider data reach the browser or logs. These adaptations are
implemented in the shared integration candidate; live acceptance remains separate.

The stored identity source uses main's `identity_source`, preserving
preprod's immutable login-origin/passwordless constraints. Do not retain two
independent truth fields or mistake a projected field for migrated storage.
Forward revisions 0069–0072 extend the existing main migration chain.

Reusable storage adapters retain use-case authorization, transactions and atomic
audit. Preserve captured object references, reauthorization after remote I/O,
private delivery and the 30 MiB file limit while integrating main's granular
permissions. Normal upgrades preserve PostgreSQL content and MinIO version
references; the explicit one-time validation-database reset is the scoped exception.
SMTP remains a transport implementation behind the existing mail boundary.
No new provider framework, permission engine or public API exception is needed.

Deployment wiring and operator settings stay on preprod. The shared target schema
and its integrity manifest must be verified from a fresh database and main's
existing head; the old validation VM schema may be reset under explicit authorization;
preprod's old fingerprints cannot validate main's new permission schema. See the
[integration plan](main-preprod-integration-plan.md). Existing adaptation records
retain their original phase scope; they do not assert combined-release readiness.
