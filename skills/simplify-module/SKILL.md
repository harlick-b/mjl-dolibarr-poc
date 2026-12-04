---
name: simplify-module
description: Inspect projects for API data, UI logic and code structure simplification; implement selected module cleanups or guide new code toward clear ownership and maintainability while preserving behavior and the domain model.
---

# Simplify module

Make code easier for its author, future readers and contributors to understand
and change. Smaller responses, less duplication and reduced exposure are useful
outcomes, not substitutes for understandable code. Follow the project's approved
domain model, product vision and engineering conventions.

## Choose the scope

- **Project inspection:** map modules and rank evidence-backed opportunities.
  Inspection produces proposals, not authorization to rewrite the project.
- **Selected module cleanup:** implement the authorized coherent change across
  its producers and consumers, then verify preserved behavior.
- **New or touched code:** apply the same reasoning within the current task to
  prevent unnecessary state, data and abstractions from accumulating. Do not
  turn an ordinary feature into an unrelated cleanup campaign.

Read the repository instructions and relevant requirements first. For MJL, use
[the local adaptation](references/mjl.md). In another project, discover its own
guides; MJL's architecture and business rules are not universal requirements.

## Understand before simplifying

Describe the module's purpose in domain language, its inputs and outputs, who
owns its rules and state, and the workflows that depend on it. Trace relevant
data from storage or computation through the API to actual consumers. Include
exports, notifications, background tasks, audit, other callers and dynamic uses
where applicable. A missing UI search result is a lead, not proof of disuse.

Inspect current worktree changes before editing. Keep ongoing work intact and
use the project's branch policy. Work in bounded modules that can evolve
independently; a live project does not require a complete rewrite to improve.

## Investigate all three areas

| Area | Look for | Decision criteria |
| --- | --- | --- |
| API data | Unused fields, repeated facts, internal identifiers, broad snapshots | Establish each field's consumer and purpose. Keep identifiers needed for routing, commands, concurrency or approved history. Separate public projections from internal evidence. |
| UI logic | Duplicate server state, unnecessary effects, repeated calculations, scattered decisions | Identify one owner for each fact. Derive display values from available facts when semantics are equivalent. Keep temporary drafts distinct from refreshed server state. |
| Code structure | Dead code, repeated logic, needless wrappers, unclear names, scattered responsibilities | Prefer domain names and direct control flow. Group coherent responsibilities. Share logic when its meaning and reasons to change are shared, not merely because syntax resembles other code. |

For UI derivation, verify that the inputs are complete and sufficiently current.
For example, `hasDocuments` can come from a complete list; an empty filtered or
paginated page cannot establish that no documents exist. Permissions, financial
rules, workflow eligibility and facts requiring unavailable data remain
server-owned. UI calculations never become authorization.

Check what actually leaves the API: declared schemas may be bypassed by manually
constructed responses. Follow list, detail and mutation paths, including replay
paths when present. Keep response headers and links intact. Hiding a field does
not itself remove database reads, computations or internal duplication; report
these as different gains. Call a removal a security improvement only when a
concrete exposure risk is established.

Examples are inspiration, not architecture mandates. Add a helper or layer only
when it demonstrably makes the module easier to understand or maintain. Retain
useful duplication when abstraction would obscure differing business meanings.
Use comments for non-obvious reasons and constraints, not to narrate confusing
control flow. Leaving already-clear code alone is a valid finding.

## Propose coherent changes

For each worthwhile candidate, record briefly:

- Problem and source locations, including the affected workflow.
- Smallest useful change and what becomes easier to understand or maintain.
- Behavior to preserve, dependencies and verification needed.
- Expected benefit, effort, risk and unresolved evidence.

Rank by demonstrated reader/maintenance burden, unnecessary exposure and
recurrence, balanced against effort and behavior risk. Do not rank by lines or
fields removed. Group related producers and consumers into a module change
instead of creating a separate slice per field. State inspected coverage and
unknowns; a partial inspection is not a whole-project verdict.

Follow existing conventions rather than opening a standards debate. If a real
contradiction blocks the authorized change, explain it with evidence and seek
the necessary decision. Reuse existing review and security procedures when
applicable; do not duplicate their checklists here.

## Implement and verify the selected scope

Use existing seams and preserve features. Update actual consumers, test helpers
and fixtures affected by the contract, including indirect uses. A fixture that
still supplies removed fields can conceal a regression.

Choose checks that establish workflow outcomes and the real response boundary:
retained names, actions, links, errors and adjacent handoffs as applicable, as
well as intended omissions. Serializer-only assertions do not prove that a
route applies that serializer. Use existing meaningful tests where possible;
avoid tests that merely repeat the implementation. Follow repository review
gates and return concrete fixes to the reviewer.

Finish with the change, demonstrated benefit, checks actually run and remaining
limits. Distinguish inspected evidence from tested behavior. Record progress in
the existing plan if there is one, without creating redundant closure documents.
Stop at the authorized module boundary.

## Carry lessons forward

When a mistake recurs or reveals a durable trap, capture its cause and a
decision rule that prevents it. Put project-specific facts in local guidance;
promote only transferable lessons into this skill. Replace superseded guidance
instead of accumulating rules. The aim is clearer future code, not a growing
catalog of hypothetical exceptions.
