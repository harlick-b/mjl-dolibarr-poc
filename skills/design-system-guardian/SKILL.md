---
name: design-system-guardian
description: Apply an established design system to UI, email or output changes; use for component reuse, reference/component conflicts, visual consistency, responsive behavior and accessibility.
---

# Design system guardian

Locate the project's authoritative design guidance, requirements and component
library before changing a surface. Use its tokens, language and interaction
conventions rather than assuming a framework or brand. For SIGRE/MJL work, read
[the project adaptation](references/sigre.md); skip it in other projects. Other
projects supply their own guidance without inheriting SIGRE paths or policies.

For screenshots or prototype handoffs, use
[visual-reference-review](../visual-reference-review/SKILL.md) for scope, revisions,
approvals, state mapping and rendered comparison. Keep those decisions in one
place. When transferring these skills, include that companion or supply equivalent
handoff guidance; do not silently omit the comparison step.

## Reuse and resolve differences

Inspect existing shared and feature components for the same interaction. Map the
reference element to an existing component/variant, or record that none fits,
before prescribing a new one.
Reuse established behavior and tokens. Component reuse proves ownership, not
visual fit: inspect the variant's geometry, inherited styles and relevant states.

A prototype can contain both outdated components and intentional new proposals.
For significant differences, identify the existing component, the requested visual
or interaction change, its documented basis and impact on other consumers. First
check whether an existing variant already fits. If a genuinely new component, variant or
replacement is needed and not already authorized, present the concrete reuse versus
variant choice to the user before implementing it. Routine reuse and already-settled
adaptations need no repeated approval. Do not ask about every cosmetic difference.

Keep surface-specific changes local or in a scoped variant when shared changes
would affect unrelated screens. If a shared change is authorized, check its affected
consumers. Avoid introducing new component systems or copying prototype/demo logic.
Translate technical wording into the project's product language while preserving
action scope; a label change does not authorize new permissions or API behavior.

## Verify within scope

Use the companion skill for visual and copy review rather than duplicating its
checklist. Choose responsive, keyboard/focus and functional checks for the touched
surface and shared-component risks. Report unverified states and intentional
adaptations. Documentation-only skill maintenance requires instruction/reference
validation, not running the application or generating new design artifacts.
