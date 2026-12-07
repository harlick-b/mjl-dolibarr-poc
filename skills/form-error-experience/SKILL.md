---
name: form-error-experience
description: Audit form validation and API error presentation, plan improvements, or implement an approved slice of form feedback. Use when users cannot understand or recover from rejected submissions or when standardizing form errors across workflows.
---

# Form error experience

Make rejected submissions understandable and recoverable: identify the affected
input or business condition, preserve correctable work, and explain the available
next action. Trace actual API responses through the client to the visible form;
a useful backend message is ineffective if the UI replaces or drops it.

## Establish scope and project policy

Read applicable repository instructions and current product requirements. For
SIGRE/MJL, load [the project reference](references/sigre.md) before auditing or
changing forms. In another project, establish its own validation timing, feedback
placement, language and authentication exceptions; do not inherit SIGRE choices.
The reference records desired behavior, not proof of current implementation.

Choose the requested mode:

- **Audit and plan:** inspect and report; do not edit application code. Creating
  or reviewing this skill alone does not authorize an application audit.
- **Implementation:** apply only the approved workflow slice, following the
  project's implementation and independent-review procedures.

Reuse existing form controls, API client, localization and feedback components.
This skill does not prescribe a new form library, error framework or rewrite.

## Trace the rejection path

For each in-scope form, inspect its reachable screen/dialog, submit handler,
client-side checks, API validation and business refusals, response serialization,
client parsing, local rendering and global error fallback. Include native browser
validation and nested/repeated rows; these can prevent submission or point errors
at the wrong item even when the shared helper looks correct.

Distinguish field validation, business refusal, stale state, access/session loss,
rate limits, and uncertain network/server outcomes. Establish whether an API
message is deliberately public and safe. Preserve meaningful public messages;
raw exception text, proxy HTML, credentials and inaccessible resource details
must not become user-facing feedback. Authentication disclosure rules still apply.

Collect field problems that can safely be evaluated together. Do not promise all
possible business errors in a single response: authorization and malformed input
may prevent later checks. Keep server validation authoritative.

Errors must identify the current form and correct row using its visible labels.
If a server error cannot be mapped to a field, keep its useful explanation at
form level instead of dropping it or guessing a target. Associate field feedback
with controls for assistive technology and make form feedback perceivable without
relying on color, while respecting the project's focus and summary policy. Show
each field error as readable help text immediately below that field, styled in
red with the project's existing error token; keep a visible, unlinked summary
when the project requires one.

Run client field checks only on submission, including keyboard submission. Do
not validate when an edit form opens, as someone types, or when they leave a
field. Collect the errors for the current values together. If any client
validation fails, keep the form open and do not call its mutation or upload API.
When those checks pass, submit and map safe API field errors back to the affected
fields. Backend validation remains authoritative for direct requests and
conditions that may have changed.

Preserve user input after correctable rejection. Session expiry and account
switch must still clear/mask protected data according to the security contract.
A failed validation must not change persisted values. When an existing record is
edited again, load its saved values; show errors in those values only after the
next submission attempt.
A missing response is not proof of rollback: preserve existing reconciliation and
duplicate-submission protections before offering a retry. Distinguish actual
failure from unknown outcome in both wording and available actions.

## Write messages for people

Review every added or changed user-facing string, including API messages, as a
sentence addressed to someone who knows the screen but not the code. Use the
screen's field names and ordinary words. State the problem and, when known, the
specific correction or next action. Include the actual limit or relevant period
when it is safely available. Keep the message short enough to read beside a field.
Avoid error codes, implementation jargon, inflated politeness, stock introductions,
and decorative punctuation. Use a plain hyphen instead of an em dash. Never invent
a cause or claim that nothing was saved when the result is uncertain. Authentication
privacy and deliberately generic summaries remain exceptions to detailed copy.

Before completing a slice, read its messages together with their field labels.
Check that a reader can tell what to correct without consulting documentation;
include this wording check in the independent review. This is a review criterion,
not a claim that a word blacklist can guarantee readable copy.

## Audit and plan output

Report inspected workflows and coverage limits. For each concrete finding, give
source locations, the triggering condition, what the user currently sees, why
recovery is difficult, and the smallest correction. Distinguish code inspection
from observed/tested behavior. Include forms already meeting the policy rather
than assuming every form is broken.

Plan coherent slices across API and UI, prioritizing demonstrated user blockers
and shared causes. For each slice state its user outcome, affected seams,
dependencies, compatibility/security constraints and focused verification.
A shared-client change needs checks of other consumers and global fallbacks.
Flag real product decisions; avoid introducing new business rules to improve copy.
Stop after the requested audit/plan unless implementation is also authorized.

## Implement and verify

Keep one owner for each validation rule and feedback state where practical;
client checks improve usability but never replace server checks. Preserve status
codes and stable error codes, and update producers/consumers together when the
approved response contract changes. Prefer existing seams over parallel handlers.

Verify a rejected submission with multiple errors, correction and resubmission,
a meaningful API business refusal, input preservation and success feedback. Cover
nested fields, authentication exceptions, unknown outcomes and duplicate feedback
where the touched workflow exposes those risks. Verify the project's exact
editing/clearing timing, keyboard submission, no API mutation after failed client
validation, and accessible field associations.
Use existing meaningful tests; do not write tests that merely repeat wording or
implementation structure. Record executed checks and limits, and follow the
project's independent-review gate. Do not claim full-app coverage from one form.
