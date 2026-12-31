---
name: confidence-review-loop
description: Challenge risky plans, architectural uncertainty and verification claims. Use for "are you sure?" reviews, test-quality audits, or planning, running and assessing realistic UI user journeys.
---

# Confidence Review Loop

## When to use

Use this before committing to a risky strategy, broad refactor,
security-sensitive change, or plan the user explicitly asks to challenge. Also
use it to assess whether tests support a claimed user outcome. It complements
test-writing and visual-review workflows; it does not replace either.

## Read first

- Applicable repository instructions and authoritative product requirements
- The proposed plan, decision or verification claim
- Relevant project guidance and evidence for the affected area

For UI journey planning, execution or test audits, read
[Browser verification](references/browser-verification.md). Apply it only to the
requested workflows. For other test audits, choose the public boundary appropriate
to the claim; a unit or API test need not become a browser journey.

## Workflow

1. State the claim, scope and available evidence; distinguish inspected code,
   executed checks and untested assumptions.
2. Search for concrete contradictions and missing evidence. For tests, use the
   static-first strategy below; check requirements independently of implementation
   and fixture setup.
3. Report supported findings with source locations, impact and the smallest
   correction. Separate product defects from test weaknesses and coverage gaps.
4. After authorized corrections, recheck affected evidence. Stop when concrete
   findings are resolved or remaining limits are explicitly reported.

Keep the review proportional to the concrete risk. Do not pursue absolute
certainty, repeat already sufficient checks, or expand implementation to cover
hypothetical risks. The user's latest explicit instruction overrides earlier
plans and this procedure.
An audit authorizes inspection and recommendations, not application fixes or a
new runtime campaign.

## Test strategy: inspect before executing

Read the relevant requirement, setup, exercised boundary, assertions and runner.
A name suggests intent; the structure shows what a test can detect or bypass.
Static inspection can establish missing assertions, duplication or an invalid
expectation without executing anything. It cannot establish a current runtime pass.
Ask what concrete failure could still satisfy an important assertion.

For each important goal, keep a concise record rather than a new test inventory:
`rule/risk → actor and valid starting state → action → observable outcome → existing
coverage and boundary → correction or justified execution`.
Prioritize critical workflows and materially different enforcement paths. Choose
representative recovery and boundary cases; avoid multiplying every role, state,
action and device without a distinct risk. Reuse adequate coverage, and consolidate
duplicates only when the surviving check preserves their useful protection.

### Select the smallest boundary that proves the claim

| Claim | Suitable evidence |
| --- | --- |
| Pure calculation or transformation | Focused unit test with an independently derived expected result |
| Form state, conditional controls, focus or error recovery | Component interaction test; browser check when actual browser behavior matters |
| Authorization, persistence, lifecycle or transaction integrity | API/integration test exercising the real server boundary |
| Navigation, session transitions, visible handoffs or cache updates | Selected connected browser journey |
| Understandability, discoverability or assistive use | Expert inspection and targeted interaction checks; human research for claims about actual users |

These are choices, not quotas. A few connected journeys can complement lower-level
checks without repeating their entire matrix. Keep isolated tests independent;
represent a coherent multi-step goal as one journey with dependent steps.

### Backend integrity and realistic restrictions

Start from states allowed by current rules. Seed valid prerequisites when outside
scope; do not invent impossible persisted states and demand production support
unless corruption recovery is a requirement. Distinguish this from a deliberately
forbidden request: hidden buttons do not protect APIs. Check meaningful server
denials for unauthorized actors, resource scope, stale state or concurrent actions
where these threaten a real invariant.

Check the meaningful response and fresh persisted effect of a mutation; on refusal,
check that protected state did not change. Inspect atomic audit/rollback where that
is the rule at risk, not every table after every operation. Use the project's real
disposable database where constraints, locking, transactions or migrations are the
claim. Mock external services at an explicit boundary; simulated-provider success
is not evidence of the actual client integration. For a justified race test,
coordinate competing operations and inspect the invariant after both complete;
repeated attempts or sleeps alone do not prove concurrency behavior.

### Decide when to run, and when to stop

Plan focused final verification for implemented behavior and mandatory project
gates. Earlier execution is justified to reproduce a concrete uncertainty or guide
a correction, not after every edit. For each proposed run, state the changed risk
or unresolved question it answers. Editorial wording, comments or documentation
usually need static review only. A changed accessible name, selector, layout or
contractual message may justify an affected check; it does not justify replaying
unrelated suites. Keep previous evidence dated and tied to its candidate rather
than presenting it as a fresh run. A later focused pass does not turn a failed,
skipped or interrupted broader run into a pass; retain its actual outcome and scope.

Before changing the app for a failing test, check the requirement, actor/state,
fixture or mock contract, target control, readiness condition and environment.
Classify product defect, test defect, obsolete expectation, environment failure or
unresolved evidence. Correct the responsible layer; do not weaken safeguards, add
speculative abstractions, or redefine expected behavior merely to make a test pass.

After correction, rerun affected checks; broaden only for shared impact or a
concrete remaining risk. Repeated instability calls for diagnosis, not accumulating
waits, retries or exceptions. Stop when supported findings are resolved or bounded,
affected final checks and mandatory gates are satisfied, and no concrete unresolved
risk warrants more execution. A static audit may end with proposed checks unrun;
it does not need a green runtime suite to justify its structural findings.

## Output

Return the bounded conclusion, findings, corrections and remaining evidence gaps
or decisions. Identify the tested source and actual results when available;
passing checks and independent review do not constitute user acceptance.
