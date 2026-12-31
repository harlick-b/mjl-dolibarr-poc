# Business rules

This is the current product contract. The user's latest explicit instruction
prevails, followed by this guide and the engineering/security requirements for
their subjects. Design controls presentation, not permissions or business rules.
Code and tests show implementation; they do not override approved requirements
or establish user acceptance. Ask about genuine contradictions or missing
business choices; do not invent exception workflows.

## Latest target decision — 2026-12-30

SSO through Keycloak is the sole target connection mode for all users, including
Admins and PTF. This supersedes the standard-account delivery target below;
the branches do not yet implement the complete target. Keycloak owns identity,
authentication, admission and assigned role; SIGRE retains role definitions, detailed permissions,
individual exceptions and partner scope. No implicit local-login fallback or
account conversion is added. The [SSO-only impact plan](client-meeting-plan.md#passage-au-sso-unique--impact-et-plan-30-décembre)
records required changes and branch ownership; planning is not deployment authority.

## Integration scope — 2026-12-30

Main owns the shared product baseline, including configurable roles, detailed
permissions, individual exceptions and protected reader scopes. Preprod's earlier
four-role release and blanket Partner denial describe its bounded implementation;
they do not replace the latest approved product rules below.

Preprod `9988e525` implements the authentication-only slice: VM local password
login, OTP, invitation acceptance and password recovery are disabled, with an
SSO-only login page and safe failure references. Its retained local/staging
standard-login behavior is a compatibility boundary of that slice, not a reversal
of the all-user SSO target. Account administration and role/permission integration
remain separately owned. The shared integration candidate includes login/authentication support; the broader account and role work remains separately owned.

Keycloak owns identity, admission, assigned role and professional lifecycle;
SIGRE owns role definitions, detailed permissions, exceptions, Partner linkage
and business safeguards. An admitted person with no role sees waiting/logout
only. No local grant can restore withdrawn admission. Verified issuer/subject
identify an SSO account; normalized email conflicts must not link or convert
accounts, and SSO accounts cannot acquire a local password. The approved ministry
email-trust decision does not waive verification of the provider's response.

The user confirms no validation operations have occurred and authorizes a one-time
reset of the SIGRE validation database without backup. Other environments and
future operational data must be preserved; reset is not a routine deployment step. See the
[integration plan](main-preprod-integration-plan.md) for migration paths and
[project status](project-status.md) for branch-specific implementation evidence.
Deployment-specific values, configuration and operator procedures stay on preprod.

## Domain and roles

### Client meeting decisions — 2026-12-24

The following approved target changes supersede the affected baseline rules
below. Phases 1–3 are committed, including 30 MiB attachments and disabled external
Partner access. Phase 4 application admission is implemented and reviewed. S1 adds the permission
catalogue, storage and evaluator. S2 extends action enforcement to the business
catalogue, PTA, programming, assignments, reviews and their notifications. S3
extends action enforcement to execution and finance and is independently reviewed;
S4 protects cross-cutting reads and documents. S5 steps 1–2 add role administration, custom-role assignment, individual exceptions
and protected reader provisioning. The integrated S5 step 3 review is complete locally; external acceptance remains separate. S4 and S5 replace the phase 3 blanket Partner disablement with scoped read-only access. The
[meeting plan](client-meeting-plan.md) tracks the phased work.

- Application access is a separate entitlement, provisionally named
  **Accès à SIGRE**. An authenticated person with this entitlement but no role
  sees only a short waiting message through the shared fallback-page component,
  with logout available and no business data. Without application access, a
  retained role or individual grant cannot authorize entry.
- A person has at most one role. The December 28 final strategy supersedes
  Keycloak ownership of detailed SSO permissions: SIGRE owns one shared role
  catalogue, role permissions and individual exceptions for standard **and SSO**
  accounts. Every current Admin manages eligible roles and exceptions. Keycloak
  remains authoritative for SSO identity, authentication, admission, assigned role
  and professional lifecycle; local permissions cannot override those properties.
  Standard accounts remain administered in SIGRE.
- A role has an immutable reference profile and stable unique technical identifier.
  Agent, Supervisor and Validator profiles may receive any existing business
  action, never administrative actions, subject to assignment/authorship/workflow
  safeguards. Profile compatibility is not the historical default grant set.
  Creating from scratch opens the permission editor with all business permissions
  unchecked, without asking for a reference profile. It creates an ordinary internal
  business role; account/role administration remains reserved for Admin. Creating
  from an existing role preserves its source boundaries and independent permissions;
  Admin cannot be copied. Creation completes only on the final permission-page save.
  Copies are independent. Native roles cannot be deleted/deactivated; configurable
  ones can be restored to their approved defaults. Admin is immutable, cannot be
  used as a custom-role template/profile and has no individual exceptions.
  Custom roles can be deactivated only when unused, including pending invitations;
  they can be reactivated but not permanently deleted. Recheck invitation eligibility
  at acceptance. The same role definitions apply to both identity sources.
- Individual choices are **Selon le rôle**, **Autoriser**, **Refuser**. Keep explicit
  choices even if currently redundant; inheritance deletes the exception. Deny
  overrides a role grant; Allow never overrides profile ceilings, prerequisites,
  record visibility or workflow safeguards. Role permission edits/restoration
  preserve compatible exceptions. Actual role reassignment or authoritative role
  removal clears all exceptions atomically with audit, for both sources. Admission
  withdrawal alone preserves them; a technical authentication failure is not role
  removal. Local permission changes take effect on subsequent requests without
  requiring manual logout/login.
- **Garde des Sceaux (GS)** is the Minister of Justice's role and is always
  read-only. It can consult business records, documents, business history,
  users/accounts and account administration history, and use navigation,
  search, filters, downloads and exports. It cannot see unsubmitted drafts or
  change records. It receives no business notifications or business emails;
  necessary authentication mail remains possible. Account visibility never
  includes passwords or authentication secrets.
- **Observateur** is a configurable read-only category. It may consult all
  submitted business records, documents and business history, but not unsubmitted
  drafts, accounts or account administration history. It receives no business
  notifications or business emails; necessary authentication mail remains possible.
- **Partenaire technique et financier (PTF)** is a configurable read-only
  category limited to its linked Partner organization. Admins link the account
  to one Partner using the shared business modal in the established style.
  An unlinked PTF receives no business data. The linkage is application resource
  scope, including for SSO users; it cannot grant entry, change a Keycloak role
  or override Keycloak admission or role assignment. PTF retains approved business visibility and
  definitive financial information after Activity closure, with the existing
  sanitized projections. All current documents on its Partner's approved
  Activities are accessible without explicit sharing; withdrawn documents and
  unsubmitted draft content remain unavailable. Scope applies on the server to
  lists, searches, details, documents and exports, including guessed identifiers.
- Role/individual-permission administration screens remain required. Observateur
  and PTF join the configurable categories, but grants cannot give either write
  or approval powers. No new PTF-specific portal, page or business action is
  requested: reuse existing consultation surfaces. The Admin partner-link modal
  and role/permission administration are the expressly authorized UI additions.
  Document share/unshare controls remain hidden and disabled; sharing flags do
  not gate PTF reads for now. Historical sharing evidence must be preserved.
- Admin retains administration-only authority, without business editing or
  approval powers. Individual grants cannot override the protected Admin or
  oversight boundaries, or the read-only/partner-scope boundaries above. Other
  business roles may be customized. Permissions
  never bypass resource/assignment checks, required distinct approval stages,
  no-self-validation, exact XOF or immutable approval evidence.
- All attachments have an approved target limit of **30 MiB per file**
  (31,457,280 bytes), including Activity and financial-request attachments.
  Existing format, content, authorization and immutability checks remain.
- S1–S4 and the action permission split are implemented and reviewed.
  S5 steps 1–2 implement role administration, Users, individual exceptions and public
  profile assignment. The integrated S5 step 3 is complete locally. SSO integration and
  deployment proceed independently on `preprod`
  in another session, under the latest approved sequencing. The
  [Keycloak handoff](sso-keycloak.md) records preprod evidence and external inputs.
  The eight client-confirmed keys remain authoritative: `sigre` is admission,
  `sigre_gs` is GS, `sigre_obs` is Observateur and `sigre_ptf` is PTF. Custom SIGRE
  roles have stable corresponding Keycloak identifiers created/assigned by DSI;
  resolution must not require a deployment. Unknown/inactive or conflicting SIGRE
  roles deny access; no automatic role creation. No Authorization Services or
  permission claims are required; detailed permissions are local to SIGRE.
- No standard-to-SSO account conversion is required: the user confirms there are
  no existing users to convert. Do not automatically link by email; keep verified
  issuer/subject identity and safe email-conflict refusal. Preserve repository
  records and historical evidence during migrations. Provision the local SSO
  representation only after verified authentication, without directory import.

The [revised phase 4 plan](client-meeting-plan.md#révision-de-phase-4--stratégie-approuvée-du-28-décembre)
owns sequencing, implementation proposals, visual dependencies and verification.
S5 steps 1–2 deliver configurable roles and individual permissions; the integrated
workflow review is complete locally, with evidence and limitations in the plan.

The fixed-role table and role-specific workflows below describe the baseline
from which permissions must be derived; they do not prohibit this approved
customization. S5 step 2 opens assignment to active catalogue roles within the protected boundaries above.

### Baseline hierarchy and responsibilities

The hierarchy is **Partenaire → Projet → PTA annuel → Activité → Tâche → Sous-tâche**.
A Partner is the supporting organization, with a name and an optional saved
description (up to 4,000 characters). A Project belongs permanently to one
Partner and may span years. PTA means **Planification des activités sur l’année**: its calendar-year planning collection.
An Activity is a planned body of work; Tasks (`Tâches`) are its planned work
units. The historical database model may retain the internal `Operation` name,
but public API and product language use `task` / `tasks`.

## Weighted Tasks and Subtasks

Each Task belongs to one Activity and one Category. It has a name, optional
description, planned amount, exact weight and planned dates. An optional single
level of Subtasks inherits the parent Category. Task weights must total exactly
100% per Activity when submitted for prevalidation. When Subtasks exist, their
positive weights and planned amounts must respectively total 100% and the Task
planned amount. A planned amount may be exactly zero XOF at Activity, Task and
Subtask level; blank remains missing. Initial Drafts, amendment Drafts and
returned corrections may
keep missing Categories, dates and weights, and may keep incomplete Task/Subtask
allocations. Draft Task and Subtask amount totals must not exceed their parent
amount, and Draft weight totals must not exceed 100%. Saving a started Task or
Subtask still requires its name and an explicit nonnegative planned amount. Submission requires
every Category, date and positive weight, exact 100% weight totals and exact
Activity/Task amount totals.

An assigned Agent enters progress for a Task without Subtasks. Subtask progress
may be entered from 0 to 100, and the Task derives its progress from its Subtask
weights. Activity progress derives from Task weights. New and edited Task and
Subtask weights and manually entered physical progress must be whole numbers.
Semantically whole API values such as `50.00` remain compatible; a fractional
historical weight remains unchanged until the user edits the plan, when every
supplied fractional weight must be adjusted manually before saving. Stored
historical revisions and execution evidence are never rewritten. Calculations
retain their exact basis-point precision. Current progress summaries round half
up to a whole percentage for display and remain below 100% while required work
is incomplete. Physical progress is independent of expenditure and
administrative validation; 100% progress does not validate or close anything.

The Task remains the financial authority. Spending is recorded directly on a
Task without Subtasks, or on its Subtasks when they exist. Child spending is
consolidated once at Task level and remains unknown until every child amount is
known. Subtasks have no separate authorization or validation workflow.

Task and Subtask dates may be absent in Draft. Submission requires them: Task
dates stay within the Activity period and Subtask dates stay within the Task
period. Approved legacy Activities remain executable without invented weights.
A directly executed Task cannot later gain Subtasks; an existing hierarchy may
be amended through the established amendment workflow.
Use these names consistently; Programme is not a generic entity.

One Partner has at most one active Project. A Validator creates and closes
Projects. Validators may edit Partner names/descriptions and Project names;
Partner/Project relationships remain immutable. Partner deactivation is deferred
until its eligibility rules are decided. Past Projects remain consultable. A Supervisor or final Validator explicitly creates
a PTA before Activities can be added. There is exactly one PTA per Project/year.
Its name is required and its description optional; Supervisors and Validators may
edit these two fields. Project and year remain fixed. New forms default the year
to the current year and use the shared shadcn-based year/date controls.
Activity creation always belongs to a PTA matching its planned start year.

| Role                               | Allowed work                                                                                                                                                                                                                         |
| ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Agent de saisie                    | Plan, correct, submit and execute Activities; initiate financial requests, declare external settlement and close eligible Activities. Only assigned Agents may edit, submit or execute an Activity; other Agents retain read access. |
| Agent superviseur et prévalidateur | Create PTAs and Activity briefs; prevalidate or return eligible requests; manage Agent assignments.                                                                                                                                  |
| Validateur définitif               | Create PTAs and Activity briefs; final approval/return, Project lifecycle, Agent assignments and authorized evidence administration.                                                                                                 |
| Admin                              | Invite/manage accounts, including other Admin accounts, and consult/export global audit. No business mutation.                                                                                                                       |
| Partner user                       | Read-only portal permanently bound to exactly one Partner. No internal role or scope switching.                                                                                                                                      |

Admins may assign an active catalogue role to an eligible standard account,
including a waiting account without a role. Admin cannot be assigned through a role change. The account
must be verified and have no current Activity assignment. Self changes, Admin
targets, already linked PTF accounts and Keycloak-managed accounts remain protected. Changes
preserve application admission, revoke existing sessions and record the old and
new role atomically; the first assignment explicitly records an absent old role.
Initial role selection when inviting a user remains available. Custom role definitions and individual exceptions are available in S5 steps 1–2.

Internal identities have one exclusive role. Assignments identify responsibility and control Agent editing, submission and
execution. An Agent creator is automatically assigned. Supervisor/Validator
creation selects at least one active Agent; several may be selected. Reassignment
must retain at least one Agent. An initial draft is visible only to its creator
and its currently assigned Agents. A Supervisor or final Validator who created
the draft retains access alongside those Agents. Once submitted, normal internal
visibility applies; amendment drafts retain the approved Activity's existing
access. Backend role, resource, state and contributor checks apply to direct
requests as well as visible buttons.
All business amounts are exact integer XOF, displayed F CFA; missing is not zero.
Business lists are ordered newest creation first from the persisted API creation
timestamp, with the identifier only as a deterministic tie-breaker. Applying
filters must preserve that creation order, including views assembled in the
frontend from several API pages.

## Accounts and mail

Access is Admin-invited, email/password followed by email OTP; no public signup,
remembered devices or LDAP/SSO dependency for standard login. The deferred
Keycloak connection is documented in [the SSO handoff](sso-keycloak.md);
preparing application access does not enable SSO. Invitations bind normalized identity,
role and security version. Only delivered, current, unexpired single-use proof
activates a pending account. Acceptance/reset never signs the user in.
Eligible resend rotates proof; revocation is terminal and cannot be bypassed
by recreating the same pending identity. Commit invitation/audit before sending;
mark only the matching eligible generation delivered. Report failure truthfully.
An authenticated Admin may invite another Admin. Additional Admin accounts use
the ordinary invitation, acceptance, login and password-recovery flows. The
first Admin remains a guarded, one-time operator bootstrap account: its recovery
and application-level invitation reissue remain disabled. Pending invitations
for subsequently invited Admins may be resent or revoked. Admin role changes
and deactivation remain disabled.

Passwords are 12–128 characters with matching confirmation, an uppercase letter,
a lowercase letter, a decimal digit and a non-whitespace symbol; Unicode categories
apply. Do not silently trim or normalize passwords. Invitations last seven days.
OTP lasts ten minutes with five attempts, a
ten-minute lock, and at most three resends separated by 60 seconds; retain
bounded abuse checks. Pre-authentication context lasts 15 minutes; failed
credentials are limited to ten per account in 15 minutes and endpoint abuse to
120 requests per IP per minute. Independent device sessions are allowed. Server idle and
absolute limits are both 24 hours; background refresh does not extend idle time.
Credential, role and lifecycle changes revoke all sessions and pending OTPs.
Ordinary lifecycle changes preserve identity/history and assignment eligibility.
The bootstrap Admin cannot use account recovery, application-level invitation
reissue or reactivation. Additional invited Admins can use standard password
recovery; their pending invitations can be resent or revoked by an Admin.
Deactivation and role changes remain unavailable for all Admin accounts.

Recovery replies remain neutral for unknown, ineligible, throttled and mail-error
cases. A valid ten-minute proof is preserved without resend/replacement/extension,
including uncertain or failed delivery. Limits are three requests per email in
ten minutes and twenty per IP per minute. Reset
atomically invalidates credentials/sessions, then attempts one best-effort notice.

Local development permits real email addresses and requires a trimmed, control-free
Unicode full name (maximum 200 characters) for new invitations/first Admin.
Existing unnamed accounts use a generic greeting. Resend is the sole runtime
mail provider. Existing messages cover invitation, login OTP, password recovery,
password-change notice, Activity reminder and new Activity assignment. Activity and financial-request
review create in-app notices for eligible reviewers. Review email is one combined
weekday summary after 08:00 Africa/Porto-Novo: each Project may have several assigned
Supervisors, with one explicitly selected assigned Supervisor receiving its
Supervisor-stage items, and one designated active Validator receiving Validator-stage
items. Older requests that still need a decision appear in the next summary; old
individual reviewer emails are never replayed. This is the standard behavior,
not an opt-in delivery mode. Supervisor assignment is optional.
There are no backup recipients; missing or ineligible designations remain visible
in-app and do not become a broadcast.
A return sends one immediate email to the request submitter when that Agent is
active and assigned, otherwise to the active Agent with the longest continuous
current assignment. Final approvals are in-app only. Activity review covers initial
submission, amendment, withdrawal and annual transfer, naming the requested action.
Financial messages show the request type, exact amount and Activity reference; a
return explains that correction requires a fresh submission. Missing optional names
use neutral wording and absent facts are not invented. HTML/plain-text
sources live in backend/app/auth/templates; rendering escapes values and rejects
missing fields.
Links retain secrets in fragments; OTP leading zeros are preserved. Password-change
and reminder notices have no action button. A reminder names its approved end date
and is emailed only to the Activity creator when that Agent is active and assigned,
otherwise to the longest-standing active assigned Agent. It remains one attempt for
the approved end-date cycle.
There is one bounded synchronous attempt, no automatic retry/queue/webhook.
Provider acceptance is not proof of inbox receipt. See README for local setup
and [security](security.md) for external acceptance requirements.

## Planning and approval

Agents de saisie and final Validators may create operation categories (types).
Agents create and select categories directly in the Activity's operation form.
Supervisors, Admins and Partner users cannot create them. Category creation is
separate from saving the Activity and does not change its approval or contributor
history; the existing Activity validation rules still apply. A category has a
required name and an optional saved description.

All three internal business roles may create Activities inside an existing PTA.
Supervisors and Validators create through the PTA's quick modal: required title
and at least one assigned Agent; instructions and dates are optional. A start
belongs to the PTA year and an end cannot precede it; the end may cross the PTA
year boundary. Missing dates stay unknown. They then request corrections rather
than edit its content. Agents
use the full Activity workspace, not a standalone brief page. An Agent may save
a title-only initial draft and resume it later. A Task or Subtask is added through
its dedicated editor and must have a name and positive amount before it joins the
Activity Draft. Category, dates and weight may remain empty until submission.
Both dates, complete Tasks and balanced budget are mandatory before submission;
the Activity description remains optional. A submitted Activity has one
or more Tasks with positive allocations whose sum equals its allocation.
In the full Agent form, the suggested end date is start plus three calendar
months: preserve the day when valid, otherwise clamp to the month's last day.
This is an editable suggestion; never overwrite a manual end date.

Validation is per Activity, not for an entire PTA. Submission creates an immutable
revision. One eligible Supervisor prevalidates, then a distinct eligible Validator
approves. Either may return with a reason; Validator return goes straight to Agent.
The assigned Agent may submit the same valid Activity values again after a return;
an observation requests a response, not proof that a field changed. That fresh
submission creates a new immutable revision and repeats both review stages. A
new amendment still requires an actual change from the approved baseline.
Creating an Activity as a Supervisor or Validator does not prevent that person
from performing their normal planning review. Submission and the two distinct
review stages remain mandatory. The exception concerns creation as a reviewer:
submitting or subsequently changing Activity content still excludes a person from
reviewing that lineage, including after a role change. This exception does not alter financial approval
restrictions below. There is
no reviewer assignment, claim or quorum. Valid decisions survive personnel changes;
absence of an eligible reviewer never permits bypass.

Draft removal asks for confirmation and preserves history. A Task already included in a submitted
revision cannot be removed through draft removal. User-facing states remain few
and follow business actions; there is no manual Activity status selector.

Approved changes use a separate candidate revision and two-stage review while
preserving the approved baseline, reasons and decisions. Opening an amendment
creates an editable Draft and does not pause execution against the still-approved
baseline. Submission pauses the affected Activity while the proposed old/new
values undergo Supervisor then Validator review. Reasoned Agent cancellation
restores the approved baseline without erasing history. Changes after planned
start/end are allowed through controlled revision, subject to financial freezes.

Withdrawal requires an approved Activity with no execution recorded on any Task or
Subtask, including physical progress, completion or an explicit zero amount. It
also requires no financial processing and no pending programming change.
Submission pauses the affected Activity and requires Supervisor then Validator
approval. Pending requests may be cancelled with a reason. Withdrawal is terminal,
ends assignments and excludes the Activity from current metrics.

Transfer moves the same Activity only forward to a later PTA in the same Project.
The Agent selects an existing destination PTA, gives a reason and proposes the new
Activity dates plus dates for unfinished Tasks and Subtasks before submission. When
no Task or Subtask has started, both the Activity start and end dates are editable,
so a complete postponement can leave the source year. Once any execution exists, the
Activity start date remains unchanged. Completed Tasks and Subtasks retain their
dates and execution facts. Started but unfinished items retain their start dates and
receive a manually entered new end date. Task periods contain their Subtask periods,
and the Activity period contains its Task periods. An activity spanning several
years belongs to every PTA year it covers; each required PTA must already exist.
Each concerned PTA displays the full Activity budget and recorded spending. These
amounts are not split by year and may therefore be counted more than once when
annual PTA totals are added together. The interface marks such Activities as
pluriannual and explains this limitation. Project-wide totals count the Activity
once.
Source placement remains effective until final approval; after approval the new dates
and PTA memberships become effective and the Agent may resume ordinary editing
through the established modification workflow.

Financial requests still awaiting validation are cancelled only when the transfer
receives final approval; the Agent is warned before submitting the transfer and may
submit those requests again after approval. Already approved financial requests,
their decisions and their subsequent processing remain valid. Transfer preserves
identity, budget, Tasks, assignment history and decisions. No reverse transfer or
restoration is enabled. The destination PTA must already exist; a Supervisor or
Validator creates it first. Older pending transfers remain reviewable using their
historical target-year rules.

## Execution and additional funding

Prévisions d'activités owns planning; Réalisation d'activités executes approved,
scheduled Activities. Tasks cannot start before the approved planned start
date. The Agent opens an Operation and submits its progress directly; the first
successful submission records its start automatically. There is no separate
start action. The form is never gated behind a start button. Start facts are
immutable; the Agent records physical completion and final actual spending.
Spending corrections require a reason and preserve history. Explicit zero is valid;
unknown spending is not completion. Verify exact approved Operation membership
and ordered execution/approval audit evidence before financial submission.
When a Task or Subtask amount exceeds its own planned amount, warn the Agent and
require explicit confirmation. That local variance does not require a budget
revision while total Activity spending remains within the approved Activity
budget. When the Activity total exceeds that budget, explain before save that
continuation requires the normal reviewed budget modification.

Budget insufficiency requires an approved budget revision **and a separate
funding approval** before work or financial processing resumes. Funding is the
server-calculated positive increment bound to that approved revision: 100,000 →
120,000 authorizes 20,000 F CFA, not the whole allocation or final spending.
Both reviews require Supervisor then distinct Validator. Forecast increases do
not require completed Tasks. Already-spent cases before finance retain
truthful spending but pause further work and requests.

Financial and funding reviewers must not be the request submitter, an execution
author or a content contributor to the protected Activity lineage, even after
role changes. Creating only the initial Activity brief as a Supervisor or
Validator is setup work and does not prevent that person from performing their
normal financial review step.

All outstanding increments remain due: 100 → 120 → 150 needs 20 and 30 approved.
Later decreases, return or cancellation cannot erase an outstanding funding
requirement. A reasoned spending correction that brings the current Activity total
back within its currently approved budget clears an accidental overrun pause while
the original value and correction remain auditable. A current total still above
the approved budget remains blocked until the budget revision and its separate
funding approval are complete. An individual Operation variance alone is not
Activity-level insufficiency. Frozen settlement cannot be changed through a late
budget exception.

Every unfinished Activity must expose either the Agent's supported next action or
the pending reviewer/prerequisite responsible for progress; a blocker must not
leave the Activity with an unexplained empty action state.

## Financial requests and closure

For positive final spending, after every approved Operation is physically complete:

1. Agent requests décaissement by entering a positive amount no greater than
   the recorded final spending. An optional observation and one optional PDF,
   JPEG or PNG attachment may accompany the request. Submission immediately
   starts review; financial requests have no Draft state. Supervisor
   prevalidates; distinct Validator approves.
2. Agent requests virement by entering a positive amount no greater than the
   approved décaissement amount still available. The request may also contain
   an optional observation and one optional PDF, JPEG or PNG attachment. A
   fresh Supervisor/Validator approval chain applies.
3. Agent confirms the external virement for the exact approved amount, effective
   date and optional note. SIGRE records the declaration; it never executes banking.
4. Required reversement is max(0, approved allocation − final spending). If positive,
   Agent first submits a reversement request for that server-calculated amount.
   Supervisor prevalidates and a distinct Validator approves. Only after approval
   may the Agent record the exact full external return once, with date and optional note.
   No split, alternative amount or reallocation to another Activity is supported.
   This record may be made before or after Activity and Project closure. An optional
   supporting document may be added with the Reversement; neither the declaration
   nor its document is a closure condition.
5. Agent directly closes after all work, approval, disbursement and confirmed
   virement checks pass. A required Reversement does not block closure. No
   additional closure approval, manual closure date or reopening is enabled.

Décaissement and virement requests may be partial. Only one request of each type
may be under review at a time; after approval, the Agent may submit another positive
request up to the remaining available balance. Approved décaissements must cumulatively
equal final recorded spending before settlement is complete. Approved and externally
confirmed virements must cumulatively equal the approved décaissements. Reversement
becomes available only after those totals reconcile. Closure rechecks every approved
request and confirmation without dropping a remainder, independently of whether the
required Reversement has already been recorded.

Before any actual virement, an assigned Agent may propose a reviewed correction
of financially frozen expenses. The proposal records exact old/new Task or Subtask
amounts and a reason, separately from planning. Individual allocations remain
warnings rather than strict expense limits; this correction cannot increase the
Activity's total spending. Drafting leaves the approved financial basis usable.
Submission requires any pending décaissement to be cancelled or reviewed first,
then pauses competing processing and explicitly cancels untransferred virements,
including approved requests, preserving their decisions and a correction link.
Supervisor and Validator reviews exclude the proposal's financial contributors
and execution authors. Approval updates current expenses and effective payable
authority, never prior approval evidence. Historical partial authorizations count
once and are capped at corrected spending. A new virement requires fresh reviews.
A returned/cancelled correction keeps previous expenses but never revives cancelled
payments. A validated correction to zero permits closure without a positive
payment. Corrections after actual transfer or closure are excluded. Ordinary
unfrozen input errors retain the existing reasoned execution-correction flow.

The submitted amount, observation and attachment are immutable review facts.
Pending financial requests freeze their basis. Supervisor/Validator return ends
that request and permits correction and fresh submission without cancellation.
Original facts/reasons remain; fresh requests need both approvals. Reasoned
cancellation abandons a pending request. Approved décaissement remains frozen
even after a virement return; approvals are not rewritten. Virement date/note
corrections require a reason and stop at Reversement or closure. Reversement
date/note corrections require a reason and remain available after closure to the
responsible Agents. Submitted request amounts never become editable.

For zero spending, every Operation must be complete with explicit zero. Agent
submits a reasoned declaration, Supervisor prevalidates and distinct Validator
approves. Submitted/prevalidated/approved declarations freeze planning/execution.
Return is terminal and releases correction for a fresh declaration; there is no
cancellation after approval. Until final approval, the assigned Agent may cancel
with a reason; the cancelled declaration and any completed prevalidation remain
history, and a fresh declaration may be submitted. Closure rechecks the exact
approved revision and zero basis.
No artificial décaissement, virement or reversement is created.

The execution projection distinguishes the signed unused balance from required
reversement and recorded reversement. Final décaissement approval or approved zero
spending establishes validated realization; physical completion alone remains
awaiting validation. Partners receive the expanded financial chronology only after
Activity closure; later Reversement declarations and corrections appear in that
chronology without rewriting the closure or earlier facts.

Validator may close an empty Project or one containing only closed/withdrawn
Activities. Every unfinished Activity blocks closure. A required Reversement on an
already closed Activity does not block Project closure. Closed Projects do not reopen.

## Evidence and Partner access

Evidence is optional and Activity-scoped. Documents are shown in the Activity's
supporting-documents section, not in the Operation entry modal; missing files
never block submission or closure.
Agents/Supervisors/Validators upload PDF/JPEG/PNG up to 30 MiB, validating display
name, extension, declared media type, signature and parsed structure. Original
bytes/metadata are immutable. Internal business roles list/download through fresh
server authorization; JPEG/PNG also support protected inline preview, PDF does not.
Delivery is audited; no public storage URL or confidential browser cache.

Agent may withdraw only their own file with a reason; Validator may withdraw any
file and is normally the only role permitted after Activity closure. As the narrow
exception, an Agent responsible at closure may upload the optional Reversement
supporting document after recording that Reversement. Withdrawal preserves
history and revokes download/preview. Optional correction is a new upload linked
to the withdrawn item. No restoration or general versioning is enabled.

Phase 3 disabled external Partner access. S4 and S5 step 2 replace that blanket
refusal with the PTF scope above, including protected document access and partner linkage. Explicit document
sharing is not required for PTF access for now, and share/unshare controls remain
disabled. Existing sharing metadata/history is retained, not rewritten into new
sharing events. Document withdrawal still revokes protected delivery; already
downloaded copies cannot be recalled.

Several PTF users may belong to one Partner, each permanently bound to it after
Admin linkage. Existing consultation surfaces must show only that Partner's
current/past Projects, approved
PTAs/Activities/Tasks, progress, successful final Validator decisions,
definitive closed finance and sanitized Fiche. Draft/candidate content, internal
identities/comments/correction reasons, global audit and access administration
remain hidden. PTF file projection is name/type/size and protected delivery.
All detail, guessed IDs, files and exports enforce Partner scope server-side.

## Reminders, metrics and outputs

One durable reminder cycle exists per assigned Agent, Activity and approved end
date. Eligibility begins 21 calendar days before that date and excludes past-end,
closed and withdrawn Activities. Current active assignments and approved date
changes determine eligibility; a new assignee/date gets its applicable cycle.
One in-app notification/email attempt is recorded; success, failure and uncertain
delivery are distinguished and never automatically resent. Notification APIs are
recipient-only;
Admin has no general inbox. Browser push and production scheduling are deferred.

Reviewer creation and later assignment changes create an in-app notification and
one email attempt for each newly assigned Agent. Agent self-creation creates no
assignment notification. Unchanged and removed assignees receive none; a later
re-add is a new assignment. The assignment and in-app notification are committed
together, while email is attempted after commit and cannot roll back assignment.

Activity submission notifies every active Supervisor eligible to examine it.
Successful prevalidation notifies every active Validator then eligible to approve
it. A return notifies assigned active Agents in-app, with one email attempt only to
the eligible submitter or longest-standing responsible Agent as defined above;
final approval notifies them in-app only. Each recipient/revision/stage has one
durable notification. A review item remains as history after another eligible
reviewer acts and is marked handled separately from read state. Notification
reads are recipient-only and repeating an already completed read is harmless.

Additional-funding, disbursement, virement and zero-spending requests use the
same delivery rule at the point each reviewer can act. Current active eligible
Supervisors receive the first-stage notice; current active eligible Validators
receive the second-stage notice. Contributor and no-self-review exclusions come
from the request's frozen review facts. A financial return notifies current
assigned active Agents in-app, with one email attempt only to the eligible
submitter or longest-standing responsible Agent; after closure, Reversement
uses the active Agents assigned at closure; final approval notifies
them in-app only. The notification links to the Activity's current
current **Réalisation** or **Finance** state and never grants review authority by
itself.

Whole-current-PTA metrics use approved baselines, independent of screen filters
or pagination. Physical rate = closed Activities / approved planned Activities.
Financial rate = final spending of closed Activities / approved PTA allocation.
Expose exact supporting facts; zero denominator is mathematically non-calculable,
with no silent 100% cap. Dashboard presentation displays `0 %` for an empty
denominator and `-` for missing/unconfirmed finance, per the user’s explicit
display instruction; underlying facts and export semantics remain unchanged.
Effective withdrawal is excluded; approved transfer uses its destination.

Internal Fiche PDF and Excel regenerate approved planning, Tasks, execution,
settlement, chronology, document references and generation date; they remain
available after withdrawal/closure when an approved revision exists. The internal
outputs include one printable three-column signature block for the Agent de
saisie, Superviseur and Validateur selected from the approved revision's
historical creator/submission and review evidence. This is a blank handwritten
signature area, not an electronic signature or a new approval. Empty document
lists omit the supporting-documents section. Partner Fiche uses a separate
sanitized PDF projection and does not expose internal names or Excel output.

Internal business roles may export current PTA CSV and annual Excel/PDF working
reports; Partner export is selected-PTA CSV of its public facts only. Global audit
is sanitized and newest-first. Admin sees all meaningful business events;
Validator sees PTA, Activity, validation and financial events only. Other roles
cannot access global History or its CSV. Internal users authorized to view an
Activity can consult its business timeline from the same audit records; Partner
users cannot access History. Lists, details, filters and exports enforce this scope.
Saved changes record business-field differences, actor, time, entity and available
reasons; unchanged saves and intermediate edits create no events. Existing evidence
is preserved without inventing missing historical facts. Document delivery and
export evidence remains protected internally and outside visible business History.
Routine authentication, navigation and notification interactions are not business
History. Security events use protected backend logs with bounded volume; production
retention and hosting configuration remain a separate pending decision.

Validator History groups meaningful business events; Admin retains chronological
events. Both use readable details and the supplied drawer/filter presentation.
Draft `activity.replace`
saves are still visible in an Activity's own timeline, but not in global History
or its CSV; an amendment change, submission, decision, execution, settlement or
closure remains meaningful. A group is the actual persisted record: an Activity,
PTA or one distinct financial request (including zero-spending declarations).
Virement confirmations stay with their Virement request; recorded reversements
stay with their linked Reversement request. Admin's wider authorized event scope
remains unchanged. The
technical request identifier used for tracing is not a business record. Current
status is read from the current record and is separate from the old event's state;
Activity situation reuses existing programming/execution/financial rules; PTA
status is not applicable. Settlement events retain their own facts within the
request's history. Use readable names, direct initial values and meaningful
before/after changes; do not expose internal IDs as labels. Missing
legacy links stay visibly unavailable rather than being guessed or merged.
Exports capture bounded coherent complete snapshots, reauthorize under lifecycle
serialization and atomically audit relevant IDs/time/rows/bytes/hash before delivery.
Audit export excludes its own generation event. No stored artifact/report job.

CSV uses UTF-8 BOM, semicolons, French headings and formula-safe cells. Excel
writes user text literally (no formula/URL inference), and integers beyond 15
significant digits as exact labeled decimal text. Unfinished finance stays blank;
validated closed zero is explicit zero. PDF/Excel use the same current annual facts.
These are working reports, not official templates or past-date reconstruction.
