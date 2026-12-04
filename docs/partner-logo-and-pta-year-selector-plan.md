# Partner logo and PTA year selector

Status: implemented; review findings corrected and focused verification recorded below. These changes are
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
- Remember the last successfully loaded Project/PTA pair separately for Planning
  and Réalisation in namespaced browser storage. Explicit URL links take priority;
  no financial data, filters or drafts are stored. Planning opens the remembered
  PTA by default, with “Tous les PTA” explicitly opening the list; the preference
  survives logout and remains subject to normal authorization checks.

Inspect the shared selection/navigation ownership first, then change the smallest
shared seam used by both pages. Verify current/past/future choices, multiple
cursor pages, missing/empty/error states, Project changes, refresh/Back and role
restrictions. The code audit suggests selection risks; no browser reproduction
is claimed yet.

Selector-memory implementation is now present in the frontend. It stores only
the authorized Project/PTA pair per account and section, keeps explicit URL
choices authoritative, restores Planning through the remembered numeric year,
and exposes the full PTA list for deliberate browsing. The correction pass keeps
denied collection queries observable while redacting their cached data, so users
can recover or cancel a Project switch. Regression checks now wait for loaded
Project options and exercise an actual selection and Activity cursor reset.
Planning coverage includes restoration, the explicit all-PTA list and missing
contexts reached through memory versus explicit links. Final verification is
recorded in project status; browser/staging acceptance is not claimed.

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

## Implementation status

The correction pass bounds the multipart envelope before parsing, authorizes
before reading it, and runs synchronous image/database work in the thread pool.
PNG/JPEG decoding rejects truncated images; safe logo audit contracts are accepted
atomically. Ordinary Partner reads defer image bytes. Replacement/removal use logo
versions, uncertain responses reread current metadata, and creation retains the
Partner ID for logo-only retries. Thumbnail URLs include the version.

Planning and Realization load complete authorized choices. Project changes preserve
an available selected year, otherwise use the calendar-year fallback. Creation
requires a deliberate unused year when the current year is occupied and exposes
retryable loading failures.

Verification on 2026-12-02 uses the isolated candidate in `/tmp/sigre-logo-merge`
on `fix/partner-logo-pta-years`, based on main `244f3415`:

- Focused PostgreSQL test: `pytest -q tests/planning/test_partner_logo.py`, with a
  disposable local database; roles, upload/read, stale deletion, invalid/truncated
  images, oversized envelope, preserved content after rejection and removal.
- Frontend: `vitest run src/pages/Partners/index.test.jsx
  src/helpers/pta-years.test.js src/pages/Planning/pages/pta-metadata.test.jsx
  src/pages/Dashboard/dashboard.test.jsx`. Covers saved-name reconciliation,
  duplicate-free upload retry, complete Realization choices and Project switching.
- Scoped ESLint, Ruff, formatting and `git diff --check`; `vite build` including PWA.
- Independent specification and backend reviewers found no remaining blocking
  findings after the correction pass. Full-suite/production acceptance is not claimed.

Final isolated results: **21 frontend tests passed**, **1 PostgreSQL integration
test passed** (11.63 seconds), scoped ESLint/Ruff/format/diff checks passed, and
production/PWA build passed (existing large chunk warning). The backend command
was `PGCLIENTENCODING=UTF8 TEST_DATABASE_URL=<disposable-local-test-database>
PYTHONPATH=. /tmp/mjl-main-venv/bin/pytest -q tests/planning/test_partner_logo.py`.
The fresh database exercised the single head `0047_partner_logo` and manifest
`1435b093610b08559ff6fb421118d53a40238a2326f028e2c6cc6b7f2a643baa`.
This final run verifies only the isolated Partner-logo/PTA-year candidate; earlier
runs against concurrent Activity migrations do not describe this commit.
Independent specification and standards reviewers inspected the isolated diff.

Concurrent Activity edits and migrations are excluded from this commit and remain
uncommitted in their worktree. Their eventual integration must verify its own
migration head and schema hash. Additional Partner-logo placements remain outside
this slice. Full regression, browser acceptance and production readiness are not
claimed.
