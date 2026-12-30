# SIGRE - Roles, Permissions and Keycloak Integration

## Existing strategy review and implementation audit — execution prompt

### How to use this prompt

Give this prompt to the investigating agent **with repository access**. Its output
is one standalone Markdown audit report for a different reviewer **without access
to the repository, conversation, local logs or Ministry documents**. Do not send
this prompt alone to that outside reviewer and expect a repository audit.

This prompt requests investigation and the report, not application implementation.
It is not itself the audit report. Write the report to
`docs/SIGRE_ROLES_PERMISSIONS_KEYCLOAK_AUDIT.md`. Do not edit this prompt or other
project documents during execution. The prior instruction to commit reviewed
implementation changes belongs to a separate completed task; it does not authorize
commits or implementation during this audit.

### Evidence and standalone delivery contract

- Begin with the investigation date, branch, full commit SHA, relevant working-tree
  changes and inspected branch snapshots. Never equate `main`, `preprod`, a passing
  test or client-reported configuration with a verified production deployment.
- Read `docs/business-rules.md` first, then relevant current guides, especially
  `docs/client-meeting-plan.md`, `docs/project-status.md`, `docs/security.md`,
  `docs/engineering.md` and `docs/sso-keycloak.md`. Follow repository instructions.
  Inspect historical branches using read-only Git operations; do not switch,
  merge, fetch, deploy or run migrations. Preserve unrelated working-tree files.
- The latest explicit user decisions govern intended behavior. Code establishes
  implemented behavior; tests establish only the outcomes they actually exercise.
  Record contradictions instead of silently choosing a convenient source.
- Assign stable evidence IDs, such as E01. Each important conclusion must include
  its substance and evidence inside the report: a concise sanitized excerpt,
  actual decision, endpoint contract, schema summary or description of relevant
  control flow. Include file/symbol/line and commit as provenance, but never use
  a local path or inaccessible log as the only support for a conclusion.
- Copy the relevant test result details into the report: source revision, command,
  outcome, date where known, what it proves and what it does not. Distinguish tests
  inspected, historical results, independently rerun checks and unavailable logs.
  A focused successful rerun does not turn an earlier failed broad suite green.
  Do not run application/runtime suites, provider calls, benchmarks or live probes
  for this documentation audit. Perform documentation and reference checks only.
- Reproduce necessary sanitized Ministry requirements in the report. Distinguish
  original Ministry documents from repository summaries and client statements.
  If original material is missing, explicitly limit the finding; do not claim
  to have inspected it or infer a live claim payload from role names.
- General Keycloak capability claims require cited official documentation and the
  relevant version where available. Such references do not establish the client's
  actual configuration. If external sources are unavailable, label capability
  claims unverified rather than guessing. Do not contact Ministry infrastructure.
- Explain the domain and abbreviations (MJL, DSI, PTA, PTF, GS), account categories
  and essential workflow in the report. Explain effects for users before details.
  Mermaid diagrams must also have a readable textual explanation. Do not require
  linked files, images, attachments, hidden conversation context or external tools
  to understand the report's evidence, conclusions and limitations.
- Separate requirement approval, implementation status and evidence confidence.
  An approved requirement may still be unimplemented. Do not use “verified” without
  saying whether it means source inspection, recorded test evidence or runtime
  observation. Planned work is not a defect merely because it is unfinished.

### Approved decision baseline to verify against sources

The following summarizes the user's latest explicit decisions. Preserve them as
requirements, not as claims of delivered functionality. Flag source conflicts;
do not reopen settled choices merely because older documentation differs.

- One role per person, plus individual exceptions: **Selon le rôle / Autoriser /
  Refuser**. Refuser overrides a role grant; returning to Selon le rôle removes
  the exception. Resource scope and mandatory workflow safeguards still apply.
- Separate **Accès à SIGRE** admission from role assignment. Admission without a
  role permits sign-in to the shared waiting page with logout, without business
  data. Lack of admission blocks access regardless of retained roles or grants.
- Every current SIGRE Admin receives authority to manage roles and individual
  exceptions for standard email/password accounts. DSI manages SSO identities,
  admission and roles through Keycloak. Central permission management there is
  desired if supported; its exact representation and configuration are not proven
  by the confirmed role keys. Local administration must not override SSO rights.
- Admin is protected: administration without business editing or approval. GS
  (**Garde des Sceaux**, Minister of Justice) is always read-only: all submitted
  business records, documents and business history, plus users/accounts and
  account administration history. Exclude unsubmitted drafts and secrets. Keep
  navigation, search, filters, downloads and exports, with no mutation actions.
- Observateur is a configurable read-only category: submitted business records,
  documents and business history; no unsubmitted drafts, accounts or account
  administration history. GS and Observateur receive no business notifications
  or emails; necessary authentication mail remains possible.
- PTF is a configurable read-only category limited to one linked Partner. Admin
  supplies that linkage using the established shared modal, including for SSO
  accounts: linkage controls resource scope, not identity or Keycloak rights.
  Unlinked PTF has no business data. Its scope covers its Partner's approved
  activities, with definitive finance after closure and sanitized projections.
  Current documents on those activities require no explicit sharing for now;
  exclude withdrawn documents and unsubmitted draft content. Do not infer broader
  internal-history or notification rights beyond approved sources.
- Role/exception administration screens remain required, including Observateur
  and PTF categories. No new PTF-specific portal, page or business action; reuse
  existing consultation surfaces. Sharing controls remain hidden/disabled.
  Individual grants cannot bypass Admin, GS, Observateur or PTF boundaries,
  resource/assignment checks, no-self-validation, distinct approval stages,
  immutable approvals or exact XOF amounts. Other business roles are customizable.
- The client reports these keys enabled and has confirmed their correspondence:

| Keycloak key                 | Approved SIGRE meaning                                            |
| ---------------------------- | ----------------------------------------------------------------- |
| `sigre`                      | Application admission; not a business role                        |
| `sigre_admin`                | Admin — `ADMIN_PLATEFORME`                                        |
| `sigre_agent_saisie`         | Agent de saisie — `AGENT_SAISIE`                                  |
| `sigre_agent_verificateur`   | Agent superviseur et prévalidateur — `AGENT_VERIFICATEUR`         |
| `sigre_validateur_definitif` | Validateur définitif — `VALIDATEUR_DEFINITIF`                     |
| `sigre_obs`                  | Observateur                                                       |
| `sigre_gs`                   | Garde des Sceaux                                                  |
| `sigre_ptf`                  | PTF — Partner-scoped category, historical `PARTENAIRE` identifier |

These keys do not establish their token location, live login, detailed permission
claims or working synchronization. Do not invent new technical IDs for planned
roles. Do not ask for the already confirmed role values again.

### Starting implementation snapshot — recheck, do not assume

As of 28 December 2026, the consolidated plan has five phases (0–4). Phases 0–3
are committed. Phase 4 has delivered separate admission and guarded assignment of
the three existing business roles to eligible standard accounts. Custom role
management, an action-permission catalogue, individual exceptions and the approved
GS/Observateur/PTF consultation remain pending. External Partner access remains
disabled in the current baseline until the scoped PTF work replaces it. SSO is a
later integration/testing step after Phase 4, with relevant historical work in
`preprod` and a handoff on `main`; these are distinct implementations to inspect.

Record the actual commit and any newer changes when executing this prompt. Do not
assume modular permissions or working SSO already exist because this prompt asks
about them. A capability inventory must say “not implemented” where appropriate,
and keep current behavior separate from approved target behavior.

We have previously discussed the evolution of SIGRE's role
and permission management system.

You have already received functional requirements, asked
clarification questions, received answers, and established
an implementation plan.

Implementation was paused.

Before resuming, I want to conduct an independent architectural
and functional review of the strategy with another AI-assisted
reviewer.

Your current task is to reconstruct, document, and assess the
EXISTING strategy and implementation.

The resulting document must be sufficiently self-contained for
a reviewer who does not have access to this repository, our
previous Codex conversations, or the Ministry's documentation.

IMPORTANT: INVESTIGATION AND DOCUMENTATION ONLY.

Do not resume implementation.
Do not modify application code.
Do not modify API contracts.
Do not modify database schemas.
Do not create migrations.
Do not modify Keycloak configuration.
Do not modify automated tests.
Do not commit changes.

Do not replace or rewrite the existing implementation plan.

You may create a dedicated Markdown audit report following
repository conventions.

## 1. OBJECTIVE

Establish an accurate understanding of:

- What the Ministry requested.
- What we have already discussed and approved.
- What architecture was selected and why.
- What implementation plan already exists.
- What has already been implemented.
- What remains to be implemented.
- How Keycloak is currently configured and used.
- Which responsibilities belong to Keycloak.
- Which responsibilities belong to SIGRE.
- Which questions remain genuinely unresolved.

Do not start by proposing a new architecture.

First establish the existing strategy from actual evidence.

The purpose of this investigation is to enable an independent
review before authorizing further implementation.

## 2. RECOVER THE PREVIOUS STRATEGY AND DECISIONS

Review all available relevant sources:

- Previous Codex conversation context.
- Previous clarification questions and my answers.
- Existing implementation plans.
- Architecture decision records.
- Functional specifications.
- Technical documentation.
- Repository instructions.
- Existing implementation and tests.
- Ministry-provided SSO and Keycloak documentation.
- Relevant version history and existing working-tree changes.

Identify the latest established implementation plan.

Document:

- Its location, version, and current status.
- The original business requirements.
- The questions you previously asked.
- My answers and decisions.
- Decisions explicitly approved.
- Technical choices already made.
- Reasons behind those choices.
- Alternatives previously evaluated.
- Alternatives explicitly rejected.
- Remaining assumptions.
- Decisions awaiting confirmation.
- The point at which implementation was paused.

Preserve the distinction between:

- Explicitly approved requirements.
- Decisions inferred from the discussion.
- Recommendations made by Codex.
- Technical implementation choices.
- Existing production behavior.
- Planned future behavior.

Do not present a recommendation as an approved decision.

If previous conversation content is unavailable, identify
the missing context explicitly.

Do not reconstruct missing answers through speculation.

## 3. MINISTRY REQUIREMENTS AND KEYCLOAK DOCUMENTATION

Review the actual SSO and Keycloak documentation provided
by the Ministry.

This is a primary source for the investigation.

Identify the documents consulted and reference their relevant
sections.

Explain in accessible language:

- What the Ministry's identity infrastructure provides.
- How SIGRE is expected to integrate with it.
- Which authentication protocol is used.
- How users are authenticated.
- How professional accounts are identified.
- How users are associated with SIGRE accounts.
- How application access is granted.
- Whether user roles are transmitted to SIGRE.
- Whether application permissions are transmitted to SIGRE.
- Whether groups are transmitted to SIGRE.
- Whether the Ministry expects centralized role management.
- Whether the Ministry expects centralized permission
  management.
- Which responsibilities remain with SIGRE.
- Which responsibilities belong to the Ministry's DSI.

Distinguish between:

1. What Keycloak generally supports.
2. What the Ministry's Keycloak configuration actually supports.
3. What the Ministry has configured specifically for SIGRE.
4. What SIGRE currently consumes.
5. What the approved implementation plan proposes to consume.

Do not assume the Ministry uses every capability available
in Keycloak.

Identify requirements and restrictions imposed by the Ministry.

Report any discrepancy between the Ministry's documentation
and the existing or planned implementation.

Do not expose secrets, credentials, private keys, complete
tokens, or sensitive infrastructure information in the report.

Use sanitized examples where necessary.

## 4. EXISTING AUTHENTICATION ARCHITECTURE

Document the current and planned authentication flows.

Investigate:

- Existing local authentication.
- Professional SSO authentication.
- Invitations.
- Account creation and provisioning.
- Account activation.
- Account linking.
- Password management.
- OTP behavior.
- Session management.
- Authentication fallback where applicable.
- Account suspension and deactivation.
- Logout.
- Partner authentication.

Determine which flows are:

- Already implemented.
- Partially implemented.
- Planned.
- Explicitly out of scope.

Explain how local accounts and SSO accounts coexist or
are intended to coexist.

Identify the authoritative user identifier used to associate
a Keycloak identity with a SIGRE account.

Explain the behavior when:

- An authenticated professional user has no SIGRE account.
- A SIGRE user has no corresponding Keycloak account.
- An email address changes.
- A professional account is disabled.
- An application role is removed.
- A user loses access to SIGRE.
- The identity provider becomes unavailable.

Only describe behaviors supported by existing implementation,
documentation, or approved plans.

Clearly identify unspecified behavior.

## 5. EXISTING ROLES AND PERMISSIONS IMPLEMENTATION

Inspect the actual repository implementation at the recorded revision.
Describe production behavior only if separate deployment/runtime evidence exists.

Trace authorization from the frontend through the API
to the underlying data-access restrictions.

Identify:

- Existing roles.
- Role definitions.
- Permission catalogue.
- Permission identifiers.
- Permission storage.
- Role-to-permission relationships.
- User-to-role relationships.
- Individual user permissions.
- Permission resolution logic.
- Authorization middleware and policies.
- Frontend permission checks.
- Backend permission checks.
- Existing permission-related APIs.
- Existing administrative functionality.
- Migration or seeding mechanisms.
- Automated tests.

Determine whether the implementation supports:

- Creating custom roles.
- Editing existing roles.
- Duplicating roles.
- Deactivating roles.
- Deleting roles.
- Assigning one role to a user.
- Assigning multiple roles to a user.
- Configuring permissions per role.
- Granting permissions directly to a user.
- Denying permissions directly to a user.
- Restoring inherited permissions.
- Calculating effective permissions.
- Consulting the origin of an effective permission.

For each capability, classify it as:

- Implemented and verified.
- Implemented but incomplete.
- Planned.
- Unsupported.
- Unclear.

Reference actual files, classes, functions, schemas,
and endpoints.

## 6. PERMISSION INHERITANCE AND INDIVIDUAL EXCEPTIONS

Modular permissions are an approved target. Establish whether and to what
extent they are actually implemented at the inspected revision; do not assume
the evolution is complete.

The intended individual permission model includes:

Use role setting:
Inherit the role's permission and remove the individual
exception.

Allow:
Grant the action directly to the user.

Deny:
Refuse the action even when the role allows it.

Verify the actual implementation of this model.

Determine:

- How the three states are represented.
- Whether inherited permissions are stored or calculated.
- Whether individual authorization overrides role settings.
- Whether individual denial overrides role settings.
- How conflicts are resolved.
- How missing permission definitions are treated.
- How newly introduced permissions are handled.
- Whether permissions are recalculated dynamically.
- Whether permissions are cached.
- How permission changes affect active sessions.

Produce separate truth tables for actual implemented behavior and the approved
target. If modular resolution is absent, say so rather than fabricating an
implemented truth table. Include admission, protected-role boundaries, resource
scope and workflow eligibility as mandatory gates outside the action grant.
Label any unspecified target behavior unresolved.

Include at least:

- Role allows, user inherits.
- Role allows, user explicitly denies.
- Role denies or does not grant, user inherits.
- Role denies or does not grant, user explicitly allows.
- Individual exception removed.
- Role permission changed after an exception exists.
- User assigned a different role.
- Multiple external role keys received: current/planned handling under the
  approved one-role rule.

Identify any difference between the intended behavior
and the actual implementation.

Do not modify the implementation.

## 7. HISTORICAL ROLES AND BACKWARD COMPATIBILITY

Existing roles are expected to retain their historical permissions through
the introduction of modular permissions, except for explicitly approved changes
such as the revised Partner/PTF scope. Do not report an approved behavior change
as an unintended regression.

Verify this assumption against the implementation.

Inspect historical, current and planned profiles separately, including:

- Administrateur technique.
- Agent de saisie.
- Superviseur / Prévalidateur.
- Validateur définitif.
- Partenaire.
- Garde des Sceaux.
- Observateur.
- PTF and the relationship to the historical Partner profile.
- Any other existing or planned profile.

For each role, identify:

- Original responsibilities.
- Current permissions.
- Default permission source.
- Existing data-access scope.
- Whether the role is protected or editable.
- Whether its former behavior has been preserved.
- Any unintended permission loss.
- Any unintended additional access.

Produce a readable role-permission matrix based on actual
repository evidence.

If the catalogue is large, organize permissions by business
module.

Distinguish historical built-in roles from custom roles.

Explain whether role names or technical identifiers still
have a special meaning in the application.

## 8. PERMISSION CATALOGUE AND BUSINESS COVERAGE

Establish whether a modular permission catalogue exists, then inventory its
actual entries. If absent, inventory the existing role/action checks and mark
that distinction explicitly; do not assign invented permission identifiers.

Group it according to existing business modules, including
where applicable:

- Tableau de bord.
- Partenaires.
- Projets.
- PTA.
- Activités.
- Tâches et sous-tâches.
- Réalisation.
- Demandes financières.
- Décaissements.
- Virements.
- Reversements.
- Clôture administrative.
- Documents.
- Fiches récapitulatives.
- Historique.
- Notifications.
- Utilisateurs.
- Rôles et permissions.
- Other existing administration features.

For each permission, identify:

- Technical identifier.
- Human-readable business meaning.
- Associated module.
- Actions controlled.
- Relevant API endpoints.
- Relevant frontend functionality.
- Default roles receiving the permission.
- Dependencies on other permissions.
- Remaining contextual restrictions.

Identify:

- Permissions defined but unused.
- Permissions partially implemented.
- Business actions without a corresponding modular permission.
- Multiple permissions with overlapping responsibilities.
- Existing hardcoded role checks.
- Permissions that cannot function independently.

Do not invent permissions that do not currently exist.

Clearly separate missing capabilities from proposed additions.

## 9. BUSINESS RULES AND DATA-ACCESS SCOPE

Investigate how SIGRE distinguishes:

- Permission to perform an action.
- Permission to access a business record.
- Eligibility to perform an action at the current workflow stage.

Explain the current relationship between modular permissions
and existing business restrictions.

Review:

- Activity assignments.
- Project access.
- Partner ownership.
- PTA access.
- Financial visibility.
- Internal administrative information.
- Partner-visible information.
- Workflow statuses.
- Validation sequences.
- Administrative closure requirements.
- Read-only profiles.

Determine what happens when a permission is granted individually
to a user whose original role did not include that action.

For example:

- An Agent receives a prevalidation permission.
- A Supervisor receives a definitive validation permission.
- A user receives financial consultation permissions.
- A user receives general History access.
- A Partner receives an additional consultation permission.
- A read-only user receives an operational permission.

These are analytical scenarios only.

Do not change real user permissions or application data.

Explain which restrictions remain applicable and whether
the behavior is already defined in the approved strategy.

## 10. SEGREGATION OF RESPONSIBILITIES

Review existing controls concerning separation of duties.

Determine whether the current implementation and approved
plan address situations where one user can:

- Create and submit an Activity.
- Prevalidate their own submission.
- Definitively validate their own prevalidation.
- Submit and authorize the same financial request.
- Modify their own permissions.
- Grant themselves additional administrative privileges.
- Remove the last effective administrator.
- Modify the permissions of a more privileged administrator.

Identify:

- Existing mandatory business restrictions.
- Existing authorization safeguards.
- Restrictions explicitly requested by the Ministry.
- Behavior currently permitted.
- Unresolved governance decisions.

Do not introduce new segregation-of-duty rules during
this investigation.

Report recommendations separately from verified requirements.

## 11. CURRENT KEYCLOAK INTEGRATION

Inspect the actual existing and planned Keycloak integration.

Determine whether SIGRE currently consumes, or is planned
to consume:

- Identity claims.
- Realm roles.
- Client roles.
- Composite roles.
- Group membership.
- Application-specific attributes.
- Permission or scope claims.
- Keycloak Authorization Services.
- Other Ministry-specific identity information.

Identify the exact relevant claim names and mappings using
sanitized examples.

Determine:

- Which roles are received from Keycloak.
- How they map to SIGRE roles.
- Whether mappings are configurable.
- Whether role assignments are persisted locally.
- Whether role assignments are refreshed at login.
- Whether role assignments are synchronized independently.
- Whether local individual exceptions remain applicable.
- Which system is authoritative when information differs.
- How role removal and permission revocation are handled.
- How long changes can take to affect active users.

Distinguish the current implementation from proposed behavior.

Identify dependencies on configuration or actions that
must be performed by the Ministry's DSI.

Do not assume SIGRE has administrative access to Keycloak.

Do not attempt to modify or probe the Ministry's live
infrastructure.

Use available documentation, source code, approved sanitized
configuration, and existing fixtures.

## 12. RECONSTRUCT THE ESTABLISHED RESPONSIBILITY MODEL

Based on previous decisions and repository evidence,
document the responsibility model already selected.

Produce a matrix covering:

- Identity creation.
- Authentication.
- Professional account lifecycle.
- SIGRE account provisioning.
- Application access authorization.
- Role creation.
- Role assignment.
- Role permission configuration.
- Individual permission grants.
- Individual permission denials.
- Permission inheritance.
- Effective permission calculation.
- Project and Partner data restrictions.
- Business workflow enforcement.
- Permission revocation.
- Administrative audit history.

For each responsibility, indicate:

- Current owner.
- Planned owner.
- Source of authority.
- Relevant implementation.
- Existing synchronization mechanism, if any.
- Remaining decisions.

Identify whether each responsibility belongs to:

- Keycloak.
- SIGRE.
- The Ministry's DSI through an administrative process.
- A combination of explicitly separated responsibilities.
- An unresolved decision.

Identify potential conflicts where the same information
can be modified independently in more than one system.

## 13. ASSESS KEYCLOAK INTEGRATION OPTIONS

After documenting the established strategy, assess whether
the Ministry could manage SIGRE role and permission assignment
directly through its Keycloak environment.

Answer the following questions explicitly:

1. Can the Ministry currently assign SIGRE roles from Keycloak?

2. Can the Ministry currently assign individual SIGRE
   permissions from Keycloak?

3. Can Keycloak represent the approved target three-state permission
   model, including explicit individual denial?

4. Which capabilities are available through the Ministry's
   existing configuration?

5. Which capabilities require additional Keycloak configuration?

6. Which capabilities require SIGRE application changes?

7. Which capabilities would require changes to the established
   implementation plan?

8. Can the Ministry manage permissions locally in SIGRE while
   continuing to use its existing SSO?

9. Can different account categories use different authorization
   sources without creating inconsistent permission behavior?

10. What happens when a user's Keycloak role changes while
    local exceptions already exist?

Evaluate the viable architectural options supported by the
actual context.

For each viable option, assess:

- Compatibility with the Ministry's infrastructure.
- Compatibility with established requirements.
- Compatibility with completed development.
- Ability to preserve individual Allow and Deny semantics.
- Administrative autonomy for the DSI.
- Data consistency.
- Permission revocation.
- Operational complexity.
- Maintenance implications.
- Required configuration changes.
- Required SIGRE development.
- Risks of conflicting sources of authority.
- Impact on Partner and non-SSO accounts.

Compare the options objectively.

Preserve the approved authority split as the comparison baseline. An option
that changes ownership must be explicitly marked as requiring a new decision,
not treated as already authorized. Do not assume a technical mechanism in advance.

Keep your independent recommendations separate from the
previously approved strategy.

## 14. ADMINISTRATION INTERFACE REQUIREMENTS

We intend to provide an administration interface inside SIGRE
for managing roles and permissions where appropriate.

Do not design the interface yet.

First determine which administrative operations are actually
supported by the existing architecture or approved plan.

Investigate:

- Role listing.
- Role creation.
- Role editing.
- Role duplication.
- Role deactivation or deletion.
- Permission configuration by role.
- User role assignment.
- Individual permission exceptions.
- Effective permission consultation.
- Identification of inherited versus explicit permissions.
- Resetting individual exceptions.
- Identifying users affected by a role modification.
- Permission change history.
- Management of externally assigned roles.

For each operation, indicate:

- Whether it is currently supported.
- Whether an API endpoint exists.
- Whether it is included in the established plan.
- Whether Keycloak ownership introduces restrictions.
- Whether the future interface should allow modification
  or provide read-only consultation.
- Whether additional business clarification is necessary.

The purpose is to establish the functional boundaries of
the future administration screens.

Do not produce HTML, mockups, or frontend implementation.

## 15. CROSS-APPLICATION IMPACT

Assess the implications of modular authorization throughout
the existing application.

Review at least:

- Sidebar navigation.
- Dashboard visibility and aggregates.
- Personal pending responsibilities.
- Projects and Partners.
- PTA management.
- Activity creation and assignment.
- Physical realization.
- Financial requests.
- Prevalidation and definitive validation.
- Corrections and resubmissions.
- Reversement.
- Administrative closure.
- Notifications and recipients.
- Email notifications and recipients.
- Activity-level History.
- General History.
- CSV exports.
- Document access.
- Internal and Partner versions of summary documents.
- User and role administration.

Identify where authorization still depends directly on
specific role names or identifiers.

Classify remaining role checks as:

- Legitimate business-role restriction.
- Data ownership or organizational restriction.
- Presentation preference.
- Authorization logic that should use modular permissions.
- Ambiguous behavior requiring clarification.

Do not assume every role-based condition should automatically
be replaced with a permission check.

Identify any existing inconsistency between frontend visibility,
backend enforcement, notification recipients, and data access.

## 16. ADMINISTRATIVE TRACEABILITY

Inspect existing audit support for:

- Role creation and modification.
- Role assignment changes.
- Permission grants.
- Permission denials.
- Removal of individual exceptions.
- Changes to individual permissions.
- Role deactivation.
- Externally synchronized authorization changes.

Identify whether it is possible to establish:

- Who performed the modification.
- Which user or role was affected.
- When the change occurred.
- Previous configuration.
- New configuration.
- Effective impact.
- Origin of the change, when available.

Distinguish business administration history from authentication
and technical security logs.

Preserve established SIGRE audit and retention policies.

Do not introduce new logging or retention requirements
during this investigation.

## 17. EXISTING IMPLEMENTATION PLAN ASSESSMENT

Review the implementation plan already established before
I paused development.

Provide its original structure and intended implementation
sequence.

For each phase or significant planned change, indicate:

- Objective.
- Approved requirement.
- Current implementation status.
- Relevant files or modules.
- Dependencies.
- Remaining work.
- Existing test coverage.
- Known risks.
- Unresolved decisions.

Classify each item as:

- Completed and verified.
- Completed but unverified.
- Partially implemented.
- Planned and not started.
- Blocked by an external dependency.
- Awaiting product-owner clarification.
- Potentially inconsistent with an approved requirement.

Identify work already completed in the current working tree,
including uncommitted changes where relevant.

Do not alter or discard existing work.

Explain precisely what would happen if implementation resumed
under the current plan.

Do not replace the plan during this task.

## 18. INDEPENDENT CRITICAL REVIEW

Once the existing strategy has been reconstructed, assess it
critically.

Identify:

- Strengths of the established strategy.
- Missing requirements.
- Architectural inconsistencies.
- Business-rule ambiguities.
- Compatibility concerns with Ministry SSO.
- Potential authorization inconsistencies.
- Implementation complexity that may be unnecessary.
- Areas where existing functionality can be reused.
- Decisions that require additional evidence.
- Decisions that remain sound and should be preserved.

Do not criticize the existing strategy merely because another
architecture is technically possible.

Evaluate alternatives against consistent criteria.

Do not reopen approved decisions without a concrete reason.

For each significant concern, provide:

- Verified evidence.
- Business or technical impact.
- Recommended response.
- Alternative options where relevant.
- Whether a decision is needed before implementation resumes.

Prioritize findings as:

- Blocking.
- High.
- Medium.
- Low.

Clearly distinguish confirmed issues from hypothetical risks.

## 19. EXPLICIT QUESTIONS FOR THE AUDIT TO ANSWER

The final report must provide direct answers to the following
questions wherever repository evidence permits.

Q1. What exact role and permission strategy have we already
approved?

Q2. What does the Ministry expect Keycloak to manage?

Q3. What information does Keycloak actually transmit to SIGRE?

Q4. Which system is currently authoritative for role assignment?

Q5. Which system is currently authoritative for permissions?

Q6. Can the Ministry administer all desired permissions
through Keycloak using its existing configuration?

Q7. Can SIGRE provide its own role and permission administration
interface while preserving the existing SSO strategy?

Q8. How does the current implementation enforce the approved one-role-per-person
rule, and what is specified if Keycloak supplies multiple business-role keys?
Do not treat multiple SIGRE roles as an unresolved product preference.

Q9. Can existing built-in roles be modified, duplicated,
disabled, or deleted?

Q10. Can the DSI create fully operational custom roles?

Q11. How are individual Allow, Deny, and inherited permissions
resolved?

Q12. What happens to individual exceptions when a user's
role changes?

Q13. How is data-access scope established independently
of action permissions?

Q14. Which workflow restrictions remain mandatory regardless
of assigned permissions?

Q15. How are conflicting responsibilities handled?

Q16. Who is authorized to administer roles and permissions?

Q17. How is accidental loss of administrative access prevented?

Q18. How quickly do permission changes affect active sessions?

Q19. Which historical role behaviors are currently preserved, and what evidence
or remaining checks would demonstrate preservation through the planned modular
permission evolution? Do not assume that evolution has already occurred.

Q20. What remains to be implemented before the feature is
ready for functional and visual validation?

For each answer, give current behavior, approved target, evidence IDs and
confidence (high, medium or low, with a short reason). Explain partial answers
and distinguish missing runtime evidence from an unresolved product decision.

If sources do not establish an answer, label the gap precisely: unavailable
evidence, not implemented, unspecified technical mechanism or unresolved business
choice. Group remaining questions by owner (product owner, DSI or implementer).
Ask the user only when an unresolved choice prevents a faithful report; otherwise
record it for the independent reviewer. Do not restart the SSO interview.

Do not ask me to answer questions already resolved by previous
discussions, approved documentation, or existing implementation.

## 20. REQUIRED DELIVERABLE

Produce one self-contained Markdown report intended for
independent architectural and functional review.

Suggested filename:

`docs/SIGRE_ROLES_PERMISSIONS_KEYCLOAK_AUDIT.md`

Follow repository documentation conventions.

The report must contain:

1. Executive summary.

2. Business requirements and Ministry expectations.

3. Previously approved decisions and their rationale.

4. Previous clarification questions and answers.

5. Existing authentication architecture.

6. Ministry Keycloak configuration and integration requirements.

7. Current roles and permissions architecture.

8. Permission catalogue and role-permission matrix.

9. Individual permission resolution truth table.

10. Data-access scope and mandatory business restrictions.

11. Current and planned responsibility matrix between
    Keycloak and SIGRE.

12. Existing administrative capabilities and APIs.

13. Status of the previously established implementation plan.

14. Cross-application impact.

15. Keycloak integration options and objective comparison.

16. Independent critical assessment.

17. Explicit answers to the audit questions.

18. Remaining risks and unresolved decisions.

19. Recommendations before implementation resumes.

20. References to relevant documentation, repository files,
    functions, endpoints, and tests.

Include concise Mermaid diagrams where useful for:

- Current authentication flow.
- Planned authentication flow.
- Permission resolution.
- Responsibility boundaries between Keycloak and SIGRE.

Use readable tables for matrices and comparisons.

For each significant finding, distinguish:

- CONFIRMED: supported directly by repository or Ministry evidence.
- APPROVED: explicitly validated in previous discussions.
- PLANNED: documented but not yet implemented.
- INFERRED: reasonable interpretation requiring confirmation.
- UNRESOLVED: insufficient available evidence.
- RECOMMENDATION: proposed by Codex during this review.

Never present a recommendation as an existing approved decision.

The report must be readable independently of the original Codex conversation
and repository. End with an evidence appendix containing the necessary sanitized
source extracts, rule summaries, data/API contracts and test evidence. File
references alone are insufficient. Include a coverage table for all 21 sections
of this prompt, explicitly marking absent, unavailable or out-of-scope evidence.

Do not rely on statements such as "as previously discussed"
without restating the actual decision.

Do not include credentials, confidential tokens, private keys,
personal data, or sensitive infrastructure details.

## 21. FINAL SUMMARY AND STOP CONDITION

After producing the report, provide a concise summary of:

- The established strategy.
- What has already been implemented.
- What Keycloak currently manages.
- What SIGRE currently manages.
- What the Ministry can configure independently.
- The most important findings.
- Any blocking inconsistencies.
- The remaining decisions that genuinely require my input.
- The location of the audit report.

Do not resume implementation.

Do not update or replace the existing implementation plan.

Do not modify application code, configuration, API contracts,
database schemas, or tests.

Only the dedicated audit report may be created or updated.

Wait for the independent strategy review and explicit approval
before proceeding.
