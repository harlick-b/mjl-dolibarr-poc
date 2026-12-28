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
