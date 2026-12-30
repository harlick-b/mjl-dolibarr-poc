---
name: design-system-guardian
description: Apply SIGRE's design system to UI, email and output changes; use for visual consistency, responsive behavior, accessibility and affected E2E flows.
---

# Design System Guardian

Read `AGENTS.md`, `docs/business-rules.md`, `docs/design.md` and the applicable
supplied references in `docs/inspiration/` for the surface being changed.
Product rules govern behavior; the design guide owns SIGRE's tokens and component
conventions. The latest explicit user correction takes precedence over a visual
reference. Missing required inspiration blocks only the affected screen.

Before creating a component, inspect the applicable reference, design constraints
and existing shared and feature components for the same interaction. Reuse an
appropriate component and approved tokens; keep surface-specific adjustments
local when a shared change would affect unrelated screens. If a new component is
needed, explain why the existing ones do not fit. Preserve French-first product
language and authorized actions. Resolve visual conflicts according to the project
guides instead of letting library defaults set identity; report any approved
design-rule deviation and its reason.

When a supplied screenshot, mockup or prototype governs the touched surface,
apply [visual-reference-review](../visual-reference-review/SKILL.md) to compare
the actual rendered candidate and relevant states. A documentation-only review
does not require rendering. Check responsive behavior, keyboard/focus behavior
and affected E2E flows as appropriate; report what was checked and any acceptance
or environment gaps. Do not claim visual acceptance from passing functional tests.
