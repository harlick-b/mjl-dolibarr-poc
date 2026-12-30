---
name: visual-reference-review
description: Review a rendered interface against supplied screenshots, mockups, or prototypes when visual fidelity matters, including during implementation or a visual audit.
---

# Visual reference review

Compare what a person actually sees with the applicable reference. Use the
project's design rules, product requirements and the user's latest corrections;
a visual example does not grant permissions or override behavior. This skill is
portable: use project-specific guides and existing components where available,
without assuming a framework, brand, language or fixed pixel-perfect target.

## Compare

1. Identify the surface, reference and expected states. Resolve which reference
   is current and note explicit changes to it. Select representative states that
   matter to the request: for example, populated and empty views, an open menu,
   a selected option, a dialog or confirmation. Do not invent unsupported states
   or content from a mockup.
2. Render the actual candidate at a comparable viewport, scale and state when
   feasible. Use safe, authorized data and follow the project’s fixture rules.
   Inspect the reference and rendered result directly, side by side or
   with matched crops. Inspect inherited styles and measure where visual judgment
   alone is uncertain. Functional tests and source inspection are not a visual
   comparison. If the reference, runtime or browser is unavailable, explain what
   was inspected and which comparison remains unverified.
3. Compare hierarchy and composition first, then alignment, spacing, dimensions,
   type size and weight, colors, borders, icons and controls. Check meaningful
   copy for redundancy or unsupported claims against the approved requirements.
   Separate actual mismatches from intentional differences, including responsive
   adaptations and explicit user corrections. Avoid treating invented design
   preferences or a site's sample data as requirements.
4. Inspect the relevant narrow layout and interaction states when the affected
   surface supports them. Check containment, keyboard focus and the states that
   can reveal different styling, such as selected and expanded. A screenshot at
   one width does not prove accessibility or visual behavior at other widths.
5. Report concrete findings with the affected element, observed difference,
   impact and smallest useful correction. Distinguish reference-backed findings
   from suggestions. Fix within the authorized scope, if requested or implied,
   and compare the corrected candidate again; retain required content and behavior.

## Evidence and boundaries

Identify the reference, rendered candidate, viewport and states inspected; provide
screenshots or paths where useful. State any checks not performed. Measurements
support visual judgment, not a universal pixel-perfect mandate. A browser check
or comparison does not replace user acceptance, accessibility testing or backend
verification. Do not introduce unrelated redesigns or claim a review was performed
when only code or a previous candidate was inspected.
