# Form error experience: audit and implementation plan

Status: slices 1-11 are implemented on the single rollout branch
`feat/form-error-slice-1`. Focused reviews and checks are recorded below. The
closeout review corrected submit-time validation gaps, date-filter application,
and duplicate field-error announcements. Baseline comparison confirmed that the
remaining broad-suite selector/fixture failures also occur on `main`. The
branch-only financial-cancellation failure was fixed by moving its error text
outside the field label; its focused regression test passes and the independent
review found no remaining issue. This plan records implementation evidence,
not user acceptance or production readiness.

All slices in this rollout stay on `feat/form-error-slice-1`; the slice numbers
mark review points, not new branches. Pause after each slice to report its review
before starting the next one.

## Contract and scope

Use [the reusable skill](../skills/form-error-experience/SKILL.md) and its
[SIGRE policy](../skills/form-error-experience/references/sigre.md) as the single
source of the agreed interaction rules. In particular, errors persist during
editing and are replaced only on the next submission. Field errors have a plain,
unlinked top summary and red help text directly below the affected field;
business refusals retain their useful explanation. Validation runs only on
submit, including when editing an existing record. It never runs when the form
opens, while typing or when leaving a field.
If the UI finds faulty data on submission, it keeps the form open, shows all
detected errors, and sends no mutation or upload request. Rejected validation
leaves stored values unchanged; the next edit starts with the saved values and
shows any errors in them only after Save.
Errors stay inline and confirmed success uses a toast.
Authentication errors remain generic. No new business rules, form library,
workflow engine or database migration is proposed.

The rollout covers mutation forms across planning, execution/finance, reference
management, administration, profile and authentication. Read-only search/filter,
report and export controls are included for their validation/error feedback,
without converting them into mutation forms or adding success toasts to ordinary
filter changes. The disabled Admin role-edit form stays disabled.

## Shared findings

| ID  | Priority | Evidence and current effect                                                                                                                                                                                                                                  | Smallest correction                                                                                                                                                                                                                       |
| --- | -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| F1  | P1       | `backend/AppMain/asgi.py:207-209` discards `RequestValidationError` details. `backend/app/serializers/authentication.py:24-26` exposes only code/message. A rejected date, amount or nested value has no usable field identity in the public response.       | Normalize safe validation issues into optional structured field errors and document that shape in the existing response schema. Keep authentication validation generic.                                                                   |
| F2  | P1       | `frontend/src/helpers/RestClient/index.js:208-212` constructs the error from status text and ignores `payload.message`. The client stores `fields`, but source search found no form consuming it. Useful server explanations cannot reach ordinary handlers. | Preserve the validated public message and field issues in `ApiError`; render them in adopted forms. Keep the authentication exception explicit rather than treating every `/auth/` endpoint as a login form (profile is a business form). |
| F3  | P1       | `BusinessForm.jsx:28-35` and `required-field-feedback.js:58-71` clear errors on change. `BusinessForm.jsx:63-67` has only a screen-reader summary. Native invalid events can bypass the submit handler entirely.                                             | Centralize submission-attempt feedback in the existing form seam; show a visible summary and replace errors on submission, with field associations. Preserve keyboard submission and aggregate safe field checks.                         |
| F4  | P2       | `frontend/src/App/router.jsx:259-266` emits a global error toast unless `meta.localError` is set. An `onError` callback alone does not suppress it.                                                                                                          | Every adopted form must actually render errors locally and declare that ownership. Do not globally remove fallback feedback for untouched actions.                                                                                        |
| F5  | P1       | Domain guards also collapse distinct failures into `input_invalid`, or supply codes without explanations; examples include `backend/app/planning/core/service.py:1253-1266`. Fixing Pydantic responses alone will not explain these refusals.                | Improve the safe message and field attribution in each adopted use case. Preserve status codes, authorization ordering and existing business decisions.                                                                                   |

Source paths without a repository prefix in this table are
`frontend/src/components/shared/BusinessForm.jsx` and
`frontend/src/components/ui/required-field-feedback.js`.

## Workflow inventory and findings

| Workflow                                                   | Inspected sources                                                                                                                                                                                | Findings / behavior to retain                                                                                                                                                                                                                                                                                                                                                                                                                                     | Slice |
| ---------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----- |
| PTA create/edit                                            | `Planning/components/PTAModal.jsx`; `hooks/usePTAs.js`                                                                                                                                           | Existing local mutation handling and uncertain-save reconciliation are useful. Required-field feedback inherits F3; shared API transport loses details. Use this bounded form as the first complete correction flow.                                                                                                                                                                                                                                              | 1     |
| Activity programming, tasks and subtasks                   | `Planning/components/ActivityForm.jsx:701-723`; `Planning/lib/activity-submission-validation.js`                                                                                                 | Existing draft/submission checks are useful, but displayed problems are derived from live values after an attempt. Errors therefore change while editing. Nested editors need stable row attribution and all detected field problems; preserve distinct draft and submit requirements.                                                                                                                                                                            | 2     |
| Brief, assignment and planning workflow requests/decisions | `Planning/components/ActivityBriefModal.jsx`; `Planning/components/ActivityWorkflowDialog.jsx`; `Planning/pages/sections/AssignmentModal.jsx`; `Planning/pages/PlanningView.jsx:195-202,516-519` | The page owns some mutation errors while a dialog stays open, leaving feedback outside the active form. Brief has some specific local handling; preserve it. Transfer dates, withdrawal reasons and reviewer return reasons need contextual messages at the dialog.                                                                                                                                                                                               | 3     |
| Financial requests and review                              | `Execution/FinancialRequestDetails.jsx:126-164`; `Execution/sections/financial-requests.jsx:86-90`                                                                                               | Request amount errors already have useful inline copy and accessible associations. They clear on edit; decision reasons also clear on change. Missing top summaries and transport/domain detail loss remain.                                                                                                                                                                                                                                                      | 4     |
| Financial settlement and reversement                       | `Execution/sections/settlement.jsx:239-274`; `Execution/sections/ReversementSection.jsx`                                                                                                         | Virement confirmation permits a blank date to reach API validation with no local explanation. Declarations, corrections and reversement forms inherit shared required-feedback defects. Preserve immutable records and uncertain-result checks.                                                                                                                                                                                                                   | 5     |
| Realization, expense correction and closure                | `Execution/ExecutionOperations.jsx:417-420`; `Execution/sections/ClosureSection.jsx`                                                                                                             | Realization clears local/API errors on change. Closure inherits shared validation gaps. Keep exact XOF and physical-execution rules; no changes to when work or finance may proceed.                                                                                                                                                                                                                                                                              | 6     |
| Activity documents and initial attachment upload           | `Planning/pages/sections/ActivityDocuments.jsx:302-357,463`; `Planning/pages/PlanningView.jsx:668`; `Planning/pages/sections/ActivityDetail.jsx:252`                                             | Upload has incomplete local deterministic-error handling; global toast can be the only feedback. Document withdrawal can combine local feedback with the global toast. Draft-save/upload partial outcomes use an error toast after saving. Keep the saved draft and explain/retry only the failed upload inline.                                                                                                                                                  | 7     |
| Project/reference management                               | `Planning/pages/sections/Projects.jsx:292-309`; `Planning/components/CategoryCreator.jsx`; `Partners/index.jsx`                                                                                  | Project edit catches rejection without returning failure to BusinessForm; dirty state can be cleared although saving failed. Partners retain some form-level errors until after another failed request rather than clearing at submission. Partner create/edit also catch failures without reporting failure to BusinessForm. Logo-only retry after partner creation already avoids duplicate creation and must remain. Existing local inline areas are reusable. | 8     |
| Admin accounts and profile                                 | `Access/AccessView.jsx:239-278,803-820`; `Profile/ProfileView.jsx:122,196,223-230`                                                                                                               | Local mappings replace useful messages. Invite custom validation can exit before prior errors clear, then clears custom errors on input. Profile disables submit for blank names, preventing the agreed submit-time explanation. Resend/revoke/deactivate use inline success notices rather than the agreed toast. Preserve deactivation/invitation guards; exclude disabled role editing.                                                                        | 9     |
| History date filters and read actions                      | `AuditHistory/HistoryFilterBar.jsx:27-37,242`; routed report/export controls                                                                                                                     | Date-filter errors clear on editing and appear only at form level. Apply should replace errors, with date-local feedback. Read-only pages were inventoried, not exhaustively exercised.                                                                                                                                                                                                                                                                           | 11    |
| Authentication                                             | `Auth/AuthView.jsx`; `Auth/components/AuthCard.jsx`                                                                                                                                              | Generic responses and inline feedback are appropriate. Shared required feedback clears on change; password validation/mismatch is live and can disable submit. Align error timing without revealing account existence, changing password policy, or altering session recovery. OTP currently submits automatically on completion; settle the trigger choice before changing that interaction.                                                                     | 10    |

Paths in the workflow table are relative to `frontend/src/`. Source locations are
navigation aids for this inspected revision, not stable API identifiers.

Some forms already provide inline feedback, local-error metadata, success toasts,
required-field accessibility attributes, draft retention and uncertain-save
reconciliation. Reuse these mechanisms. This audit does not conclude that every
form is broken or that all displayed messages are generic.

## Proposed response and ownership approach

Keep `{code, message, fields?}` and existing HTTP semantics. Proposed optional
`fields` shape: a list of `{path, code, message}` issues, where `path` is a list
of public request field names and zero-based row indexes, e.g.
`["tasks", 0, "planned_end"]`. This is a proposal to finalize and verify against
actual submitted payloads in slice 1, not an already implemented contract.
Map indexes using the submitted snapshot and local stable row keys; avoid new
persistent IDs merely for feedback. Keep unmatched/cross-field issues at form
level with their useful text instead of silently losing them.

API validation supplies controlled French messages, never raw Pydantic `input`,
exception context, SQL, tracebacks or inaccessible-resource details. Keep domain
messages close to the existing domain guards; do not create a second business-rule
engine or a status-only message dictionary. Unknown infrastructure responses need
safe, actionable wording, and cannot be presented as a confirmed failed save.

The API client transports the public error; the active form owns rendering and
submission-attempt error state. Shared components supply presentation and existing
busy/dirty semantics. Field validation must be collectable on submit without
native browser popups short-circuiting the agreed feedback. Any failed local
validation blocks the API mutation. Adopt this coherently per form; do not simply
add `noValidate` everywhere and remove validation.

## Implementation slices

Each slice is independently reviewable on the same branch and ends with a separate review-only agent
that did not implement it. Resolve its blocking findings and rerun affected checks
before completing that slice. Implementation requires authorization; approving this
plan does not imply completing every slice at once.

### 1. Public error contract and complete PTA correction flow

**Outcome:** a user submitting invalid PTA metadata sees every detected field
problem and can correct it without losing input; API business explanations remain
visible in the form.

**Seams:** API validation/error schema, RestClient, existing shared form/required
feedback, PTA create/edit and their local mutation handling. Establish field
mapping, visible summary and retained submission errors in a real form. Keep
public authentication errors generic; preserve protected 401/CSRF and obsolete
response handling. Changes to shared feedback must be checked against its current
consumers rather than silently claiming they have all migrated.

**Checks:** multiple invalid fields including non-required constraints; edit without
clearing; resubmit with changed errors; server-only field error; business refusal;
confirmed success; no error toast; input retained; keyboard submit; malformed/network
response and uncertain-save reconciliation; authentication/profile distinction.
Existing invalid PTA values show errors only after Save, without changing the
saved values.
Remove invalid-value-only disabling in the PTA pilot so users can actually
submit for feedback; keep pending/security/options-unavailable disabling.
Use existing `rest-client.test.js`, `BusinessForm.test.jsx`,
`required-field-feedback.test.jsx`, PTA tests and actual API-handler tests.

**Dependency:** none. This is the first recommended implementation slice.

### 2. Activity programming and nested task/subtask editors

**Outcome:** the Agent can locate and correct activity, task and subtask problems
without guessing which row or amount is wrong.

**Seams:** ActivityForm, its submission/draft validators, nested editor state and
activity serializers/normalizers. Store detected issues for the submitted values
instead of deriving visible errors continuously. Keep error identity stable across
row changes. Preserve permissive drafts, strict submission and exact totals.

**Checks:** missing/invalid dates, allocations and weights together; task/subtask
attribution; nested editor reopen and row reorder/removal; no clearing while typing;
corrected resubmit; draft save vs submit; stale version and preserved input.
Pre-existing invalid values show their errors after Save without modifying the
record.
**Dependency:** 1.

**Progress:** Implemented and independently reviewed. Activity, task and
subtask errors now persist until the next submit, server field errors remain
visible, and a saved draft keeps its assigned task/subtask identities when a
submission is rejected. Focused activity and validator tests passed (54
frontend tests; 13 task-hierarchy tests). The database-backed stale-update
test could not run because `TEST_DATABASE_URL` is not configured. The broader
workflow file remains a verification limit: its unrelated fixture run had
four failures outside this slice.

### 3. Planning dialogs and approval actions

**Outcome:** rejected brief creation, assignment, transfer, withdrawal or review
shows its explanation inside the active dialog.

**Seams:** brief/assignment/workflow dialogs, PlanningView mutation error ownership
and corresponding guards. Attribute dates/reasons to fields where possible; keep
cross-resource eligibility explanations at form level. Do not change eligibility.
Replace invalid-value-only submit disabling with submit-time errors; retain
pending/security/options-unavailable guards.

**Checks:** required reasons and transfer dates, missing destination PTA, stale
assignment/version, blocked workflow; dialog remains open; no background-only
feedback or error toast; uncertain request outcome remains protected. Verify
faulty local values make no API call and stored values remain intact.
**Dependencies:** 1; use nested date mapping from 2 where relevant.

**Progress:** Workflow dialogs are implemented and independently reviewed.
Withdrawal, transfer and review dialogs now validate on submit, keep the dialog
open after a correctable rejection, show a summary with inline field feedback,
and preserve public API explanations. Transfer period guidance is shown only
after submission; loading and error options remain distinct. Focused dialog and
workflow checks passed (8 dialog tests and the transfer/withdrawal workflow
checks when run individually). A combined workflow run still has four unrelated
fixture failures in existing project, authentication and partner tests. Brief
creation and assignment dialogs now validate on submit, keep API and local
errors in the active dialog, block invalid mutations, and preserve the
uncertain-save recovery flow. The focused brief, assignment and project checks
pass (7 tests); lint, formatting and diff checks pass, with one pre-existing
hooks warning in AccessProvider.

### 4. Financial request creation, correction and review

**Outcome:** décaissement, virement, additional funding and zero-spending request
forms explain rejected amounts, reasons and decisions in place.

**Seams:** FinancialRequestDetails, financial-requests, request/decision serializers
and domain errors. Reuse existing precise amount checks and local handlers; remove
edit-time error clearing. Include financial-request attachments and failures after
request creation: distinguish a saved request from an unsuccessful attachment.

**Checks:** several field problems, nonpositive/over-limit amounts, return reason,
server refusal and no-self-review denial, corrected request, cancelled/unknown
request outcome, confirmed success and no error toast. Verify locally invalid
values trigger no API call and leave stored financial records unchanged. Preserve
pending-request reconciliation and immutable approved facts.
**Dependency:** 1; can proceed independently of 2-3.

**Progress:** Selected forms were implemented and independently reviewed. Amount, decision and
cancellation forms now validate on submit, keep their feedback while the user
edits, map structured API amount/reason issues locally, and suppress the parent
generic message when the form owns the error. Focused finance checks passed (4
tests); the broader finance file reports 33 passing and one fixture mismatch
that searches for an obsolete action label before the touched form opens.
Funding review and zero-spending declaration/review forms now validate reasons
on submit, keep invalid values in place, show field and form explanations in
the active section, and preserve API business messages without sending an
invalid request. Financial request attachments use an atomic API operation, so
the existing creation form keeps the draft and displays the returned upload
failure in the same form; no separate post-save attachment state is exposed by
the API. The focused zero-spending submission check passes. Existing
finance-suite fixture mismatches remain outside this change: one still targets
an obsolete cancellation label and two projected-action fixtures do not reach
their expected action state.

### 5. Settlement and reversement forms

**Outcome:** confirmations, declarations and corrections identify missing dates,
amounts and reasons before or after API rejection, without duplicate financial writes.

**Seams:** settlement and ReversementSection, their payload validation and server
messages. Include request/review/declaration/correction variants and reversement evidence
uploads, whose fixed error mapping currently loses specific API explanations; retain attached
financial history and distinguish optional documents from mandatory values.

**Checks:** blank confirmation date, amount/date constraints and correction reasons;
several errors together; clear only on submit; API conflict; uncertain settlement
reconciliation; rejection leaves inputs intact and approval rules unchanged.
**Dependencies:** 1 and reusable finance feedback from 4.

**Progress:** External transfer confirmation and reversement declaration forms
now validate dates, correction reasons and confirmations on submit. API and
evidence-upload failures remain in the active dialog, and invalid submissions
do not reach the API. Focused settlement and reversement checks pass (4 tests);
lint, formatting and diff checks pass, with one pre-existing hooks warning in
AccessProvider. Review and correction variants share the same retained form
state.

### 6. Realization, expense corrections and closure

**Outcome:** users understand which task/subtask execution value or closure
prerequisite prevents the attempted operation.

**Seams:** ExecutionOperations, ClosureSection and execution/correction/closure
validation. Keep physical execution and financial execution distinct. Show blocking
business conditions without inventing financial eligibility or editing approvals.
Keep expense-overrun acknowledgements and known closure prerequisites: these are
business information/confirmations, not field errors to erase under submit-only
validation. Realization currently returns the first local failure; collect safe
field problems together.

**Checks:** missing/invalid expense and progress, task/subtask identity, correction
reason, closure blockers, no clearing during edits and preserved uncertain-save
handling. Reuse existing execution and closure workflow tests.
**Dependencies:** 1; share nested identity approach from 2.

### 7. Activity documents and partial-success uploads

**Outcome:** upload, replacement and withdrawal failures are actionable inside the
active form; a saved draft is not presented as though the whole operation failed.

**Seams:** ActivityDocuments and initial create/edit attachment callbacks. Give each
form local error ownership and meaningful API file messages. Preserve upload
reconciliation, access-redaction and object-URL cleanup.

**Checks:** invalid type/size/file, missing reason, upload forbidden, server refusal;
draft saved then upload failed, retry uploads only; no duplicated toast/inline error;
permission loss and late response cannot restore protected previews.
**Dependency:** 1; coordinate shared attachment feedback with 4, without coupling
independent document business rules.

### 8. Projects, partners and task categories

**Outcome:** reference-data forms show errors at the relevant fields and retain
unsaved-change protection when a save is rejected.

**Seams:** Projects, Partners, CategoryCreator and reference API guards. Correct
caught-failure return semantics to BusinessForm. Keep existing partner-save/logo-upload partial-success recovery and retry only
the logo when the partner has already been created. Clear old submission errors on the
next attempt; show precise safe duplicate/invalid-reference messages.

**Checks:** rejected edit remains dirty with values intact; several field errors;
category creation within an activity form does not submit its parent; server
conflict; correction then confirmed save.
**Dependency:** 1.

### 9. Admin invitations/deactivation and personal profile

**Outcome:** Admin and profile forms explain what can be corrected while preserving
account security boundaries. Existing role editing remains disabled.

**Seams:** AccessView, ProfileView and account/profile public error mappings.
Allow submit-time validation of editable invalid values rather than unexplained
invalid-value disabling; keep pending/permission/security disabling intact.

**Checks:** invalid invitation fields together, whitespace names, stale account or
profile, invitation delivery failure vs account creation, eligibility refusal;
unchanged values retained; errors persist during edits; confirmed invitation,
resend/revoke/deactivation/profile successes use meaningful toasts; no role-edit
reactivation.
**Dependency:** 1.

### 10. Authentication timing

**Outcome:** login, OTP, invitation activation and password recovery/reset use the
agreed error lifetime with generic authentication messages. Static password-policy
help may remain, but error validation and invalid-input gates follow submission.

**Seams:** AuthView and shared controls. Decide the OTP submission trigger before
implementation (see open decision below).
Preserve neutral recovery responses, password policy, throttles and
session lifecycle. Do not require a new login journey to standardize errors.

**Checks:** auth errors do not reveal identity or secrets; editing does not clear
errors; the agreed explicit/OTP-completion resubmission replaces them; required fields and
password mismatch are handled at submission; success feedback fits the existing
confirmed transition; protected expiry cleanup remains intact.

Update the password guidance in `docs/design.md` to reflect approved timing;
retain substantive recovery confirmation/next-step instructions alongside success
feedback, and keep credential errors generic.

**Dependency:** 1.

### 11. Filter forms and rollout closeout

**Outcome:** date/search filter forms explain invalid input inline and retain errors
until Apply/resubmission, without mutation-success toasts for ordinary filtering.

**Seams:** HistoryFilterBar and the remaining routed filter/report/export controls.
Date errors belong below the affected inputs with the agreed summary. Read/download
failures stay owned by the visible screen, with access cleanup intact.

**Checks:** inverted date range, edit without error clearing, Apply to revalidate;
read/export failure stays visible and actionable; no form-error toast duplication.

Reconcile the form inventory against routed UI and confirm each in-scope form has
an owner and evidence. Smoke-check read/filter/report/export consumers of the
shared client, and record anything deferred instead of claiming full coverage.
**Dependency:** 1; closeout follows the selected rollout slices.

## One decision before the authentication slice

OTP currently submits when the sixth digit is entered. Recommendation: retain
that established submission trigger, while treating the resulting request as a
submission for error lifetime. Alternatively, require the user to press the
validation button every time. The latter changes the login interaction rather
than just error display. Confirm this choice before slice 10; it does not block
planning or financial slices.

## Evidence, limits and next step

Three independent read-only audits covered planning, execution/finance and the
remaining form families; the coordinating audit traced shared API/client/form
behavior. Searches covered `<form`, `BusinessForm`, `toast.error`, `localError`,
`fields`, native validity and mutation handlers. Actual source and relevant tests
were read; tests were not executed. This is a documentation-only audit: no live
requests, migrations, browser acceptance, runtime suites or production audit.

Most error behavior in the original audit was established from source. Visual
placement, focus/announcement quality, mobile layout and actual service failures
need focused verification during implementation. The OTP choice is deferred to
slice 10. Keep this plan updated after each authorized slice with actual results
and remaining work.

Coverage limit: backend rule tracing sampled actual validation and business-error
paths; it did not enumerate every transfer/withdrawal or financial refusal. The
implementer must trace each migrated form's actual producer before changing copy.

The original plan had a direct new-file and reference review, plus a separate
review-only agent with no actionable findings. The original audit did not change
application code or run runtime suites; implementation evidence is recorded under
the relevant slices.

## Slice 1 progress

Implemented the public `{code, message, fields?}` error contract, safe validation
field normalization, RestClient message preservation and the complete PTA
correction flow. PTA submissions now collect local errors on submit, show a plain
summary and inline field messages, retain entered values while editing, preserve
business refusal messages, and keep stale-version protection. Authentication
responses remain generic except for the profile form.

Follow-up review corrected missing description/unmatched API errors, accessible
error state lost during editing, and constraint messages without limits. Added
PTA correction/resubmission coverage and an HTTP validation-handler/privacy test.
The earlier report of 29 PTA tests was incorrect: the original suite had 11;
after the two regression tests it has 13.

Current focused checks: PTA metadata plus BusinessForm, 15 passed; backend
error-contract tests, 4 passed. The HTTP test stalled in the sandbox and was
interrupted, then passed outside it without database or external service access.
The same independent reviewer cleared these corrections. RestClient's 18 tests
passed in the earlier 31-test PTA/client/shared run. Runtime evidence for slice 2
will be recorded separately.

## Slice 2 progress

Activity, task and subtask errors now retain the submitted values' feedback while
editing. Stable row keys carry API and local field errors into nested editors.
Draft and final-submission requirements remain distinct. API business explanations
remain in the form; nested field messages include their task/subtask context.
The work also adds specific planning-date and allocation explanations at existing
backend guards and human-readable wording criteria to the reusable skill.
Focused verification and independent review results are recorded in slice 2 above.

## Slice 6 progress

Realization editing and activity closure now use submit-only validation. The
realization editor collects its local problems before sending a request, keeps
the draft values unchanged, and places field-specific explanations below the
affected controls while retaining the API error in the form. Closure no longer
uses browser-native blocking: the confirmation requirement is checked on
submission and service failures remain visible in the closure form. Existing
overspending warnings and confirmation rules remain business gates.

Focused verification: realization and closure tests, 19 passed. ESLint and
diff checks passed; formatting was applied to the touched closure component.
The existing full execution-finance suite still has the previously recorded
fixture mismatches and was not treated as evidence for this slice.

## Slice 7 progress

Activity document upload now validates file presence, supported media type and
the 20 MiB limit on submission before calling the API. Upload refusals remain
visible in the upload dialog, while uncertain network/server outcomes retain
the existing reconciliation flow. Document withdrawal now validates its reason
on submission and displays the correction message below that field; API
refusals remain visible in the active dialog. Existing preview/download access
redaction and retry behavior are unchanged.

Focused verification: document and attachment tests, 2 passed (46 skipped by
the name filter). ESLint, Prettier and diff checks passed.

## Slice 8 progress

Category creation, project creation/edit/closure and partner creation/edit now
validate required names and retry-only logo selection on submit, with the
specific message shown below the relevant field. Rejected reference-data saves
keep the modal and its draft values; server failures use the service-level
message for 5xx responses while preserving safe API messages for other errors.
The existing partner-created/logo-retry flow remains intact.

Focused verification: partner tests, 4 passed; project edit and closure retry
tests, 2 passed. ESLint, Prettier and diff checks pass. One unrelated project
screen test still exposes an existing fixture mismatch around the reviewer
choices shape and remains outside this slice’s changes.

## Slice 9 progress

Invitation, partner selection and profile forms now validate editable values on
submission instead of relying on browser blocking or disabling the save action.
Missing names, invalid email addresses and missing partner selections are shown
below their fields; API and account-state errors remain visible in the active
dialog or profile form. Existing role-edit restrictions, deactivation wording,
conflict reload and security-related state handling are unchanged.

Focused verification: access tests, 20 passed and 1 skipped. ESLint, Prettier
and diff checks pass. No dedicated profile test file exists in the repository;
the profile change was checked by source review and linting.

## Slice 10 progress

Les écrans d’authentification (connexion, récupération et réinitialisation du
mot de passe, activation d’invitation et vérification OTP) valident désormais
les saisies au moment de l’envoi. Les erreurs locales apparaissent sous les
champs concernés, restent visibles pendant la correction et sont recalculées au
prochain envoi. Une saisie invalide ne lance aucune requête. Le bouton OTP
conserve l’envoi automatique à la saisie du sixième chiffre, considéré comme un
envoi de formulaire. Les erreurs renvoyées par les appels d’authentification
restent génériques afin de ne pas révéler d’information sur un compte ou un
secret.

Vérification ciblée : tests Auth, 16 réussis. ESLint, Prettier et la vérification
du diff passent. Aucun changement de comportement de session, de nettoyage des
secrets ou de redirection n’a été introduit.

## Slice 11 progress

Les filtres de période de l’historique et de l’explorateur d’activités refusent
les périodes inversées avant de modifier la recherche. Dans l’explorateur,
l’utilisateur choisit les dates puis clique sur « Appliquer »; la recherche ne
change pas pendant la sélection. Le message reste visible jusqu’à une nouvelle
tentative ou une réinitialisation. Les recherches simples gardent leur délai
d’application et ne déclenchent pas de toast pour une opération de lecture.

Vérification ciblée précédente : ESLint, Prettier et `git diff --check` passent.
Un test dédié couvre désormais la sélection, le refus d’une période inversée et
la réapplication d’une période corrigée. Les vérifications finales sont en cours.

## Closeout review progress

La revue de l’inventaire a trouvé trois formulaires de reversement qui
utilisaient encore la validation native du navigateur. Ils utilisent désormais
la validation au submit; l’annulation d’une demande affiche son motif manquant
sous le formulaire et ne lance aucune requête tant que le motif n’est pas
renseigné. Les autres formulaires routés contrôlés utilisent déjà `noValidate`
ou un composant `BusinessForm` avec une validation locale équivalente.

Vérification ciblée après correction : tests reversement, 3 réussis; ESLint
passe avec un avertissement préexistant dans `AccessProvider.jsx`; Prettier et
`git diff --check` passent. Aucun nouveau comportement de rapport ou
d’export n’a été introduit. Les contrôles finaux couvrent aussi les écrans
modifiés liés aux filtres et aux formulaires. La revue indépendante a aussi
trouvé des annonces redondantes dans les formulaires financiers; elles sont
corrigées : le résumé reste générique et le détail n’apparaît qu’au champ
concerné. Le résumé global des vérifications finales est le suivant : Auth 16
tests réussis; accès 20 réussis et 1 ignoré; filtre de période 1 réussi;
reversement 3 réussis; règlement 1 réussi; réalisation 16 réussis. ESLint
réussit avec un avertissement préexistant dans `AccessProvider.jsx`. Les tests
ciblés des retours de déclaration sans dépense et de demande de financement
passent après adaptation des assertions au résumé générique et au détail affiché
au champ.

Les suites plus larges restent non vertes : finances 32 réussis et 2 échecs
(sélecteurs/mock de la fixture de test), workflow planning 10 réussis et 3
échecs, projets/PTA 17 réussis, 4 ignorés et 1 échec, documents 1 échec. Les
échecs de planning/documents portent sur des boutons/cartes attendus que les
sélecteurs ne trouvent pas; ces échecs n’ont pas été comparés au commit de base
et ne sont donc pas classés comme régressions confirmées. Ils empêchent de
considérer les suites globales comme vertes. Le lancement combiné antérieur
interrompu n’est pas compté comme une réussite.
