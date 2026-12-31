# Browser verification

Use this when planning, running or auditing UI journeys. It applies across
projects and browser tools; project requirements govern the expected behavior.
Select checks for the requested goal and concrete risks, not every possible click.
Apply the parent skill's static-first review and execution decision before starting
a browser. A missing assertion can be identified by reading the test.

## Establish the journey and its boundary

State the actor, starting state, user goal and expected visible result. Read the
requirements before deriving assertions from current code. A changed expectation
needs evidence: adapting the test to current behavior alone does not establish
that behavior is correct.

Describe a meaningful task, including what the person already knows and the
decisions they must make, before reducing it to scripted clicks. Inspect whether
they can **find** the action, **understand** the record and consequences, and
**recover** from a realistic mistake. These are review questions, not three new
tests for every control. Human-like use means goal-directed interaction within
actual permissions and workflow restrictions, not artificial delays, every menu
path or repeated login. Expert inspection can expose a usability concern; scripted
success does not measure a person's understanding.

Pre-authenticated sessions, seeded records and direct URLs can be legitimate
setup for focused checks. Record what they bypass. For a realistic user-journey
claim, enter through the relevant visible navigation, find the intended record
and use the screen's controls. Upstream setup need not be replayed when outside
scope; distinguish that boundary from the journey actually exercised.

## Exercise what the person uses

- Use rendered buttons, links and form controls for in-scope actions. Avoid
  direct mutation APIs, DOM-injected state or forced clicks as substitutes for
  those interactions. API reads may supplement visible evidence.
- Continue naturally between steps. Verify results before any deliberate reload.
  Keep reload/persistence checks separate; an unconditional refresh can conceal
  stale state or broken navigation. Investigate a refresh-dependent result before
  classifying it as a test-harness problem. Do not assume live cross-user updates
  unless the product requires them; test its supported way to retrieve changes.
- Identify the intended record using visible context. For review/approval, inspect
  the relevant amount, reason, applicant or prior decision before acting. A first
  matching row is insufficient when the journey requires distinguishing records.
- When upload usability is in scope, click the visible chooser and handle its
  file-selection event. Verify the selected file and a valid upload/download via
  visible actions. Directly assigning a file input can still test size validation,
  but does not prove the chooser works. Similarly, filling a date field does not
  establish that the calendar navigation works.

## Assert the visible outcome

After a mutation, verify the intended record's displayed result and meaningful
next action or restriction. Modal closure, a toast, an HTTP response or a database
change alone does not establish that the person can continue. Keep persistence
checks as supporting evidence rather than replacing screen assertions.

For rejection, check the explanation, preserved correctable work and recovery
through the visible controls. For response loss, prove the fault occurred, then
inspect the recovered record or understandable uncertainty state before leaving
the page. A missing submit button alone does not prove successful recovery.
Check duplicate protection against the actual submitted record and relevant
requests, rather than inferring it from navigation or an aggregate alone.

Select accessibility checks for the interaction and changed risk: keyboard access,
visible focus, useful labels, dialog focus entry/return, reading order, identifiable
errors and perceivable status feedback. Use the project's accessible patterns;
do not prescribe moving focus after every update. Accessible role/name selectors
and automated scans do not by themselves prove screen-reader usability. Inspect
or exercise the relevant assistive interaction and state what was actually checked.

For a narrow-screen claim, exercise the relevant controls and inspect the rendered
state. Viewport width and overflow assertions are useful but do not establish
touch, keyboard, focus or physical-device usability. Test those when relevant to
the requested risk and name the actual environment.

## Make the evidence trustworthy

Inspect the runner as well as assertions: failed scenarios and unexpected runtime
errors must reach the final failing result/exit status. Preserve artifacts on
failure, and mark dependent steps blocked/skipped instead of reporting cascades
as independent product defects. Do not use a successful wrapper process as proof
that its scenarios passed.

Associate results with the source candidate, test version and run. Preserve enough
evidence to distinguish later runs; avoid silently overwriting the only result.
Report which interactions were executed, simulated, bypassed or only inspected.
Distinguish focused integration checks, continuous UI journeys, viewport checks
and human acceptance. Automated browser clicks are real UI interactions, but are
not a human participant's usability evaluation. If runtime access is unavailable
or not authorized, report a static audit and its limits.

## Supporting guidance

These sources inform the approach; they are optional references, not a requirement
to browse or run a new checklist on every task:

- [Playwright best practices](https://playwright.dev/docs/best-practices): observable behavior and isolated tests.
- [W3C WAI Easy Checks](https://www.w3.org/WAI/test-evaluate/preliminary/): focused keyboard, form and visual checks; a preliminary review is not a complete accessibility evaluation.
- [NN/g Usability Testing 101](https://www.nngroup.com/articles/usability-testing-101/): realistic tasks and observation of human participants, distinct from scripted automation.
