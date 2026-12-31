# SIGRE — Roles, permissions and Keycloak integration audit

> Historical snapshot: this audit records the revisions and decisions inspected on
> 28 December 2026. Later decisions, including SSO ownership and Partner access,
> are governed by [business rules](business-rules.md) and the
> [client-meeting plan](client-meeting-plan.md). Preserve the evidence below as
> historical analysis, not the current implementation contract.

**Independent-review dossier · 28 December 2026 · Investigation and documentation only**

This document contains the requirements, source observations, evidence extracts and
limitations needed for a reviewer who has no repository, conversation or Ministry
document access. File references are provenance, not prerequisites for reading it.
It records the existing strategy; it does not replace the implementation plan.

## 1. Executive assessment

SIGRE currently lets an administrator admit a standard account to the application
and assign one of three existing business roles. It does **not** yet let the
administrator define custom roles or individual action permissions. A waiting
account can sign in without a role but cannot see business data. These are useful,
reviewed foundations, not completion of configurable authorization. [E01–E05]

The approved strategy is coherent: one role per person, individual **Use role
setting / Allow / Deny** exceptions, separate application admission, protected
administration/read-only categories, and server-enforced business restrictions.
Keycloak is to own SSO identities and rights; SIGRE Admins own standard-account
rights. SIGRE must enforce record scope and approval safeguards for both. The
client wants Keycloak permission management if technically supported; the detailed
permission transport and policy representation are not established. [E01, E02]

There is no functioning Keycloak integration on the inspected `main` branch.
Historical `preprod` contains an OIDC scaffold, but its factory does not install a
production identity resolver. Its old role contract rejects an admitted user with
no business role and does not support the new read-only profiles. Eight confirmed
Keycloak role keys are requirements, not evidence of a working connection. [E06]

The main conclusions are:

1. Preserve the approved authority split and existing lifecycle/audit safeguards.
2. Finish action authorization, role administration, exceptions and scoped
   GS/Observateur/PTF reads before claiming Phase 4 complete.
3. Reconcile the two branches' schema and identity assumptions before importing
   SSO code. Adding the confirmed role names alone is insufficient.
4. Resolve permission freshness, unpublished-document provenance and exception
   lifecycle semantics before the corresponding implementation is enabled.
5. Review the present email policy: withdrawal of application admission does not
   appear in business-email recipient selection. This is a confirmed source gap,
   not a runtime reproduction or a proven violation of an explicit mail rule.

No current unauthorized-access exploit was established. This review is neither a
penetration test nor production acceptance. Unfinished approved work is classified
as remaining work, not falsely presented as a delivered feature that regressed.

### Snapshot, method and confidence

| Item                       | Audit boundary                                                                                                                                                      |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Current branch             | `main`                                                                                                                                                              |
| Inspected current revision | `a894f65ee46efdd64f44e327c1d328d4621f23a0`                                                                                                                          |
| Latest application change  | `cfb1977c`, guarded existing-role assignment; followed by audit-prompt-only commit `a894f65e`                                                                       |
| Historical SSO branch      | Local `preprod` at `566957b293c9c661787f5d64bdae3e3152e0dff0`, inspected through `git show`; no checkout, merge or fetch                                            |
| Initial working tree       | Only unrelated untracked `docs/dashboard-implementation-plan.md`; not reviewed or changed                                                                           |
| Primary Ministry source    | Local `ressources/guide-sso-keycloak.pdf`, version 1.0, text extracted and inspected; original signed contract and live deployment configuration were not inspected |
| Runtime verification       | None during this audit; earlier logs and test source were inspected and are explicitly historical                                                                   |
| External research          | Official public Keycloak documentation only; no Ministry service, Vault, database or mail-provider request                                                          |
| Changes made               | This report only; no code, tests, configuration, plan, schema, migration or commit                                                                                  |

**Confidence:** high for the inspected source and explicit decisions; medium for
historical test-to-candidate attribution because logs are not self-contained
signed artifact manifests; low/unavailable for live Ministry claims, policy
configuration and operational revocation timing.

Labels used below are independent dimensions: **APPROVED** describes a requirement;
**CONFIRMED** describes observed evidence; **PLANNED** describes unimplemented work;
**INFERRED** describes analysis; **UNRESOLVED** identifies a precise evidence or
decision gap; **RECOMMENDATION** is new advice, not an accepted requirement.

## 2. Domain, requirements and decisions already settled

MJL is the Ministry of Justice and Legislation. DSI is its information-systems
team. SIGRE manages the hierarchy **Partner → Project → annual PTA → Activity →
Task → Subtask**. A PTA is the annual activity plan. An Activity contains planned
work, supporting documents, physical progress and financial requests. Money is
recorded as exact integer XOF; SIGRE records administrative financial facts rather
than performing bank transfers. A Supervisor performs the first review and a
Validator the final review. Approved evidence is preserved rather than overwritten.
PTF means technical and financial partner; GS means **Garde des Sceaux**, the
Minister of Justice. [E01]

For example, a grant cannot let a person approve their own submitted or subsequently
edited Activity content, skip first review or access another Partner's records.
There is an explicit planning-review exception: a Supervisor or Validator who
created only the Activity brief may still perform their normal review. Creating
that brief is distinguished from later content editing or submission; financial
approval restrictions are unchanged. An action permission, the records visible to
someone, and the current workflow conditions are separate questions. [E09]

### Recovered clarification decisions

The following are direct decisions visible in the supplied conversation and
recorded in current requirements. Dates not individually available are not invented.
Older proposals are superseded where indicated. [E01, E02]

| Clarification                                  | Latest approved answer and effect                                                                                                                                                                                                                        |
| ---------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Connect SSO now or prepare admission?          | Prepare admission now; finish Phase 4 before SSO integration/testing.                                                                                                                                                                                    |
| Configure roles later or deliver controls now? | Deliver role-management and individual-exception screens in this delivery.                                                                                                                                                                               |
| Who manages users and rights?                  | DSI/Keycloak for SSO accounts; SIGRE Admins for standard accounts. Local controls must not override SSO rights.                                                                                                                                          |
| Keycloak permission management?                | Desired if possible. Establish the connection and enforcement; DSI configures details later. No specific permission-claim/policy mechanism has been approved.                                                                                            |
| Who receives local administration authority?   | Every current Admin.                                                                                                                                                                                                                                     |
| Multiple business roles?                       | One role per person, plus individual exceptions.                                                                                                                                                                                                         |
| Individual exception semantics?                | Use role setting removes the exception; Allow grants the action within protected boundaries; Deny overrides a role grant.                                                                                                                                |
| GS label and visibility?                       | Garde des Sceaux; submitted business records/documents/history plus users/accounts and account administration history. No unsubmitted drafts, mutations or business notifications/emails; authentication mail may remain. Downloads/exports are allowed. |
| Admin boundaries?                              | Administration only; no business editing or approval, even through grants.                                                                                                                                                                               |
| Observateur scope?                             | Submitted business records/documents/history; no unsubmitted drafts, accounts or administration history. No business notifications/emails. Configurable within read-only limits.                                                                         |
| PTF scope?                                     | Only its linked Partner's approved records; definitive finance after closure, sanitized projections. Unlinked accounts receive no business data. Configurable within read-only and partner-scope limits.                                                 |
| PTF document sharing?                          | All current documents on the Partner's approved activities; no explicit-sharing prerequisite for now. Withdrawn/unsubmitted-draft material stays excluded.                                                                                               |
| PTF linkage and interface?                     | Admin links one Partner through the existing shared modal style, including for SSO users. No new PTF portal/page/business action. Role/exception screens remain required.                                                                                |
| Earlier “hide Partner” instruction?            | The original blanket disablement was implemented in Phase 3. Later PTF decisions authorize a scoped replacement, not a revival of sharing controls.                                                                                                      |
| No role but admitted?                          | Shared waiting page and logout, without business data.                                                                                                                                                                                                   |
| Upload ceiling?                                | All attachments: 30 MiB (31,457,280 bytes) per file, delivered in Phase 3.                                                                                                                                                                               |
| SSO role names?                                | Eight exact keys confirmed by the client; do not ask for them again.                                                                                                                                                                                     |

### Selected architecture, rationale and alternatives

The selected application architecture remains a modular monolith: React/Vite,
Router/Query, FastAPI, SQLAlchemy and PostgreSQL. Routes authorize requests; use
cases own transactions and atomic audit; the browser displays server decisions
but is not the security boundary. This is a repository engineering decision, not
an externally demonstrated Ministry acceptance. [E03]

The role/permission strategy separates admission, action rights and resource rules
because a person may be admitted while awaiting a role, and a configurable action
must not erase assignment or approval restrictions. One role plus exceptions
provides customization without role-union ambiguity. Protected categories preserve
Admin's administrative purpose and oversight/partner read-only access. Keeping one
authority per account source avoids local grants undoing DSI decisions. These
rationales are supported by the decision sequence; no record of a formal weighted
architecture-option selection was found. Do not invent one.

Explicitly rejected or superseded choices include multiple roles per person,
local override of SSO rights, immediate SSO hookup, default business-role assignment
to waiting users, unconditional Partner enablement, renewed sharing controls, and
new PTF-specific pages. Role cloning, deletion and deactivation were audit questions,
not approved requirements. Technical storage for custom roles and exceptions has
not yet been selected in an implemented contract. [E01, E02]

## 3. What the Ministry guide actually requires

The original available guide is **Guide et Protocole d’Intégration des SSO Keycloak
sur les Applications**, version 1.0. The following is a sanitized substantive
summary of the inspected source, not a description of live configuration. Section
numbers are used because its table-of-contents pagination differs from some body
footers. Hostnames, realm values, Vault locations, contacts and personal names are
intentionally omitted. [E07]

| Guide section | Requirement or information                                                                                                                                                                                        | Consequence for SIGRE                                                                                                                                                                                                                           |
| ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| §§1–2         | Centralized identity through Keycloak using OpenID Connect (OIDC). Federation and global logout are described capabilities.                                                                                       | Professional sign-in belongs to Ministry identity infrastructure; neither federation internals nor actual global logout is proven by the guide.                                                                                                 |
| §3.1          | DSI creates the client using the supplied application identity, redirect URLs, client type and required roles.                                                                                                    | DSI owns provider configuration; SIGRE does not acquire Keycloak administrator privileges.                                                                                                                                                      |
| §§3.2, 3.4    | Browser OIDC clients are public, use code flow with PKCE S256, and never expose a client secret.                                                                                                                  | Do not embed confidential credentials in React.                                                                                                                                                                                                 |
| §3.5          | Backend OIDC clients are confidential; secrets stay on the server.                                                                                                                                                | Historical SIGRE performs the provider exchange in the backend and gives React its own session cookie. Its acceptance as this client arrangement remains a DSI integration check, not grounds to silently rewrite it as a browser token client. |
| §§3.3–3.3.2   | Vendor supplies role codes and labels; DSI creates and explicitly assigns them. A separate base application role is compulsory even when other roles exist. Absence requires a clear dedicated unauthorized page. | `sigre` must gate entry. Waiting without a business role and denial without admission are different outcomes.                                                                                                                                   |
| §3.3.3        | Optional organizational roles can identify an entity/jurisdiction.                                                                                                                                                | No evidence maps those roles to SIGRE Partner ownership. The approved local PTF link remains authoritative for that scope.                                                                                                                      |
| §4            | HTTPS, restricted CORS, security headers/CSP, rate controls, short-lived access tokens (5–15 minutes), refresh and secure token storage; silent SSO check is specified.                                           | Historical session refresh is not evidence of all checklist requirements or live logout/revocation compliance.                                                                                                                                  |
| §§5–7         | Separate environments, checklist, DSI audit and final authorization before production.                                                                                                                            | Recorded discovery or automated tests cannot substitute for client acceptance.                                                                                                                                                                  |

The guide gives naming examples, not SIGRE's final keys. It does not establish
that action policies, individual denials, group claims or Authorization Services
are configured for SIGRE. It describes the Keycloak version generically as the
latest stable version; the installed version was not verified.

`docs/sso-keycloak.md` records a distinct preproduction realm/client and historical
successful OIDC discovery. Those values differ from the generic guide examples;
there is no basis to substitute one environment for the other. The recorded HTTP
200/discovery evidence supports reachable metadata at that historical time, not
client authentication, trusted email, correct role claims or a successful login.

## 4. Authentication: current, historical and target flows

### Current standard login on main

```mermaid
flowchart LR
  A[Admin invitation] --> B[Single-use activation proof and password]
  B --> C[Password verification]
  C --> D[Email OTP]
  D --> E[Server session and current-account checks]
  E --> F{Application admission?}
  F -- No --> G[Refuse access]
  F -- Yes --> H{Business role?}
  H -- No --> I[Shared waiting page and logout]
  H -- Yes --> J[Role and resource checks on every business request]
```

The invitation binds the intended identity, role and security version. Activation
or password reset does not log someone in. Password plus email OTP creates the
application session; current account state/admission and session proof are checked
when it is used. A no-role session is valid only for the restricted waiting
experience; business-principal resolution rejects it. [E04, E05]

Invitations last seven days; OTP lasts ten minutes with five attempts and bounded
resends/lockouts. Session idle and absolute limits are both 24 hours, and background
refresh does not extend idle time. Credential, role and lifecycle changes invalidate
sessions/OTP authority. Standard users retain independent local recovery. The
bootstrap Admin is protected from application recovery/reissue; subsequently
invited Admins can recover passwords, but all Admin accounts are protected against
local role change/deactivation. These are the documented/current controller rules,
not a new runtime test of all paths. [E01, E04]

### Historical preprod SSO scaffold and approved future flow

```mermaid
flowchart LR
  A[Professional sign-in] --> B[Backend starts OIDC code flow with PKCE]
  B --> C[Keycloak authenticates]
  C --> D[Backend verifies provider response]
  D --> E[Claims adapter: currently absent in normal preprod factory]
  E --> F[Resolve issuer plus subject; no automatic email linking]
  F --> G{sigre admission?}
  G -- No --> H[Dedicated no-access fallback required]
  G -- Yes --> I{Exactly one business role?}
  I -- None --> J[Waiting page required by new plan]
  I -- One --> K[Apply source-owned action rights and SIGRE record rules]
  I -- Multiple --> L[Reject ambiguity; never union rights]
```

This diagram describes the **approved future boundary**, not a running route.
Historical preprod has start/callback, server-side token exchange, provisioning,
refresh and logout code, but no installed verified-claims resolver. Its old mapper
requires one mapped old role; admission-only is refused. It must be reconciled
before this diagram becomes actual behavior. [E06]

| Scenario                                         | Current main                                                          | Historical preprod / target distinction                                                                                                                                               |
| ------------------------------------------------ | --------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Authenticated professional without local account | No SSO endpoint; no automatic provision                               | With a resolver, scaffold provisions an authorized SSO identity at callback. Future admission-only provisioning must permit a null business role.                                     |
| Standard account without Keycloak account        | Local login remains independent                                       | Approved to remain independent of provider existence/outage.                                                                                                                          |
| Same email already belongs to another account    | Email uniqueness applies                                              | Scaffold refuses conflict; no automatic linking, conversion or merging.                                                                                                               |
| SSO email changes                                | No SSO synchronization                                                | Binding remains issuer plus subject; scaffold updates email if uniqueness permits and changes version. Conflict is refused.                                                           |
| Professional account disabled or role removed    | No integration to observe it                                          | Scaffold reevaluates at provider renewal; no immediate event feed established. Real timing is unverified.                                                                             |
| Application admission withdrawn                  | Current local checks refuse entry/session use even with retained role | Future SSO adapter must consume `sigre` loss. Current old mapper refuses missing base role.                                                                                           |
| Provider unavailable                             | Standard login unaffected                                             | Historical start unavailable or renewal fails closed; a still-valid provider-backed session does not contact provider on every request. No fallback converting it to a local account. |
| Logout                                           | Local session revoked                                                 | Historical scaffold also removes provider-session material and can return provider logout URL; no proof of immediate all-device/backchannel logout.                                   |
| Partner sign-in                                  | Explicitly disabled centrally                                         | Future PTF consultation must replace this denial with scope checks; no new portal is authorized.                                                                                      |

Historical identity is keyed by **issuer + subject**, with a unique binding to one
SIGRE account, not by mutable email. Provider tokens stay server-side; React uses
SIGRE cookies. Pending authorization state is one-use and time-bounded. These are
implementation observations, not assertions that the client's identity assurance,
MFA flow or real claims have been accepted. [E06]

## 5. Current roles, action checks and data contracts

### What is stored and what is absent

`auth_user` has one nullable string role constrained to five fixed values, a boolean
`application_access`, and `identity_source` limited to `standard` or `keycloak`.
The identity-source marker prepares ownership protection; it does not implement
SSO. Active non-pending accounts still require a password hash. Partner accounts
must already have a non-null Partner link; all other roles prohibit that link.
Both constraints require reconciliation for passwordless SSO and admitted but
unlinked PTF accounts. [E04]

No custom-role definition model, role-to-action grant table, individual exception
store, effective-permission resolver or administration API was found in the
inspected application. Searches for permission/role-definition symbols, models,
route contracts and frontend capabilities agreed. This is bounded source evidence,
not a claim about an external service or generated code. [E08]

`allowed_actions` values such as `prevalidate`, `approve` and `return` are existing
resource/workflow action projections. They are not an editable permission catalogue.
Likewise, frontend capabilities `accounts`, `business`, `notifications`, `audit`,
`catalog` and `ptaManagement` are static navigation labels, not stored grants.
Consequently there is no implemented modular permission ID inventory, unused-grant
inventory or grant-dependency graph to list. All current action families below
still lack configurable action grants. No hypothetical IDs are introduced here.

### Current built-in role matrix

“Yes” always includes resource visibility, assignment, state, version and authorship
conditions. Supervisor means `AGENT_VERIFICATEUR`. PTF/Partner is disabled at the
entry gate, so dormant downstream permissions are not current access. [E04, E08–E10]

| Action family                                   | Admin                           | Agent de saisie                                  | Supervisor                 | Final validator                 | Partner/PTF |
| ----------------------------------------------- | ------------------------------- | ------------------------------------------------ | -------------------------- | ------------------------------- | ----------- |
| Standard accounts, invitations, admission       | Yes, protected targets excluded | No                                               | No                         | No                              | Disabled    |
| Ordinary business consultation                  | No ordinary business API access | Yes                                              | Yes                        | Yes                             | Disabled    |
| Activity creation                               | No                              | Full initial planning                            | Brief with assigned Agents | Brief with assigned Agents      | Disabled    |
| Edit/submit work, realization, initiate finance | No                              | Yes, assigned Agent; Reversement exception below | No                         | No                              | Disabled    |
| PTA creation/edit; Agent assignment             | No                              | No                                               | Yes                        | Yes                             | Disabled    |
| First review / return                           | No                              | No                                               | Yes, eligible reviewer     | No                              | Disabled    |
| Final review / return                           | No                              | No                                               | No                         | Yes, distinct eligible reviewer | Disabled    |
| Partner/Project business administration         | No                              | No                                               | No                         | Yes                             | Disabled    |
| Task-category creation                          | No                              | Yes                                              | No                         | Yes                             | Disabled    |
| Upload activity evidence                        | No                              | Yes with assignment/state limits                 | Yes                        | Yes                             | Disabled    |
| Withdraw activity evidence                      | No                              | Own file, conditions apply                       | No                         | Any file, conditions apply      | Disabled    |
| Share/unshare evidence                          | No                              | No                                               | No                         | Explicitly refused              | Disabled    |
| Global History and export                       | Broad meaningful audit          | No                                               | No                         | Restricted business events      | Disabled    |
| Activity History, internal reports              | No ordinary business API access | Yes                                              | Yes                        | Yes                             | Disabled    |

For Reversement, an account that still has the Agent role can also act after
closure when its assignment was active at closure and ended exactly at the
Activity's closure timestamp. This preserves specific request, declaration and
supporting-document rights without restoring general editing or reopening the
Activity. Other eligibility checks still apply. [E09]

GS and Observateur have no implemented role values, routes or read projections.
Historical role identifiers still control routes, eligibility, database constraints,
UI navigation and recipients. They also occur in historical evidence where they
must not be retrospectively reinterpreted after a role changes.

### Approved target scopes and protected boundaries

| Category             | Protected ceiling and visibility                                                                                                                    | Administration source                                                        |
| -------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| Admin                | Accounts/administration; no business editing or approval                                                                                            | SIGRE for standard users, Keycloak for SSO role/admission                    |
| GS                   | Submitted business records/docs/history, accounts and admin history; no unsubmitted drafts or mutations; no business notifications/emails           | Same source split; protected ceiling always enforced                         |
| Observateur          | Submitted business records/docs/history; no accounts/admin history/drafts/mutations; no business notifications/emails                               | Configurable only within read-only ceiling                                   |
| PTF                  | One linked Partner's approved facts and current documents; definitive financial facts after closure; no unsubmitted/withdrawn material or mutations | SSO rights remain Keycloak-owned; Partner resource link is SIGRE Admin-owned |
| Other business roles | Customizable actions; resource and mandatory workflow restrictions remain                                                                           | SIGRE for standard accounts; DSI-managed source for SSO                      |

Custom roles must preserve historical defaults except for explicitly approved
changes. Because the modular evolution has not happened, this report cannot certify
that it preserved all historical behavior. Its tests and matrix establish a baseline
for that future comparison, not a completed migration.

## 6. Individual exceptions and effective permission resolution

There is **no actual implemented three-state resolver**. Current authorization is:
valid active admitted session → accepted fixed role → record visibility and
workflow checks. There are no exception rows to cache, remove, migrate or display.
The following truth table describes the **APPROVED target**, not executable code.
[E01, E04, E08]

| Role setting                               | Individual setting                | Target action result before mandatory gates                                                                             |
| ------------------------------------------ | --------------------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| Allows                                     | Use role setting                  | Allow                                                                                                                   |
| Allows                                     | Deny                              | Deny                                                                                                                    |
| Does not grant                             | Use role setting                  | Deny                                                                                                                    |
| Does not grant                             | Allow                             | Allow                                                                                                                   |
| Either                                     | Exception removed                 | Revert to current role setting                                                                                          |
| Role changed, existing Allow/Deny retained | Explicit exception                | Would remain Allow/Deny under the stated override rule; retention across role changes itself is not settled             |
| Role grant changed, no exception           | Inherit                           | Follow the new role setting                                                                                             |
| Role grant changed, exception exists       | Allow/Deny                        | Override still governs that action, subject to the protected ceiling                                                    |
| Multiple SIGRE roles                       | Not applicable                    | Prohibited by approved model                                                                                            |
| Several distinct external business roles   | Not merged                        | Historical mapper rejects multiple mapped roles; exact future error presentation remains to implement                   |
| Unknown/new action                         | No established implemented policy | Recommend deny until catalogued/granted; this default and migration behavior must be recorded in the technical contract |

A grant never overrides missing admission, an incompatible protected category,
Partner ownership, assignment, workflow stage, frozen contributor exclusions or
immutable evidence. For SSO, local exceptions must not supplement or override
Keycloak rights. There is no current cache invalidation mechanism for modular rights
because modular rights do not exist. Local role/admission changes already revoke
session authority through version/proof checks. [E04, E05]

```mermaid
flowchart TD
  A[Current identity and admission] --> B[Select account's authoritative rights source]
  B --> C[Enforce protected category ceiling]
  C --> D[Resolve action: explicit Deny, explicit Allow, otherwise role setting]
  D --> E[Check record scope and assignment]
  E --> F[Check workflow, contributors, distinct reviewers and version]
  F --> G[Allow operation and audit mutation atomically]
```

The diagram is a **recommended implementation ordering** that explains the approved
invariants; it is not a newly selected engine or schema. Each failed gate refuses
the operation. Read visibility must apply to queries and exports, not merely to
buttons after the data has already reached the browser.

Specific analytical scenarios:

- **Agent given prevalidation:** currently impossible as an individual grant.
  Target customization may allow it, but never on work they contributed to or
  outside the required workflow stage. Assignment/eligibility rules must be
  expressed without assuming only the old Supervisor label can review.
- **Supervisor given final validation:** currently impossible. Under the target,
  they still cannot finally approve their own first-stage decision or contribution.
- **Financial consultation or general History grant:** currently fixed by role.
  Target grants must choose the appropriate sanitized event/financial projection;
  a page grant must not expose administrative facts accidentally.
- **PTF extra consultation:** may only add permitted read capabilities within its
  linked Partner, approved-state and document restrictions.
- **GS/Observateur/PTF operational grant or Admin business approval:** prohibited
  regardless of an attempted exception.

## 7. Record scope, workflow safeguards and migration hazards

### Rules that must survive customization

Initial drafts are visible only to the creator/currently assigned Agents. Existing
internal amendment visibility is broader: an approved activity remains consultable
while being amended. New GS/Observateur/PTF views must exclude the unpublished
amendment content and its documents while keeping approved facts available. The
existing initial-draft predicate alone does not meet that future requirement.
Activity documents are tied to the Activity, without a revision/publication field
sufficient to identify unpublished-amendment provenance. The plan already records
this missing distinction. [E09, E10]

An Agent must be assigned to edit/submit/execute an Activity. Today the helper
checks assignment **only when the actor's role equals Agent**. Simply allowing a
custom role into these endpoints would skip that branch. This is a future widening
hazard, not an observed current bypass: callers currently restrict those mutations
to Agent. [E09]

Reversement is a deliberate exception to requiring a current assignment: the
server recognizes the Agent responsible at Activity closure. A required Reversement
does not block closure; its declaration and optional supporting document may follow
both Activity and Project closure. The approved request/review chain and exact
amount rules still apply. A permission refactor must retain this historical
responsibility check, not replace it with a universal current-assignment or
open-Activity condition. [E01, E09]

The dormant Partner reader checks Project ownership and approved Activity facts.
Its document helper additionally requires explicit `partner_shared`, which the
latest PTF requirement removes. Remove that prerequisite only in the future PTF
implementation; keep ownership, parent visibility, withdrawal and unpublished
content gates, and retain old sharing history. Share/unshare mutations remain
explicitly refused. [E10]

### Separation of responsibilities

| Situation                                    | Current/approved safeguard                                                          | Remaining boundary                                                                                          |
| -------------------------------------------- | ----------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| Create and submit the same Activity          | Allowed for an assigned Agent; submission is not approval                           | No new prohibition should be invented                                                                       |
| Prevalidate own contribution                 | Content-edit/submission exclusions forbid it; reviewer-created brief alone does not | Grants must not bypass exclusion records                                                                    |
| Finally approve own first-stage review       | Distinct reviewer enforced                                                          | Preserve historical reviewer identity even after role changes                                               |
| Submit and authorize financial request       | Submitter/contributor exclusions, including frozen execution/correction authors     | Apply to new permissions, not only current role names                                                       |
| Modify own role/admission                    | Current Admin mutation forbids self-target                                          | Equivalent self-escalation protection for future role definitions/exceptions needs explicit design          |
| Remove/demote last local Admin               | Current API forbids all Admin role changes/deactivation/admission mutation          | No generic last-admin algorithm exists; future editable role definitions must not undermine this protection |
| Change more privileged Admin                 | No Admin target role change is allowed                                              | Future hierarchy is not specified; do not invent a super-admin tier                                         |
| Approve a financial amount then edit history | Approved facts and evidence remain immutable; corrections use traceable workflows   | No permission grant can authorize direct overwrite                                                          |

A Supervisor/Validator's brief creation is recorded separately from business-content
contribution and does not disqualify normal planning review. Later content editing
or submission excludes that person from reviewing the lineage, even after a role
change. This exception does not relax financial-review exclusions or permit both
review stages on the same revision. [E01, E09]

The audit does not introduce a rule that no person may ever possess both review
permissions. It preserves the approved prohibition on approving one's own work or
both stages of the same case. Whether overlapping grants are prevented at assignment
time or merely constrained at use time is a separate administration-design detail.

## 8. Existing administration interface and API boundaries

Current account UI is `frontend/src/pages/Access/AccessView.jsx`, using the shared
BusinessModal, submit-time field errors, current account version and shared success
toasts. The no-role screen uses `FallbackState`. The UI hides controls for protected
and externally owned targets; the server repeats the restrictions. [E05, E11]

| Implemented API                                            | Meaning and constraints                                                                                                  |
| ---------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| `GET /api/v1/access/users`                                 | Admin account list; not a role-definition list                                                                           |
| `GET /api/v1/access/invitations`                           | Admin invitation list                                                                                                    |
| `POST /api/v1/access/invitations`                          | Invite standard account, optionally without a business role; additional Admin invitation supported                       |
| `POST /api/v1/access/invitations/{id}/resend` or `/revoke` | Versioned pending-invitation lifecycle                                                                                   |
| `PATCH /api/v1/access/users/{id}`                          | Either `{expected_version, role}` or `{expected_version, deactivate: true}`; role accepts only the three business values |
| `PATCH /api/v1/access/users/{id}/application-access`       | `{expected_version, application_access}`; preserves role and account activity state                                      |

Mutations require the expected Origin and session-bound CSRF header. Lifecycle
updates use shared transaction serialization, current Admin authorization, target
locking, version checks and atomic audit. They reject self/Admin/Keycloak targets;
role change also rejects Partner and current Activity assignments. Eligibility
requires the verified database environment. A role change revokes previous session
authority; a stale edit returns conflict rather than overwriting newer state.
[E05]

| Administrative operation                      | Current API/UI                      | Approved plan / clarification boundary                                        |
| --------------------------------------------- | ----------------------------------- | ----------------------------------------------------------------------------- |
| List users; assign existing role              | Implemented with restrictions above | Preserve source ownership and safety during customization                     |
| List/create/edit business role definitions    | Absent                              | Required; protected categories must remain bounded                            |
| Duplicate/deactivate/delete role definition   | Absent                              | Not expressly approved; determine necessity/lifecycle semantics before adding |
| Configure role's action permissions           | Absent                              | Required for eligible local roles                                             |
| Allow/Deny/Use role setting per user          | Absent                              | Required for standard accounts; no local SSO override                         |
| Calculate/display effective right and origin  | Absent                              | Useful for understandable exception UI; exact display/API not selected        |
| Reset an individual exception                 | Absent                              | Required by Use role setting; bulk reset not separately specified             |
| Preview users affected by role change         | Absent                              | Audit recommendation, not an approved separate feature                        |
| Permission/role-definition change history     | Absent                              | Audit must accompany new mutations; exact projection not implemented          |
| Change externally assigned SSO rights locally | Absent/protected                    | Prohibited; future display may be read-only                                   |
| Link PTF to Partner                           | Absent                              | Required Admin shared modal; also applicable to SSO PTF scope                 |

No mockups, HTML, new API contracts or administration workflows were produced by
this audit. Displaying effective-right origins and affected users should not become
unrequested scope merely because the prompt asked whether they exist.

## 9. Keycloak mapping and responsibility model

### Confirmed keys, not observed runtime claims

| Key                          | Approved mapping                                       |
| ---------------------------- | ------------------------------------------------------ |
| `sigre`                      | Mandatory application admission; not a business role   |
| `sigre_admin`                | Admin / `ADMIN_PLATEFORME`                             |
| `sigre_agent_saisie`         | Agent de saisie / `AGENT_SAISIE`                       |
| `sigre_agent_verificateur`   | Supervisor and prevalidator / `AGENT_VERIFICATEUR`     |
| `sigre_validateur_definitif` | Final validator / `VALIDATEUR_DEFINITIF`               |
| `sigre_obs`                  | Observateur, protected read-only category              |
| `sigre_gs`                   | Garde des Sceaux, protected read-only category         |
| `sigre_ptf`                  | Partner-scoped PTF, historical `PARTENAIRE` identifier |

Client confirmation establishes intended mapping and reported enablement. It does
not establish realm versus client role placement, claim contents, trust in email,
permission policy delivery or the ability to sign into this revision. [E01, E02]

Historical `map_verified_identity` receives already verified normalized `iss`,
`sub` and a top-level `roles` list, plus a supplied base role and mapping. It does
not itself extract raw Keycloak claim structures. Its mapped role set contains
only Admin and the three older business roles. Multiple external names mapping to
the same old internal role collapse into a set; multiple distinct mapped roles
are refused. It also rejects role names containing `partner` or `partenaire`.
It must be changed deliberately for entry-only/new-category cases. [E06]

A sanitized **normalized input example**, not an observed token or installed adapter:

```json
{
  "iss": "https://identity.example.invalid/realms/example",
  "sub": "example-stable-subject",
  "roles": ["sigre", "sigre_agent_saisie"]
}
```

Main consumes no provider claims. Historical code has no production resolver;
real realm/client roles, group membership, composite expansion, attributes, scopes,
permissions and Authorization Services are therefore **not verified as consumed**.
No organizational-role-to-Partner mapping or periodic directory synchronization
was found. The one-role rule and named keys are settled; missing raw claim evidence
is an integration input, not another product interview.

### Current and planned authority matrix

| Responsibility                            | Current main                               | Approved future owner / synchronization                                                        | Evidence or gap                                                        |
| ----------------------------------------- | ------------------------------------------ | ---------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------- |
| Standard identity/invitation/password/OTP | SIGRE Admin and local authentication       | SIGRE                                                                                          | E04–E05                                                                |
| Professional identity and lifecycle       | No main integration                        | DSI in Keycloak                                                                                | E01/E07; live administration not audited                               |
| SSO account provisioning                  | Absent                                     | SIGRE creates local representation from verified provider identity                             | Historical issuer/subject scaffold E06; adapter pending                |
| Admission                                 | Local boolean, standard-account mutation   | SIGRE for standard; `sigre` from Keycloak for SSO                                              | Synchronization not installed                                          |
| Business-role assignment                  | Fixed local role, guarded Admin mutation   | SIGRE for standard; Keycloak for SSO                                                           | Local SSO overrides forbidden                                          |
| Role creation and action catalog          | No dynamic model                           | Local business-role controls required; DSI creates provider role codes from supplied catalogue | Cross-system custom-role identity/catalogue contract still unspecified |
| Role permission configuration             | Hardcoded application checks               | SIGRE for local accounts; Keycloak preferred for SSO policies                                  | Provider policy mechanism not proven                                   |
| Individual grants/denials/inheritance     | Absent                                     | Local exception UI for standard; source-owned SSO resolution                                   | No dual-authority union; retention semantics pending                   |
| Effective permission evaluation           | Fixed-role use-case checks                 | SIGRE enforces source-owned result plus protected/business gates                               | Shared action semantics required; no selected generic engine           |
| Partner link, project/record restrictions | Local business data; Partner disabled      | SIGRE, including SSO PTF linkage                                                               | Link grants no admission or role                                       |
| Workflow and immutable evidence           | SIGRE                                      | SIGRE always                                                                                   | E09–E10                                                                |
| Local revocation                          | Version/proof and current admission checks | SIGRE                                                                                          | No modular permission-version contract yet                             |
| SSO revocation                            | Absent                                     | DSI change, reflected through verified integration                                             | Historical refresh boundary; actual latency unverified                 |
| Administration audit                      | Local role/admission/lifecycle events      | SIGRE logs applied changes; DSI retains provider-side actor evidence                           | Provider actor attribution/import mechanism not established            |

The main unresolved architecture seam is **how a custom role definition and its
individual denials become an authoritative SSO action result**. Eight fixed role
keys solve neither arbitrary future role identifiers nor policy transport. This
requires a technical contract with DSI, not abandonment of the approved ownership
split or duplicate editable rights stores.

## 10. Keycloak options assessed against the existing strategy

Official public documentation inspected on the audit date identifies itself as
Keycloak **26.8.4**. This is not evidence of the Ministry's installed version.
Keycloak supports role/user policies, scope permissions and positive/negative
policy logic; decision strategy affects how results combine. Negative logic inverts
a policy result and is not, by itself, SIGRE's three-state exception model. A
properly composed policy can express grant-or-role together with no explicit deny,
but that composition must be demonstrated. Authorization Services and application
consumption must be configured. [Official Authorization Services guide](https://www.keycloak.org/docs/latest/authorization_services/)

Role/group/composite mappings add inherited roles. Protocol mappers control emitted
claims; defaults place realm roles under `realm_access.roles` and client roles
under `resource_access.<client>.roles`. This does not prove the Ministry emits
those defaults. A union of positive role assignments alone does not encode
subtracting one inherited action for one user. [Official Server Administration guide](https://www.keycloak.org/docs/latest/server_admin/)

The following is **architectural analysis/recommendation**, not a claim that any
option is installed. All options retain SIGRE resource/workflow enforcement and
standard-account local administration.

| Option                                                                              | Authority and Allow/Deny semantics                                                                                                             | Required changes/dependencies                                                                                                                     | Tradeoff and compatibility                                                                                                                                                                      |
| ----------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A. Keycloak-owned policies; SIGRE consumes effective action decisions               | Matches SSO ownership. Must prove inherited grant/explicit Allow/explicit Deny semantics, protected ceilings and rights freshness.             | DSI policy configuration, defined catalogue and an application decision/claim adapter; actual provider support evidence.                          | Best alignment if supported; provider configuration and synchronization/testing burden. No evidence currently active.                                                                           |
| B. Keycloak-owned explicit grant/deny representation transmitted in verified claims | Could preserve ownership with an agreed representation; SIGRE resolves precedence. This is a proposed contract, not default Keycloak behavior. | DSI-controlled attributes/mappers/policies as appropriate, unambiguous role/exception contract, validation and refresh/version handling in SIGRE. | Potentially narrower integration than a policy-decision service, but custom schema drift and token freshness need ownership. Must prove feasibility rather than promise a configuration recipe. |
| C. Only existing positive role keys, with fixed SIGRE defaults                      | Can connect the known role identities but does not deliver per-user inherited denial or dynamic roles.                                         | Existing mapper reconciliation plus defaults; still all current SSO prerequisites.                                                                | Simpler provisional connection, incomplete for approved detailed permission management. Must not be called feature completion.                                                                  |
| D. Keycloak authenticates; local SIGRE admins edit SSO grants                       | Technically conceivable but changes the selected authority model.                                                                              | New explicit product/DSI approval and governance; dual-authority conflicts if mixed with Keycloak policies.                                       | Not currently authorized. Do not choose it to bypass missing provider policy support.                                                                                                           |

In all cases, local roles/exceptions can coexist for **standard accounts** without
conflicting with SSO if the source is explicit and immutable through ordinary
administration, rights are never unioned across sources, and both sources share
one action meaning and the same protected record rules. This is an inference from
the approved contract, not an implementation already present.

### Direct answers to the ten integration-option questions

1. **Can DSI assign SIGRE roles in Keycloak?** Client says the eight keys are
   enabled; guide assigns creation/assignment to DSI. Actual claims are unverified.
2. **Can it assign individual SIGRE permissions today?** Not demonstrated by the
   available client evidence, and main has no consuming mechanism.
3. **Can Keycloak represent three states?** General policy tools can support a
   designed equivalent; no ready, verified SIGRE three-state configuration exists.
4. **What is already configured?** Role keys reported enabled; historical client
   metadata/discovery documented. Full effective-rights configuration unavailable.
5. **What needs provider configuration?** Whatever policy/claim mechanism is
   selected and verified, including explicit denial and the catalogue contract.
6. **What needs SIGRE changes?** Modular authorization plus reconciled OIDC
   adapter, migrations, scopes, freshness and administration restrictions.
7. **What changes the approved plan?** A local override of SSO rights, a new portal
   or changed authority/role multiplicity would require new approval. Completing
   its existing integration contract does not itself change those decisions.
8. **Can DSI manage locally while using SSO?** Local standard accounts yes; local
   modification of SSO rights is outside the current approved ownership model.
9. **Can account categories have different authorities?** Yes as a design, with
   explicit source separation and common enforcement. It is not fully implemented.
10. **Keycloak role changes while local exceptions exist?** Such exceptions must
    not apply to SSO accounts. Standard-account exception retention after a role
    change is separately unresolved; no current exception data exists.

These answers derive from E01/E02/E06/E07 and the official capability evidence;
they do not require new questions about already supplied SSO role names.

## 11. Cross-application authorization inventory

This inventories real seams, not invented modular permission identifiers. Route
families are current source entrypoints; detailed record conditions remain in the
use cases. No “permission defined but unused” finding can be made where there is
no modular catalogue. [E08–E12]

| Area                                                        | Current source/API/UI seam                                                         | Role-check classification and future impact                                                                                                                        |
| ----------------------------------------------------------- | ---------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Sidebar/routes                                              | `frontend/src/helpers/userRoles.js`, `App/router.jsx`                              | Static presentation/access gates; derive visible capabilities from effective rights, retain waiting-state gate.                                                    |
| Dashboard and pending work                                  | `backend/app/planning/dashboard.py`                                                | Role selects stage and pending responsibilities; grants must align queues with actual decision eligibility and visible records.                                    |
| Partner/Project catalogues                                  | `webapi/partners.py`, `webapi/projects.py`; `/api/v1/partners`, `/api/v1/projects` | Mutation allowlists become action checks; ownership relations remain data restrictions.                                                                            |
| PTA and planning                                            | `planning/core/service.py`, Planning pages                                         | PTA creation/edit and role-based briefs are action/workflow distinctions; immutable Project/year and resource checks stay.                                         |
| Activities, Tasks/Subtasks                                  | Activity controllers and `core/service.py`                                         | Planning/edit/submit require actions plus responsibility; Task hierarchy does not create a separate approval workflow.                                             |
| Assignments/reviewer settings                               | Account eligibility, Project supervisors, Activity assignments                     | Responsibility must follow eligible rights, not just old role strings; retaining an assignee during rights withdrawal needs deliberate treatment.                  |
| Realization and closure                                     | `planning/operations`, ExecutionDetail                                             | Assigned execution and closure conditions remain mandatory; Reversement does not block closure and closure-time Agents retain its specific follow-up rights.       |
| Funding, disbursement, virement, reversement, zero spending | `planning/finance/*`, financial-requests UI                                        | Action rights must align all request types/stages; exact money and frozen exclusions remain separate. No bank-transfer permission is implied.                      |
| Corrections/resubmissions                                   | Revision and financial reviewer eligibility                                        | Authorship and prior decisions remain evidence, not mutable role-derived facts.                                                                                    |
| Activity documents                                          | `/api/v1/activities/{activity_id}/documents`, `controllers/activity_documents.py`  | Upload/withdraw action checks plus parent visibility/ownership. Protected readers need unpublished-document provenance.                                            |
| Partner documents/projections                               | `partner_portal/visibility.py`                                                     | Preserve Partner ownership and approved projection; remove obsolete sharing prerequisite only as planned.                                                          |
| Activity History                                            | `query/audit_history.py`, Activity history route                                   | Business roles today; content filtering must exclude unpublished drafts for new readers.                                                                           |
| Global History                                              | `/api/v1/audit-events`, `audit/presentation.py`                                    | Admin/Validator scope differs; GS includes administration, Observateur excludes it. Validator grouping is presentation preference, not authority.                  |
| Reports/exports/Fiche                                       | `controllers/annual_pta_export.py`, `planning/reports`, `partner_portal`           | Reauthorize records and projection during export; internal PDF/Excel and sanitized Partner outputs are distinct. No page-only permission can authorize all output. |
| In-app notifications                                        | `planning/notifications/*`                                                         | Recipients currently role/state-based; future action eligibility and GS/Observateur suppression must be shared with actual workflow.                               |
| Business emails                                             | `tasks/reviewer_summaries.py`, notification delivery                               | Role/designation/state rules; admission currently absent. Preserve chosen recipients/frequency while changing eligibility.                                         |
| Accounts/roles/permissions                                  | `/api/v1/access`, AccessView                                                       | Admin target/source protection is legitimate; custom catalogue and exceptions are absent.                                                                          |

A fixed-role condition is not automatically wrong. Historical reviewer identity,
protected Admin/reader categories, ownership and presentation grouping can legitimately
remain category-dependent. Mutable business action eligibility is the part that
must become configurable. The risk is partial conversion: a button might allow an
action that the server denies, or an email/dashboard queue might advertise work
that the effective permissions forbid. No such new configurable workflow exists
yet to certify end-to-end alignment.

## 12. Administrative traceability

Current role assignment and admission/lifecycle changes are audited in the same
transaction as the mutation. The audit records actor, target, time and meaningful
old/new fields. Initial assignment explicitly records `before_role: null`; a
no-op does not create a fictitious role change. History presentation turns the
stored values into readable role changes. [E05, E13]

| Event                              | Current evidence                                         | Planned gap                                                                               |
| ---------------------------------- | -------------------------------------------------------- | ----------------------------------------------------------------------------------------- |
| Existing-role assignment/admission | Atomic local audit with target/versioned lifecycle       | Preserve through customization                                                            |
| Role creation/definition edit      | No such operation                                        | Actor, definition change and impact evidence need implementation                          |
| Grant/Deny/remove exception        | No operation or audit vocabulary                         | Must accompany new exception mutations                                                    |
| Role disable/delete                | Unsupported, not approved as a specific feature          | No invented retention/deletion workflow                                                   |
| PTF organization linkage           | No Admin operation yet                                   | Atomic scope-change audit required by plan                                                |
| External role synchronization      | Historical scaffold updates role/email/version and audit | Main absent; provider actor vs local synchronization actor attribution is not established |

Application business history is distinct from routine authentication and bounded
technical security logs. Protected document/export evidence remains internal.
Provider/region, retention, operator access and production logging acceptance are
external decisions already documented; this audit creates no new retention policy.
The existing local audit cannot identify the Keycloak administrator who made a
provider-side change unless that evidence is supplied through a defined mechanism.

## 13. Existing plan and implementation pause point

The governing plan is `docs/client-meeting-plan.md`, created 24 December and
consolidated/updated 28 December 2026, inspected at the current commit. It has five
phases, numbered **0–4**, followed by a separate later SSO integration lot. The
consolidation combined former phases 3/4 into current 3 and former 5a/5b/5c/6 into
current 4; it reduced delivery boundaries, not requirements. [E02]

| Phase/checkpoint                                      | Status and actual evidence                                                               | Dependencies/remaining work                                                                                    |
| ----------------------------------------------------- | ---------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------- |
| 0: decisions, SSO documentation, `.local/` ignore     | Completed in recorded history; SSO handoff now includes confirmed keys                   | No connection implied                                                                                          |
| 1: responsive navigation/tables/badges                | Completed/reviewed with Phase 0–2 commit `d1fa4efd`; historical browser evidence in plan | This audit did not rerun visual checks                                                                         |
| 2: Project/PTA selectors and financial-dialog content | Completed/reviewed in `d1fa4efd`                                                         | Not a permission feature                                                                                       |
| 3: 30 MiB attachments, external Partner disablement   | Completed/reviewed `f936eb3b`; migration `0060_attachment_limit`                         | Partner disablement is current behavior, later superseded as target only                                       |
| 4a: separate admission/waiting state                  | Implemented/reviewed `da6e27c9`, migration `0061_application_access`                     | SSO admission synchronization later                                                                            |
| 4 intermediate: assign existing business role         | Implemented/reviewed `cfb1977c`                                                          | Not custom-role definitions; focused verification below                                                        |
| 4: action catalogue/custom roles                      | Planned, not implemented                                                                 | Canonical action/role identity, migration/defaults, all server/UI/recipient seams                              |
| 4: individual exceptions                              | Planned, not implemented                                                                 | Role catalogue, resolver, source boundary, role-change lifecycle and session/cache behavior                    |
| 4: GS/Observateur/PTF and Admin Partner linkage       | Planned, not implemented                                                                 | Protected ceilings, record/document provenance, unlinked PTF representation, shared UI and audit               |
| Later SSO reconciliation/testing                      | Deferred; historical scaffold exists separately                                          | Reconcile migrations/source fields/claims, confirmed role mapping, provider policy contract, DSI test evidence |

If implementation resumes under this plan, it should continue from the existing
admission and role-assignment seams into action-based enforcement and the required
local administration UI; then exceptions and protected consultation/Partner
linkage; then final verification and independent review. Only after Phase 4 comes
SSO integration/testing. Each step includes storage, backend and interface, not a
backend-only declaration of completion. This is a description of the existing
sequence, **not authorization to resume or a replacement plan**.

No uncommitted application change was present at audit start. The status guide
still calls role reassignment “current worktree,” but Git shows it committed in
`cfb1977c`; that wording is stale, not missing implementation. No original
alternative-selection log beyond the conversation/current plan was found.

## 14. Historical verification evidence and limits

All results below are **earlier checks inspected during the audit**, not new test
runs. December 28 role-checkpoint logs describe a worktree based on `da6e27c9`, later
committed as `cfb1977c`. The latter also includes a formatting-only JSX correction
made by the commit hook; no behavioral change was recorded between the last browser
run and that commit. Current `a894f65e` adds only the prompt. The logs do not embed
a full source hash, so attribution relies on plan/Git/conversation together.
[E14]

Commands use backend's `.venv/bin/pytest -q`, frontend's npm commands, and a disposable
PostgreSQL database supplied through `TEST_DATABASE_URL`. No shared or production
database was involved in the recorded focused runs.

| Historical command/scope                                                                                                                                                                                                    | Observed result                                                                          | What it establishes / limitation                                                                                                                 |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| `pytest -q tests/auth/test_application_access.py` at admission checkpoint                                                                                                                                                   | 6 passed, 20.78 s, recorded in plan                                                      | Admission, waiting, withdrawal/restoration, protected sources, migration checks for that earlier candidate; not later modular permissions        |
| `pytest -q tests/auth/test_lifecycle.py::test_role_change_and_deactivation_revoke_contexts tests/auth/test_lifecycle.py::test_each_role_exclusive_and_nonadmin_denied tests/webapi/account_administration/test_contract.py` | 10 passed, 22.55 s; log inspected                                                        | Existing-role/session and endpoint-contract checks                                                                                               |
| Admission + concurrent writes + contract + planning/review race group                                                                                                                                                       | 21 passed, 1 failed, 111.50 s; log inspected                                             | Earlier broad group was **not green**; review-race fixture failed                                                                                |
| `pytest -q tests/planning/test_planning.py::test_v16_role_change_and_review_are_serial_in_both_orders tests/auth/test_lifecycle.py::test_late_otp_delivery_never_restores_authority`                                        | 5 passed, 20.20 s; log inspected                                                         | Focused corrected race and late-OTP paths, not a full rerun of the earlier group                                                                 |
| Two parameter cases of `test_admin_assigns_waiting_account_without_changing_admission`                                                                                                                                      | 2 passed in run that still had 1 unrelated-to-those-cases fixture failure; log inspected | Exact role-history change, admission kept/withdrawn, session invalidation, Keycloak-target refusal                                               |
| `npm run test:unit -- src/pages/Access/access.test.jsx`                                                                                                                                                                     | 22 passed, 14.32 s; log inspected                                                        | Account modal behavior including stale version and waiting-account choice                                                                        |
| `MJL_PLAYWRIGHT_PORT=4187 npx playwright test e2e/auth/application-access.spec.js`                                                                                                                                          | 3 passed, 4.0 s; log inspected                                                           | Waiting/logout, admission change, mobile role assignment against the then-built frontend; browser fixtures, not live Ministry/backend acceptance |
| `npm run build`                                                                                                                                                                                                             | Successful; size warning retained                                                        | Buildability, not authorization correctness                                                                                                      |
| `mypy app`                                                                                                                                                                                                                  | 82 errors in 20 files, 208 checked; log inspected                                        | Global type-check remains failed. Prior work reports no new normalized diagnostics; audit did not independently rerun that comparison            |
| Commit-hook ESLint/Prettier                                                                                                                                                                                                 | Passed after formatting correction, recorded in prior task                               | Formatting/lint only                                                                                                                             |
| Historical preprod SSO journey tests                                                                                                                                                                                        | Source inspected; synthetic resolver injection observed                                  | Scaffold tests cannot prove actual Ministry claims, email trust or login; no independent full-run result asserted here                           |

The failed review fixture was corrected to use an independent application lifespan
and a planned end date covered by its PTA fixture. No business protection was
relaxed. The earlier role-history test first failed because null old role was
omitted; correction added that specific audit value and an exact displayed-change
assertion. These observations support the focused fixes, not a claim that every
authentication/planning test now passes.

No tests exist for a fully delivered custom-role/exception implementation because
that implementation is absent. Future verification must include positive and
negative action decisions, protected categories, two-Partner isolation, drafts and
documents, notifications, role/permission revocation, concurrent administration,
immutable approvals and real DSI integration cases. Those are plan closure criteria,
not tests executed in this audit.

## 15. Findings, priorities and recommended responses

“Blocking” below means a gate for the named delivery, not an instruction to stop
all documentation or safe local development. Recommendations do not change approved
rules. Source-derived risks are explicitly distinguished from runtime findings.

| ID / priority                                                            | Evidence and impact                                                                                                                                                                         | Smallest response; verification / decision owner                                                                                                                                                                                                                                        |
| ------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| F01 — Blocking Phase 4 completion; confirmed unfinished scope            | E04/E08: fixed roles and no action/exception store/API. Assignment UI could be mistaken for completed modular rights.                                                                       | Keep incomplete status explicit; implement the existing authorized scope after review approval. Verify server and UI outcomes per action. Not a newly discovered product choice.                                                                                                        |
| F02 — Blocking SSO testing; confirmed scaffold gap                       | E06: factory resolver absent; old mapper requires one old role, omits GS/Obs/PTF and entry-only waiting.                                                                                    | Reconcile adapter against confirmed keys and verified claims after Phase 4. Prove missing admission, entry-only, supported/new roles and ambiguity cases. DSI provides technical evidence; do not ask for keys again.                                                                   |
| F03 — High, integration integrity constraint                             | E04/E06: different migration ancestors; `identity_source` versus `auth_type`; password requirement; Partner link must exist immediately.                                                    | Design one reconciled migration path preserving standard accounts/admission/history, passwordless SSO and zero-data unlinked PTF. Verify on disposable PostgreSQL; no blind cherry-pick.                                                                                                |
| F04 — High, future scope-enforcement hazard                              | E09/E10: assignment check depends on Agent name; internal amendment visibility and activity-wide documents are too broad for new readers.                                                   | Decouple action/resource rules; preserve approved projection and record document provenance before enabling grants/readers. Test direct calls, searches, histories and exports. Not a current bypass demonstration.                                                                     |
| F05 — High, current email-policy gap; source-confirmed, runtime untested | E12: admission withdrawal retains active account/role, and recipient selection/delivery omits admission. An otherwise eligible designated reviewer can still be selected for business mail. | Recommend withholding business mail when admission is absent and rechecking at delivery. Confirm desired policy with product owner; preserve authentication mail and recipient frequency rules. Test withdrawal before selection and before delivery when implementation is authorized. |
| F06 — High, SSO permission mechanism unresolved                          | E01/E02/E06: desired central permissions but only eight keys confirmed; no real per-action/deny transport or custom-role mapping.                                                           | Agree technical catalogue/source contract and prove three-state scenarios with DSI. Do not replace it with local SSO overrides. Blocks claiming full centralized permissions, not current local audit work.                                                                             |
| F07 — Medium, permission lifecycle not specified                         | E01/E02: no settled exception-retention/reset-on-role-change behavior, unknown-action handling or cache freshness contract.                                                                 | Record concise semantics before corresponding code. Product owner: retention behavior; implementer: fail-closed technical defaults and revision strategy within protected rules.                                                                                                        |
| F08 — Medium, Ministry presentation/acceptance mismatch                  | E06/E07: historical callback returns `/login?sso=denied`; guide requires a dedicated clear no-entitlement page. Silent SSO/global logout acceptance also unproven.                          | Reuse shared fallback for denied admission, separately from admitted waiting; verify actual renewal/logout behavior with DSI. Do not infer acceptance from code or discovery.                                                                                                           |
| F09 — Medium, current independent notification discrepancy               | E15: status explicitly records deadline reminders mailing all active assigned Agents, while rule requires one eligible recipient.                                                           | Keep recorded as existing separate work; do not silently fold unrelated remediation into this audit. Include when checking future notification eligibility.                                                                                                                             |
| F10 — Low, documentation status wording                                  | E02/E15: role assignment described as worktree work despite `cfb1977c`.                                                                                                                     | Update status in a later authorized documentation change; this audit modifies only its report.                                                                                                                                                                                          |

Strengths worth preserving are the separate admission check, explicit account
source, narrow protected-target mutations, version/concurrency guards, atomic
old/new role audit, reusable shared UI and existing contributor/approval evidence.
There is no source-backed reason to introduce microservices, a generic workflow
engine or two editable authorization authorities. Existing use-case seams should
be reused rather than replacing the application architecture.

The most important review question is not “Can Keycloak have roles?” It is whether
the agreed source-owned action result, record scope and mandatory approval rules
are consistently enforced in reads, writes, reports and message delivery.

## 16. Explicit answers to Q1–Q20

Each answer distinguishes current state from target. High confidence refers to
source/decision evidence, never to an untested deployment.

| Question                                                | Direct answer, current versus target                                                                                                                                                                                                                                        | Evidence / confidence                                               |
| ------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------- |
| Q1: Approved strategy?                                  | Separate admission; one role plus Allow/Deny/inherit; protected Admin/GS/Obs/PTF; local standard rights and Keycloak SSO rights; SIGRE resource/workflow rules. Only admission and existing-role assignment currently delivered.                                            | E01/E02/E04/E05, high                                               |
| Q2: What should Keycloak manage?                        | DSI professional identities, admission, SSO roles and detailed permissions if configured. Local standard accounts remain SIGRE-owned.                                                                                                                                       | E01/E07, high for ownership; provider mechanism unresolved          |
| Q3: What is actually transmitted?                       | No real token payload inspected; main consumes none. Historical mapper expects normalized issuer/subject/roles but factory has no resolver.                                                                                                                                 | E06, high for code; live claims unavailable                         |
| Q4: Current role authority?                             | Main local account role under guarded Admin mutations; identity-source guard prevents local changes to marked SSO targets. Future SSO role authority is Keycloak.                                                                                                           | E04/E05, high                                                       |
| Q5: Current permission authority?                       | Fixed SIGRE code, no configurable catalogue. Target rights source depends on account source, with SIGRE enforcing protected/business rules.                                                                                                                                 | E01/E08, high                                                       |
| Q6: Can Ministry configure all desired permissions now? | Not established. Reported role keys do not prove individual denials or policy delivery, and main cannot consume them yet.                                                                                                                                                   | E02/E06/E07, high for gap; capability in client environment unknown |
| Q7: Local admin UI compatible with SSO?                 | Yes for standard users and local PTF resource linkage; not as a second editor of SSO rights. Required screens remain pending.                                                                                                                                               | E01/E05, high                                                       |
| Q8: One role/multiple external keys?                    | One nullable role column now. Historical mapper rejects multiple distinct mapped roles; approved future behavior must not merge or auto-select roles.                                                                                                                       | E04/E06/E02, high                                                   |
| Q9: Built-in role edit/clone/disable/delete?            | No role-definition API currently. Business-role customization approved; protected ceilings remain. Clone/delete/deactivate lifecycle not expressly settled.                                                                                                                 | E01/E08, high                                                       |
| Q10: Fully functional custom roles?                     | Not now. Planned for local administration; SSO custom-role catalogue/transport additionally needs a DSI contract.                                                                                                                                                           | E01/E02/E08, high                                                   |
| Q11: Allow/Deny/inheritance?                            | Not implemented. Target Deny overrides role, Allow grants within ceiling, inherit removes exception; all record/workflow gates remain.                                                                                                                                      | E01, high                                                           |
| Q12: Exceptions after role change?                      | None exist today. Retain versus clear future exceptions is not explicitly resolved; do not infer it from a truth table.                                                                                                                                                     | E01/E08, high for gap                                               |
| Q13: Independent data scope?                            | Assignment, creator visibility, approved projections and Partner ownership are current mechanisms. Target action grants must not broaden them implicitly.                                                                                                                   | E09/E10, high                                                       |
| Q14: Mandatory workflow restrictions?                   | No self-validation subject to the explicit reviewer-created-brief planning exception; distinct stages/reviewers; exact XOF; immutable approvals; assignment, state, version and protected-category rules.                                                                   | E01/E09, high                                                       |
| Q15: Conflicting responsibilities?                      | Contributor and prior-reviewer exclusions constrain use. Broad permission-overlap prevention at assignment time is not established.                                                                                                                                         | E09, high for current use-time checks                               |
| Q16: Who administers rights?                            | Current Admins manage eligible standard accounts. Target extends to local roles/exceptions; DSI manages SSO rights, Admin links PTF scope.                                                                                                                                  | E01/E05, high                                                       |
| Q17: Accidental loss of admin access?                   | Current APIs prohibit self and Admin target admission/role/deactivation changes. No dynamic-role last-admin safeguard implemented or tested yet.                                                                                                                            | E05, high; future behavior pending                                  |
| Q18: How fast do rights changes affect sessions?        | Local role/admission checked through updated version/current account on subsequent requests. Modular rights have no mechanism yet. Historical SSO refresh checks at provider-validity expiry, not immediate push; live latency unknown.                                     | E04/E06, high for source, low for live timing                       |
| Q19: Historical behavior preserved?                     | Existing fixed-role baseline remains; protected reassignment verified in focused historical checks. No modular migration has occurred, so preservation through it cannot be certified. Approved PTF changes intentionally differ.                                           | E08/E14, high for scope; full regression unverified                 |
| Q20: What remains before functional/visual validation?  | Action catalogue/role models/APIs/UI, exceptions, protected-reader projections, Partner link, document provenance, all affected enforcement/notification/export paths, migration and focused integrated tests/review. SSO then needs reconciled adapter and real DSI cases. | E02/E04/E06/E09/E10, high                                           |

## 17. Remaining decisions and review handoff

No question prevents this report from being complete as an evidence dossier.
Do not reopen SSO role names, one-role policy, required local management screens,
GS/Observateur visibility or PTF sharing decisions: those are settled.

| Owner                                        | Remaining point                                                                                                                        | When it matters                                                                    |
| -------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- |
| Product owner                                | Retain or clear individual exceptions when a standard user's role changes?                                                             | Before exception/role-change behavior is implemented                               |
| Product owner                                | Should withdrawing admission stop business email as recommended?                                                                       | Before declaring revocation behavior complete across delivery channels             |
| Product owner, only if adding those features | Role cloning/deactivation/deletion semantics and impact preview scope                                                                  | Before expanding beyond required create/edit/assign controls                       |
| DSI/integration implementer                  | Verified role/permission claim locations, email trust, installed version and actual policy support; not new role values                | Before installing production resolver or claiming centralized detailed permissions |
| DSI/integration implementer                  | Custom-role codes/catalogue synchronization and Allow/Deny representation; effective-right revocation latency                          | Before end-to-end configurable SSO authorization                                   |
| Implementer                                  | One canonical source field and migration graph; protected scopes, document provenance, unknown-action defaults, cache/version strategy | Within authorized design/implementation after independent review                   |
| DSI acceptance                               | Dedicated denied page, silent SSO renewal, logout and actual provider revocation; real test accounts and configured callback           | Later SSO test/acceptance lot                                                      |

Self-affecting administration safeguards are required design work before enabling
role-definition editing, even if optional cloning/deletion features are omitted.
The implementer must preserve protected Admin authority and prevent an edit to a
shared definition from becoming a route around self-target restrictions; any new
governance restriction beyond those approved boundaries needs a product decision.

Recommended review order: confirm the described authority split; assess F03/F04/F06
against a concrete implementation contract; settle F05/F07 without reopening
resolved choices; then authorize the next implementation slice. No changes to the
existing plan or application were made, and no implementation continuation is
implied by this report.

## 18. Evidence appendix: substantive extracts and provenance

All `main` file locators below refer to full revision
`a894f65ee46efdd64f44e327c1d328d4621f23a0`. All `preprod` locators refer to
`566957b293c9c661787f5d64bdae3e3152e0dff0`. Line numbers identify inspected source;
the accompanying content makes the evidence usable without those files.

### E01 — Approved business contract and direct conversation

Source: `docs/business-rules.md:12–93,153–224`, plus user answers reproduced in
section 2. The contract explicitly says one role with individual exceptions;
standard users local, SSO users DSI/Keycloak; read-only GS/Observateur/PTF ceilings;
no drafts for oversight; PTF one-Partner scope and no explicit-sharing prerequisite.
It distinguishes the current fixed-role baseline from planned customization.
The first-assignment checkpoint is documented separately from custom roles.

### E02 — Plan and confirmed keys

Source: `docs/client-meeting-plan.md`, “Phases consolidées,” “Ordre interne et
critères de clôture,” “Clés SSO confirmées,” and final Phase 4 checkpoints;
`docs/sso-keycloak.md:79–244`. The existing sequence is admission → roles/actions →
exceptions → protected consultation/Partner linkage, then later SSO. Keys and
client-reported enablement are reproduced in section 9. No policy transport is
claimed configured; old entry-only rejection is explicitly identified.

### E03 — Engineering and security constraints

Source: `docs/engineering.md:1–84`, `docs/security.md` sections CLIENT-INFRA-01,
CLIENT-INT-01 and “Business audit / security log boundary.” The contract requires
server/resource enforcement and atomic transactional audit; no extra generic engine.
Standard authentication remains independent. Production/provider/retention evidence
is separate from development tests. Security clauses are repository requirements;
this report does not assert legal/regulatory or deployed compliance.

### E04 — Fixed user storage and current admission checks

Source: `backend/app/auth/models.py:33–72`; `controllers/authentication.py:2552–2629`
and login eligibility around 2785. Essential current predicates, abridged without
changing their meaning:

```python
role: Mapped[str | None]  # one nullable scalar, not a many-role relationship
# SQL allowed role values:
# ADMIN_PLATEFORME, AGENT_SAISIE, AGENT_VERIFICATEUR,
# VALIDATEUR_DEFINITIF, PARTENAIRE
# Partner binding: PARTENAIRE requires partner_id; others prohibit it.
# Credential constraint: state = 'pending' OR password_hash IS NOT NULL.

if (not user or user.state != "active" or user.role == "PARTENAIRE"
    or not user.application_access
    or not secrets.compare_digest(context.proof or "", self.user_proof(user))):
    raise AuthError(401, "session_expired")

if user.role is None or (roles is not None and user.role not in roles):
    raise AuthError(403, forbidden)
```

Proof includes user ID/version/state/role/Partner/credential hash. This explains
local role/admission revocation and why a waiting session is not a business
principal. The `identity_source` marker does not remove the password constraint.

### E05 — Account API and atomic existing-role assignment

Source: `webapi/account_administration.py:75–160`;
`serializers/account_administration.py:94–95` and
`serializers/authentication.py:11`; `controllers/account_administration.py:144–253`;
`controllers/authentication.py:380–394`.

```python
BusinessRole = Literal["AGENT_SAISIE", "AGENT_VERIFICATEUR", "VALIDATEUR_DEFINITIF"]
# PATCH accepts RoleChange | Deactivation; role uses BusinessRole.
# Within one transaction and shared lifecycle lock:
actor = require_admin(...)
user = db.get(User, identifier, with_for_update=True)
# Reject nonstandard source, self, Admin; role-change rejects Partner.
# Check active state, verified eligibility, no current assignment, expected_version.
facts["before_role"] = user.role  # explicitly None for first assignment
user.role = body.role
user.version += 1
auth.audit(db, "account_role_change", actor.id, user.id, details=facts)
```

This is an abridged control-flow excerpt, not executable replacement code. Admission
mutation is separate and preserves role. Section 8 reproduces request shapes and
routes, including Origin/CSRF requirements.

### E06 — Historical SSO source and migration divergence

Sources on preprod: `backend/AppMain/asgi.py:115,325`;
`app/controllers/keycloak_login.py:35–334`;
`app/auth/keycloak_contract.py:11–76`, `sso_models.py:11–16`;
`app/webapi/authentication.py:59–106`;
`migrations/versions/0062_account_login_types.py` and `0063_keycloak_sessions.py`.

```python
# Factory does not supply a production resolver:
app.state.auth.sso = KeycloakLogin(app.state.auth, vm_settings.keycloak)
# Constructor:
resolve_identity: Callable[[TokenResult], SSOIdentity] | None = None
# Availability requires resolver plus an accepted redirect URI.
# start() raises 503 sso_unavailable while unavailable.
```

The normalized-claims mapper checks `iss`, nonblank `sub`, string-list `roles`,
required base role and exactly one mapped old role. With no mapped role it raises
`business_role_missing`; with several distinct mapped roles,
`multiple_business_roles`. It maps only four old internal roles. Tests inject a
synthetic resolver (`tests/auth/test_sso_journey.py:59–62`).

Provisioning binds unique issuer/subject and refuses email collisions. Provider
renewal returns without contacting Keycloak until stored provider validity expires;
then refresh/identity resolution updates or rejects the session. The callback
routes errors to `/login?sso=...`. The low-level OIDC module uses established
libraries for standard issuer/audience/time/nonce and continuity validation; this
audit does not analyze or attempt to weaken cryptographic protections.

Main migration `0061_application_access` descends `0060_attachment_limit` and uses
`identity_source`. Historical `0062_account_login_types` descends another branch's
`0061_financial_storage`, introduces `auth_type` and permits passwordless Keycloak
accounts while forbidding Partner. `0063_keycloak_sessions` adds identity/request/
session records. These concrete differences explain why simply copying the later
migration numbers is unsafe.

### E07 — Ministry original guide

Source: `ressources/guide-sso-keycloak.pdf`, v1.0; extracted with
`pdftotext -layout ... -` and inspected without modifying it. Section 3 of this
report embeds the relevant requirements. Especially §3.3.1 requires both denial of
all application features without the base role **and a dedicated explanatory page**.
§§3.3/3.3.2 allocate role creation to DSI after vendor supplies codes/labels.
§4.5 and §6 address token renewal/storage and silent SSO; §7 requires DSI acceptance.
No signed original contract, live user token or provider policy export was inspected.

### E08 — No modular catalogue; static navigation

Sources: current `auth/models.py`, account serializers/routes,
`frontend/src/helpers/userRoles.js:5–31,119–145`; source search for `permission`,
`Permission`, `role_definition`, `RoleDefinition` under backend application and
frontend source. Matches unrelated to authorization included the HTTP
Permissions-Policy header and a font licence; no modular grant store/resolver was
found. Static UI capability values include:

```text
Admin: accounts, audit
Agent: business, notifications
Supervisor: business, notifications, ptaManagement
Validator: business, notifications, audit, catalog, ptaManagement
```

The search is corroborated by the fixed SQL role constraint, restricted RoleChange
schema and absence of role/permission APIs. It is not an exhaustive proof about
external/generated artifacts, which were not assumed to exist.

### E09 — Assignment, visibility and independent reviewer gates

Sources: `backend/app/planning/core/service.py:38,218–277,365–379`;
`planning/finance/reviewer_eligibility.py:18–39`;
`backend/app/controllers/activity_creation.py:244–256`;
`backend/app/controllers/activity_review.py:399–405`;
`backend/app/controllers/activity_reversement.py:65,269`;
`backend/app/controllers/activity_settlements.py:155`;
`backend/app/controllers/activity_documents.py:45–56`.

```python
BUSINESS_ROLES = {"AGENT_SAISIE", "AGENT_VERIFICATEUR", "VALIDATEUR_DEFINITIF"}
# Initial-draft visibility predicate:
# Activity.state != "draft" OR creator_id == actor_id OR current assignment

def require_agent_assignment(db, activity_id, actor):
    if actor.role == "AGENT_SAISIE" and not is_assigned_agent(db, activity_id, actor.id):
        raise AuthError(403, "activity_assignment_required")

# Planning reviewer exclusion checks ActivityContributor.kind == "content".
# Brief creation instead records "supervisor_creation" or "validator_creation".
# First approval: Supervisor + submitted + no excluded content contribution.
# Final approval: Validator + prevalidated + no excluded content contribution
#                + not the first-stage reviewer.
```

The contributor-kind distinction implements the approved planning exception:
creating a reviewer brief alone is not disqualifying; subsequent content editing
or submission is. That exception must not be extended to financial approvals.

The separate Reversement responsibility check is, in abridged form:

```python
# is_closure_agent requires a closed Activity with closed_at set, and an assignment:
# assigned_at <= closed_at AND ended_at == closed_at.
def can_manage_reversement(db, item, role, actor_id, *, lock=False):
    if role != "AGENT_SAISIE":
        return False
    return is_assigned_agent(db, item.id, actor_id) or is_closure_agent(
        db, item, actor_id, lock=lock
    )
```

Reversement requests and declarations use this helper. An unassigned Agent's
supporting-document upload additionally requires `purpose == "reversement"`,
this responsibility check and the required declared Reversement state. These
narrow rights survive closure; they do not reopen ordinary Activity editing.

Financial exclusion construction includes submitter, content contributors and
execution authors. This preserves actual authorship independently of current role.
It also shows why a permission refactor must keep resource/workflow gates.

### E10 — Documents and dormant Partner scope

Sources: `backend/app/partner_portal/visibility.py:60–82`;
`controllers/activity_documents.py:243–246`;
`planning/core/models.py:716–750` (ActivityDocument);
Phase 4 plan's document-provenance warning.

Partner Activity visibility checks approved facts, non-withdrawn state and Project
Partner ownership. The shared document conditions include:

```python
ActivityDocument.activity_id == activity_id
ActivityDocument.partner_shared.is_(True)
# and no matching document withdrawal
```

ActivityDocument stores Activity identity and file evidence, not an explicit
published-revision/draft provenance contract. Thus removing `partner_shared` alone
cannot establish safe exclusion of unpublished-amendment documents. Sharing
mutation currently authorizes a Validator then explicitly returns business-forbidden;
that refusal is deliberate under the latest requirements.

### E11 — Frontend and export/history seams

Sources: `frontend/src/pages/Access/AccessView.jsx` role dialog;
`pages/Access/AccessWaiting.jsx:9–24`; `App/router.jsx:115`;
Planning/Execution pages; `backend/app/query/audit_history.py:29–67`;
`controllers/annual_pta_export.py:36`.

Waiting uses the shared fallback before business pages mount. Account dialog
requires a chosen role, freezes expected version during editing and uses shared
success/error patterns. Global history principal permits Admin/Validator, while
Activity History permits business roles and checks visibility. Annual internal
exports authorize `BUSINESS_ROLES`. Validator-specific history grouping is a
presentation distinction; event visibility is enforced separately.

### E12 — Admission missing from business-email recipient paths

Sources: `backend/app/tasks/reviewer_summaries.py:74–145`;
`planning/notifications/reviewer_summary_items.py:52–190`;
`workflow_notifications.py:86–102,270–300`;
`notification_delivery.py:30–38`.

```python
# Summary recipient selection:
select(User).where(
    User.state == "active",
    User.role.in_(("AGENT_VERIFICATEUR", "VALIDATEUR_DEFINITIF")),
)
# candidate_rows filters designation, role, workflow and contributor exclusions,
# but does not check application_access or resolve an authenticated principal.
# Correction-delivery preparation:
if recipient and recipient.state == "active" and activity and revision:
    context = _mail_context(...)
```

Admission withdrawal leaves state and role intact. An otherwise eligible designated
reviewer can therefore remain a candidate for mail. This conclusion follows from
source paths, not an actual message sent during the audit. The approved admission
rule explicitly covers app access; suppression of outgoing business mail after
withdrawal is recorded as a policy decision/recommendation, not invented approval.

### E13 — Audit presentation

Sources: `backend/app/controllers/authentication.py` audit detail validation;
`auth/models.py` Audit; `audit/vocabulary.py:6,133`;
`audit/presentation.py:71`; role-checkpoint test.

Only `before_role` for `account_role_change` may carry the new null old-role value.
The event's old role and new role are mapped into the visible “Rôle” change.
`test_admin_assigns_waiting_account_without_changing_admission` asserts exactly
`{"field":"Rôle","before":null,"after":"Agent de saisie"}` in returned history.
This supports honest first assignment; no role-definition/exception-change events
exist yet.

### E14 — Recorded verification artifacts

Section 14 embeds the relevant commands/results. Actual local logs inspected:
`phase4-role-first.log`, `phase4-role-guards.log`, `phase4-role-race-final.log`,
`phase4-role-fixes.log`, `phase4-role-ui-verified.log`,
`phase4-role-browser-verified.log`, `phase4-role-build-verified.log`,
`phase4-role-mypy.log` under the temporary log directory. They need not be available
to the outside reader: their meaningful outcomes and limitations are reproduced
above. The admission result is taken from the plan's recorded evidence, not a
fresh run. No broad suite was rerun for this report.

### E15 — Status and known gap

Source: `docs/project-status.md`, “Client meeting and SSO documentation” and
“Known implementation gap.” It explicitly records deadline reminders still mailing
all active assigned Agents rather than one selected eligible Agent. Git history
shows role assignment now committed despite the guide's “current worktree” wording.
These facts are not silently repaired in an audit-only task.

## 19. Prompt coverage and audit closure

| Prompt section          | Coverage here          | Evidence status                                                   |
| ----------------------- | ---------------------- | ----------------------------------------------------------------- |
| 1 Objective             | §§1–2                  | Reconstructed strategy, not replaced                              |
| 2 Previous decisions    | §§2,13, E01/E02        | Conversation and current plan available; no invented alternatives |
| 3 Ministry requirements | §3, E07                | Original guide inspected; live configuration unavailable          |
| 4 Authentication        | §4, E04/E06            | Main versus historical scaffold versus target distinguished       |
| 5 Roles/permissions     | §§5,8, E08             | Fixed-role source confirmed; modular capabilities absent          |
| 6 Exceptions            | §6                     | Target table only; current resolver absent                        |
| 7 Compatibility         | §§5,7,14               | Baseline described; future preservation not certified             |
| 8 Catalogue             | §§5,11                 | No actual modular IDs; action families inventoried instead        |
| 9 Data scope            | §7, E09/E10            | Source and approved exclusions distinguished                      |
| 10 Duties               | §7                     | Existing safeguards and unresolved administration details         |
| 11 Keycloak             | §§4,9, E06             | No live claim consumption demonstrated                            |
| 12 Responsibilities     | §9                     | Current/target authority and synchronization gaps                 |
| 13 Options              | §10                    | Official capability evidence plus explicitly new analysis         |
| 14 Administration       | §8                     | API/UI inventory; no mockups or invented requirements             |
| 15 Application impact   | §11                    | Representative real enforcement/recipient/output seams            |
| 16 Traceability         | §12, E13               | Existing audit versus absent permission events                    |
| 17 Plan assessment      | §§13–14                | Existing sequence, commits, test limitations                      |
| 18 Critical review      | §15                    | Severity, evidence, impact and narrow recommendations             |
| 19 Explicit questions   | §16                    | All Q1–Q20 answered with evidence/confidence                      |
| 20 Standalone report    | This file and appendix | Embedded decisions, contracts, evidence and limitations           |
| 21 Summary/stop         | §§1,17,19              | No implementation, plan edits, live probes or commit              |

Two source-focused independent investigations covered authentication/SSO and
application authorization. Their evidence was consolidated and the main findings
were checked against the actual source and Ministry guide. Two additional independent final reviews completed on 28 December 2026: one
checked factual/specification support against repository sources and the Ministry
guide; one read only this dossier, without consulting the repository or prior
context. Both found no remaining blocker. The standalone review identified an
ambiguous grouping of self-affecting role-edit safeguards with optional features;
section 17 now explicitly makes those safeguards required before role editing.
The source reviewer checked that correction. Neither reviewer ran runtime tests;
the source reviewer did not independently re-fetch the public Keycloak guides.

A subsequent review identified two omitted business exceptions: reviewer-created
briefs do not alone disqualify planning review, and closure-time Agents retain
specific Reversement rights after closure. The matrix, safeguards and E09 evidence
now state both exceptions, including the narrower document-upload conditions.
The same source reviewer rechecked the corrections against the actual controllers
and helpers and found no remaining blocker or regression. These corrections change
the dossier, not the application or approved rules.

Documentation checks passed: Prettier formatting, all 23 full repository-path
references resolved in the current or historical snapshot, all 15 evidence entries,
all 20 explicit questions and all 21 prompt coverage entries, balanced code fences,
and a whitespace diff check. Working-tree inspection confirms this report is the
only new task artifact; the unrelated dashboard plan remains untouched. Runtime suites are intentionally not run:
only this Markdown report is created, and the audit prompt forbids runtime work.
Lessons already recorded about evidence scope, distinct application lifespans and
unfinished UI delivery were considered; no other document is modified.

**Stop condition:** implementation remains paused for independent strategy review
and explicit approval. This report is not deployment, acceptance or permission to
change Keycloak.
