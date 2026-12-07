# SIGRE form feedback policy

Approved user decisions, 7 December 2026. This is the target policy for future
form audits and authorized changes; it does not assert that the app complies.
Latest explicit user instructions take precedence.

## Submission and error lifetime

1. Validate only when the user submits, including keyboard submission. Do not
   validate when an edit form opens, on typing or on blur.
2. At each new submission, clear the previous submission's errors and validate
   the current values again. Show all detected field errors together. If local
   field checks fail, keep the form open and do not send the mutation or upload.
3. Display a precise error below each affected field and the persistent summary
   **« Vérifiez les informations saisies. »** above the form. The summary has no
   links to fields. Its generic wording is intentional because the field messages
   supply the correction details. Style field messages as red help text using the
   existing design token; also associate them with the field for accessibility.
4. Errors and the summary remain visible while the user edits, even if a value
   appears corrected. Editing and blur neither clear nor recompute errors; the
   next submission replaces them with the newly detected errors.
5. If local checks pass, submit to the API. Show returned field errors under their
   fields and business refusals inline in the form. When no field is responsible,
   show the specific business explanation at form level. Do not replace useful
   API explanations with the generic validation summary.
6. Rejected validation does not change saved values. A later edit begins from the
   saved values and shows any errors in them only after the user submits again.

Normal successful completion or explicit form dismissal ends that form's error
state. This lifetime does not override protected-state cleanup on session expiry
or account switching. For dynamic task/subtask rows, preserve error-to-row identity
while editing; never let a removed/reordered row's error attach to another row.

## Wording and placement

- Errors are inline, never error toasts for form submissions. Account for the
  global mutation fallback so it does not also emit a toast for a handled error.
- Confirmed success uses a meaningful toast describing the completed action.
  Do not announce success merely because client validation passed.
- Authentication field errors remain generic. Preserve account-enumeration and
  credential-protection behavior; this exception must not make ordinary business
  forms generic.
- Surface deliberately public API messages, including useful business context.
  Keep internal exceptions and infrastructure details private. Unexpected failures
  need safe wording with a truthful next step, not invented business detail.
- For example, **« Le PTA 2028 doit être créé pour ce projet. »** explains a
  business prerequisite. **« La date de fin doit être postérieure ou égale à la
  date de début. »** explains a field correction when that rule actually applies.
  Use the UI's labels, French localization and `-` instead of an em dash.
- Preserve entered values after correctable rejection. Do not automatically
  reload away unsaved work to resolve a conflict. A lost response requires the
  existing outcome check before retrying a potentially completed operation.
- Apply the skill's human-readable wording review to all touched UI and public
  API strings. Prefer « La date de fin doit être égale ou postérieure à la date
  de début. » over « Période invalide », and « Saisissez au maximum 200 caractères. »
  over « La valeur est trop longue ». Keep accents, familiar UI terms and plain
  punctuation; `—` is prohibited in user-facing text.

## Existing seams to inspect

Paths below are relative to the repository root and are starting points, not
proof of behavior. Confirm their current contents before proposing changes.

- `docs/business-rules.md`, `docs/engineering.md`, `docs/security.md` and
  `docs/design.md` own domain, API/UI, security and presentation requirements.
- The existing error contract is `{code, message, fields?}` with stable codes and
  safe French text. Inspect the actual shape and consumers of `fields`; do not
  assume that a complete per-field contract is already implemented.
- `backend/AppMain/asgi.py`: public exception/validation response handlers.
- `frontend/src/helpers/RestClient/index.js`: response parsing and `ApiError`.
- `frontend/src/components/shared/RequiredFieldError.jsx` and
  `frontend/src/components/ui/required-field-feedback.js`: existing field feedback.
- Page mutation handlers, shared controls, localization and the Query/Sonner
  fallback: verify where messages disappear or duplicate. Native required-field
  behavior must be considered when implementing all-errors-on-submit feedback.

Reuse React/Vite JavaScript/JSX, the shared API client and existing UI components.
Follow repository testing/review skills rather than duplicating their procedures.
Session generation checks, CSRF, authorization, protected-data cleanup and
uncertain-save reconciliation remain intact.

## Audit rollout

The intended scope is every form, progressively, beginning with planning
(including activities, tasks and subtasks) and financial requests. An audit should
inventory remaining forms and distinguish inspected from deferred workflows.
Skill creation does not authorize starting that audit or changing the app.
An approved implementation slice should close an actual user correction flow
across API and UI, with evidence for the timing and feedback rules above.
