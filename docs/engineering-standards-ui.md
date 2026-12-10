# UI engineering standard

Project-specific standard for React/Vite JavaScript, TanStack Router/Query,
Tailwind, shadcn/ui and Lucide. The [design guide](design.md) owns visual
tokens and [business rules](business-rules.md) own behavior.

## Ownership and data flow

Router owns navigation and shareable URL state. TanStack Query owns server data,
cache and mutations. React state owns temporary form values, local pagination
and open dialogs. Do not copy Query state into Context or effects. Effects are
for synchronizing external systems and must clean up.

Use feature-owned pages, components and helpers. Reuse existing shared controls
when they represent the same interaction. Do not add generic wrappers or a
second state-management layer for one screen.

## API access and permissions

Use the shared RestClient and `useAPI`/Query helpers. Keep endpoint constants in
the existing data modules and preserve the backend's response and error shape.
Invalidate or update affected queries after a confirmed mutation; a failed
background refresh must not erase a user's draft.

Render only actions the current role and resource state permit. This is a
usability layer: the backend must still authorize every request. Never infer a
permission from a hidden button or from a client-side role flag alone.

## Forms and feedback

Validate controlled business forms on submit. Show all detected field errors in
red help text directly below their fields and a short plain summary above the
form. Do not validate while typing, on blur or when opening an edit form. A
failed validation keeps the form mounted and sends no mutation request. A safe
API field error replaces the corresponding message; unsafe authentication errors
remain generic. Successful mutations use the shared toast pattern; form errors
stay inline.

Labels, controls and errors must be programmatically associated. Use visible
focus, keyboard access, `aria-invalid` and `aria-describedby` where applicable.
Icon-only controls need an accessible name. Preserve entered values after a
failed save and show an explicit pending/disabled state while a request runs.

## Presentation and responsive behavior

Use the approved tokens and French-first, human-readable copy from the design
guide. Do not expose role codes, API wording, implementation notes, generated
commentary or raw exception text. Use ASCII `-` in product strings where the
brand/content rule requires it.

Support narrow screens, browser zoom, forced colors, reduced motion and coarse
pointers. Keep forms mounted during list refreshes. Distinguish loading, empty
and service-error states; do not use fake data or fake cards as loading content.
Print views hide transient navigation while retaining permitted evidence.

## Verification

Focused UI checks should exercise the user-visible outcome: successful save,
submit-time errors, authorization, refresh/cache behavior, keyboard use and
responsive containment. Use isolated data and stable roles/labels rather than
implementation selectors. Report unrun visual, browser or staging acceptance
separately from passing unit checks.
