# Partner logo and PTA year selector — proposed scope

Status: reviewed proposal; implementation awaits user approval. These changes are
separate from the Activity workflow merge. Existing business rules, roles and
approved visual tokens remain unchanged.

## 1. Make PTA year selection predictable

Show only years with an existing, authorized PTA in the Planning and Realization
navigation selectors, newest first. A year with no PTA offers nothing to navigate
to; it belongs in the separate creation form instead.

- Load the complete authorized year choices across cursor pages before selecting
  a default. Keep loading, failure and genuinely empty states distinct. The
  selector's year sorting does not change the API's existing collection order.
- Respect an explicit URL selection. Without one, select the current year if it
  exists, otherwise the nearest past year, otherwise the earliest future year.
- On a Project change, keep the selected year when that Project has it; otherwise
  use the same default rule. Update Project/PTA navigation together so refresh
  and Back restore the selection. Additional loaded options must not reset it.
- An explicitly requested missing year has a clear missing-PTA state; do not
  silently show another year. With no PTA at all, show an empty state and a
  creation action only to existing authorized creators.
- Reset pagination and incompatible Agent selections when their scope changes;
  retain still-applicable filters.
- In PTA creation, allow unused years within the existing supported range. Mark
  existing years as disabled with “PTA déjà créé”. Suggest the current year only
  when unused; otherwise require an explicit unused year selection.

Inspect the shared selection/navigation ownership first, then change the smallest
shared seam used by both pages. Verify current/past/future choices, multiple
cursor pages, missing/empty/error states, Project changes, refresh/Back and role
restrictions. The code audit suggests selection risks; no browser reproduction
is claimed yet.

## 2. Add optional Partner logos

Only the Validateur (`VALIDATEUR_DEFINITIF`) can add, replace or remove a logo,
with the same restriction enforced by the server. Accept PNG and JPEG only.
Existing Partners retain no logo until one is explicitly uploaded.

Proposed delivery:

- Show a contained, fixed-size thumbnail beside the Partner name in its table.
  Keep the readable name and a neutral fallback when no logo is present.
- Suggested additional placements: Partner identity in the Partner portal header
  and the Partner cell in the Projects table. Confirm these placements before
  implementation; do not automatically extend PDFs or emails.
- Reuse existing protected database-backed image delivery and validation seams.
  Proposed maximum: 5 MiB, with bounded upload reads and decoded image dimensions.
  Validate actual PNG/JPEG contents as well as declared type; no SVG or GIF.
- Keep image bytes deferred from ordinary Partner reads; lightweight metadata
  identifies the current logo. Protect delivery by current role/resource scope,
  including Partner-portal ownership, and prohibit persistent authenticated-image
  caching. Revoke temporary browser image URLs when replaced or no longer needed.
- Use a logo-specific expected version/digest for replacement/removal, separate
  from name/description editing. Audit safe metadata, never image bytes; preserve
  historical Partner audit shapes.
- If Partner creation succeeds but upload fails, clearly retain the created
  Partner and offer a logo-only retry. After an uncertain upload result, read
  current metadata before retrying. Never create a duplicate Partner to retry.

Verify role isolation, allowed/rejected types, bounds, no-logo migration,
replacement/removal conflicts, audit safety, protected reads and failed-upload
recovery. Apply the existing API/UI standards and record any necessary adaptation
in the adoption guide; no new storage framework is needed.

## Sequence and review

Implement selector behavior and Partner logos as two separately approved slices.
For each: inspect affected seams, implement focused changes, run relevant tests,
update this plan/status, then have a separate review-only agent independently
inspect requirements, actual diff and test evidence. Resolve blocking findings
before declaring the slice complete. Review does not imply production acceptance.
