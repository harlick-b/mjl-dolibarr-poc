---
name: visual-reference-review
description: Interpret visual handoffs and compare rendered UI with screenshots, HTML prototypes or inspiration-folder references; use for reference-driven implementation, visual mismatch reviews and redundant UI copy.
---

# Visual reference review

Use scoped visual evidence to reproduce the intended experience without inventing
behavior. This methodology is independent of framework, brand and design system;
load the project's authoritative requirements, design guidance and user decisions.

## Responsibilities and stage

Online Work owns visual design and exploration from the documentation and user
explanations available to it. It cannot verify components in a codebase it cannot
access. Local Codex owns codebase analysis, component reuse, functional validation,
implementation and testing. Neither a prototype nor an implementation test grants
user approval. These responsibilities also apply when the tools have other names.

Keep exploration flexible: sketches and experiments do not need an exhaustive
state inventory or approval ledger. At implementation handoff, require enough
structure to identify what to reproduce and how to reach it. Reuse existing
metadata or concise handoff notes rather than introducing a parallel registry.
Apply this incrementally to the requested area, not the prototype's entire history.

## Establish the reference before coding or comparing

Distinguish three independent facts:

- **Prototype version:** identifies a whole HTML artifact/build; its sections may
  originate from different design stages.
- **Visual reference revision:** identifies a particular screen, region or state
  and what earlier reference it replaces, where known.
- **Explicit approval:** a user decision about specified scope or behavior. A new
  artifact, higher revision or announcement of new visuals is not blanket approval.

Read available embedded reference metadata and inspect the actual image/HTML.
Filenames suggest states; verify their meaning. The user's announcement establishes
which area is relevant. Background pages and surrounding prototype content remain
context unless included. Preserve partial references such as “header only.”

A lightweight embedded index and stable element attributes can supply the handoff.
Use the producer's existing format; no fixed schema or versioning framework is
required. Capture the following information where it matters to reproduction:

| Information | Purpose |
| --- | --- |
| Visual identifier, revision and prototype version | Locate the intended reference without assuming the whole prototype is current |
| Included region and exclusions | Separate the requested change from background context |
| Screenshot, HTML selector/state locator and viewport | Associate the image with the relevant rendered state |
| Role/context, starting conditions, action and visible result | Reproduce filters, expanded controls, unsaved changes or read-only views |
| Direct state link or concise reset/navigation steps | Reach the same state reliably |
| Explicit decisions, significant component changes and unresolved differences | Preserve approval scope and expose decisions still needed |

Unknown history can remain unknown. Missing metadata alone does not block work:
extract an equivalent compact mapping from the artifacts and conversation. Ask
only when a material ambiguity remains. Identify screenshot/prototype revision
mismatches; do not choose by timestamp alone. Treat sample records, counts and
prototype logic as illustrative, not requirements or production implementation.

Resolve material conflicts through explicit user decisions and authoritative
project documentation. Describe the concrete difference and its effect when those
sources do not settle it; pause only dependent work. Record justified adaptations
without asking again about settled decisions. Do not silently substitute a new
layout or import a prototype component that conflicts with the approved system.

## Compare the scoped result

1. Map each relevant reference to the application screen, state and action before
   implementation. Include materially different editable/read-only and changed/
   unchanged states. Use a short list in the existing plan or review; mark states
   compared, excluded with a reason, or unverified. Do not inventory unrelated UI.
2. When feasible, render the prototype state and application at comparable viewport,
   scale, role, filters and selection. Use safe fixtures and identify differences
   affecting density. Inspect both images directly; consult DOM/computed styles
   when measurements help. A screenshot-producing test is not a visual comparison.
   If rendering is unavailable, report source-only findings and the visual gap.
3. Compare composition and hierarchy before details: added bands, counters, cards,
   footers and explanations need a user purpose and appropriate placement. Then
   inspect spacing, typography, controls and selected states against project tokens.
   Review visible copy from all sources, including API catalogues. Remove redundancy
   without losing meaningful reasons, scope distinctions or explicit-choice feedback.
4. Inspect relevant narrow layouts and interaction states: containment, scrolling,
   keyboard/focus behavior and reachable actions. A desktop screenshot does not
   establish mobile behavior or accessibility. Reuse actual functional checks for
   affected workflows; keep their results separate from visual evidence.
5. Report concrete differences, impact and smallest corrections; distinguish findings
   from suggestions and approved adaptations. Fix only within authorized scope and
   compare affected states again. A review may finish with outstanding findings,
   but visual completion requires relevant gaps to be resolved or explicitly accepted.

Identify the compared candidate, references, states and limitations in the existing
report/plan. Keep evidence proportional; no separate report per screenshot. Review
and passing tests do not establish user acceptance or production readiness.
