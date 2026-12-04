# Activity fiche: page layout, signatures and Excel

Status: findings implemented; final database verification blocked by concurrent migration work.
Scope: the seven reviewed findings only. No deployment or workflow changes.
Business choices are settled; the corrections below do not change workflow rules.

## Outcome and approved decisions

- Keep every PDF content element inside the content area, separated from the
  footer on every page. Preserve readable text and complete facts.
- Omit the supporting-documents section entirely when the audience-visible
  document list is empty. Do not print an empty-state heading or placeholder.
- Show page N/total on every PDF page, including the final signature page.
- Internal fiches end with one signature block containing exactly three columns:
  Agent de saisie, Superviseur, Validateur. Each column has its role at the top,
  generous blank space for a handwritten signature, and the person's name below.
- Agent signatory: the Agent who created the Activity takes priority over later
  assignments. If its creator was not an Agent, use the Agent who submitted the
  currently approved Activity revision.
- Supervisor and Validator signatories: the successful reviewers of that same
  currently approved Activity revision. Do not select unrelated financial
  reviewers, unsuccessful reviews, pending amendments or current role holders.
- Internal downloads offer PDF and Excel (.xlsx), using the same information
  and signatories. CSV is excluded: it cannot preserve the requested layout.
- Partner PDFs receive the margin, pagination and empty-documents fixes only.
  They retain their sanitized facts, without internal names or signature blocks.
  No Partner Excel download is added in this slice.

This is a place to sign after printing, not an electronic signature, a new approval
step or a claim that the document has already been signed. Existing eligibility,
financial calculations and approved-revision access rules remain authoritative.

## Existing implementation and constraints

- `backend/app/planning/reports/activity_fiche_pdf.py` renders both audience
  projections. The candidate raises the content boundary and omits empty document
  sections, but oversized table rows still fail. Preserve existing page numbering
  in `_NumberedCanvas` and consecutive section numbers.
- `backend/app/query/activity_fiche.py` assembles approved planning, execution,
  requests, events, document references and actor information. Reuse this source
  for both internal formats; do not derive Excel from PDF text or UI state.
- `backend/app/controllers/activity_fiche.py` and
  `backend/app/webapi/activity_fiche.py` own protected internal delivery.
  Partner delivery has a separate controller and projection.
- Existing annual Excel reports use XlsxWriter. Reuse its established literal-text
  and exact-money protections rather than introduce another spreadsheet library.
- Activity detail uses the existing protected-download component. Extend its
  consumers coherently in Planning and Execution, preserving protected delivery.

Read the current [business rules](business-rules.md),
[engineering guide](engineering.md), [design guide](design.md),
[security guide](security.md) and applicable accepted API/UI standards before
implementation. The existing fiche references remain the visual baseline, with
the user's requested changes taking precedence.

## Implementation sequence

1. **Establish one internal report projection and deterministic signatories.**
   Resolve each name from the exact creator/submission/decision evidence above.
   Use the person's role at the relevant action, not their current account role.
   Preserve historical attribution after reassignment or account deactivation.
   Existing creator contributor kinds distinguish Agent creation from Supervisor/
   Validator brief creation; the revision snapshot records the submitter's role,
   and review decisions record reviewer roles. Use those historical facts.
   Inspect the historical evidence available before selecting any fallback.
   If a name or qualifying actor cannot be established, leave the name line blank
   rather than invent a person or substitute an email. Keep all three columns.
   No new signatory picker or stored signature records are proposed.

2. **Correct PDF flow and add the final signature block.**
   Define an explicit protected footer boundary and give the body a real clearance
   above it; proposed minimum gap is 12 points above the separator. Measure all
   content against that boundary, including long table rows, multi-line names,
   task/subtask descriptions and chronology details. Allow long content to flow
   onto further pages without clipping or shrinking it to fit. Keep section
   headings with their following content and repeat table headers where applicable.
   Conditionally include document references using each audience's filtered list.
   Append the signature block once, after all internal content. Keep its three
   columns together on the final page; use a new final page when the remaining
   space is insufficient. Place it toward the bottom of the content area while
   preserving the footer clearance. Target 35–40 mm of blank signing height,
   with names allowed to wrap. Recount all pages after final layout.

3. **Add the internal Excel rendition and protected delivery.**
   Produce one readable worksheet containing the same sections, exact amounts,
   dates, task/subtask details, chronology, document references and signature names
   as the internal PDF projection. Use deliberate column widths, wrapped text,
   section headings, number formats and the same three-column signing block.
   Configure A4 printing, content margins, print area and page N/total in the
   footer. Size columns to the printable width and use a fixed print scale with
   measured row heights and explicit horizontal page breaks. Do not combine
   fit-to-pages scaling with manual breaks: Excel overrides the breaks in that
   mode. Keep all signature rows together on the final page, inserting a break
   before the block when needed, and verify the result in print preview. Preserve
   readable text and physical signing space at the chosen print scale.
   Excel print pagination can vary by application/printer; PDF remains the fixed
   print layout. Do not promise identical page counts between formats.
   Proposed new route: `GET /api/v1/activities/{identifier}/fiche.xlsx`, alongside
   the unchanged PDF route. Reuse current authorization, coherent snapshot,
   lifecycle checks, safe filenames, private/no-store headers and atomic export
   audit. The existing internal fiche audit records only role/version; extend it
   for both formats with generation time, the included evidence identifiers and
   row counts, output byte count and artifact hash under existing export
   conventions. Capture the source selection coherently and commit the audit
   before delivery; do not assume the existing fiche audit already supplies this
   evidence. Never infer formulas or hyperlinks from user-entered text;
   retain exact XOF values beyond Excel's 15-digit numeric precision as text.

4. **Adapt the current download action.**
   Keep “Fiche récapitulative” in its existing locations and offer “Télécharger
   en PDF” and “Télécharger en Excel (.xlsx)” through the existing menu/control
   conventions. Use the shared client and protected-download lifecycle, localized
   labels, accessible busy states and existing error feedback. Partner actions
   remain PDF-only. No new page is needed.

5. **Update the existing contracts and verification evidence.**
   Amend the output/signature statements in business rules and the fiche section
   in design, record relevant API/UI adaptations in the standards adoption plan,
   and update project status and this plan with actual results and remaining work.
   No database migration is expected; reassess only if historical actor evidence
   proves insufficient for the approved selection rule.

## Focused acceptance checks

- Render short and long internal/Partner PDFs, with no documents, only withdrawn
  or unshared documents, and visible documents. Check absence of empty sections
  and preserve Partner filtering.
- Inspect rendered pages and measured content bounds on every page, including
  long names/descriptions, a row longer than a page, chronology continuations
  and the last page. No footer collisions, lost facts or stranded headings.
- Verify exactly one internal signature block, all three columns on the last
  page, sufficient blank signing space, and correct N/total on every page.
- Check signatories after reassignment, reviewer-created Activities, approved
  amendments, different financial reviewers and role/lifecycle changes. Pending
  and returned revisions must not replace approved signatories.
  Include approved annual transfers and expense corrections, which replace the
  approved revision, and withdrawals, which preserve the preceding approved
  revision. Follow that exact revision rather than the latest decision overall.
- Verify the workbook and PDF projections contain matching information, including
  zero versus unknown amounts and exact large XOF values. Inspect workbook print
  settings, final signature rows, literal user text and protected download headers.
- Use focused disposable-PostgreSQL endpoint checks for authorized delivery,
  denied access and audit. Verify Partner PDFs disclose no new internal identities
  and cannot access the internal Excel route.
- Check both internal UI entry points, keyboard menu use, download/error states
  and cleanup of protected downloads. Inspect the workbook in an available
  spreadsheet viewer; record Microsoft Excel print acceptance as pending if that
  application is unavailable rather than claim it tested.
- Run affected formatting, lint/type checks and targeted existing report/UI tests.
  Record commands and results against the actual candidate. Broaden only for
  concrete adjacent risk; no production audit or unrelated broad benchmark.

## Correction sequence after implementation review

The requirements above remain authoritative. Apply these fixes to the existing
seams; no new workflow, report service or database migration is planned.

1. **Restore working downloads and accurate delivery evidence (finding 1).**
   Both controllers currently send audit fields rejected by `AuthService.audit`,
   so neither format can be delivered successfully. Use the existing protected
   export-evidence path with explicitly validated facts; do not disable its
   allowlist or permit arbitrary nested payloads globally. Preserve source IDs,
   counts, generation time, artifact hash and byte count with bounded validation
   appropriate to the actual selection. Reuse the audit event timestamp where
   appropriate. Keep serialization and audit atomic: failed rendering or audit
   must not deliver a file or leave a successful export record. Preserve locks,
   role/resource checks and Partner isolation. Add focused real-endpoint success
   and rollback checks for both formats before treating the export as working.

2. **Resolve signatures from historical evidence (finding 3).**
   Replace current-account-role checks with creator contribution provenance and
   the approved revision's frozen submitter role. Select the successful reviewers
   of that exact revision. Preserve creator priority after reassignment or role
   change. Unknown names stay blank. Test the adjacent approval/revision cases
   already listed above; do not invent historical facts where evidence is absent.

3. **Make long content readable in both formats (findings 2 and 4).**
   Keep Task and Subtask facts structured in the shared report projection instead
   of forcing an entire hierarchy into one oversized text cell. Show each Task
   followed by clearly indented or labelled Subtasks. A continuation page must
   identify the parent Task; repeat table headings where useful. Preserve existing
   financial meaning: child details must not be added again to Task totals.
   Keep internal and Partner projections independently sanitized.

   In PDF, allow an individual long description to continue across pages as well
   as allowing breaks between Subtasks. Measure titles, names, chronology and
   document details too: fixing only the Task table is insufficient. Wrap long
   words/references without horizontal overflow. Keep section headings with actual
   following content, not just a spacer. Respect the footer boundary on every page.

   In Excel, use separate readable rows for Subtasks and continuation text. Avoid
   merged long-text cells where ordinary wrapped cells suffice; explicitly size
   any remaining merged cells. Split text before spreadsheet cell/row limits or
   printable page height would hide it. Compute page breaks from measured row
   heights at the chosen fixed scale, with readable column widths. Preserve
   literal text, exact XOF, zero versus unknown and the report's actual generation
   timestamp; print-date fields must not impersonate that timestamp.

   **User-visible rule:** more content means more pages or rows, never smaller
   unreadable text, missing text, overlapping elements or a failed download. Do
   not summarize or truncate facts merely to make them fit. Retain the approved
   visual style and use clear French labels, not technical field names.

4. **Position and size the signature area correctly (finding 5).**
   Measure role labels, wrapped names and 35–40 mm of physically printed blank
   signing space. Keep three balanced columns together on the final page. If the
   remaining content area can hold the block, place it toward its bottom; otherwise
   add one final page and position it there above the protected footer zone. Remove
   unconditional signature page breaks. Account for Excel print scale when setting
   the blank height; do not force names into fixed-height boxes. Preserve all three
   columns even when a name is unknown. Partner output has no signature block.

5. **Repair contracts and meaningful regression coverage (findings 6 and 7).**
   Declare the XLSX binary media type in OpenAPI. Update existing endpoint tests
   for omitted empty attachments and the actual validated audit payload. Inject
   renderer failures at the function the controller really calls, for both formats.
   Replace workbook ZIP-only assertions with checks of content, literal values,
   precision, print configuration and signature structure. Verify both internal
   download entry points and denied Partner Excel access. Reuse existing helpers
   and the protected-download lifecycle; no unrelated UI redesign.

6. **Verify the corrected artifacts and record remaining limits.**
   Use minimal disposable examples covering a short fiche, a Task with the maximum
   supported 100 Subtasks, several Tasks spanning pages, a single description
   longer than a page, long unbroken text and maximum permitted person names.
   Derive other input sizes from current validation limits, not arbitrary loads.
   Include long chronology/document details and signatures that just fit or require
   another page. Check first, middle and final Subtasks survive, parent association
   remains clear, and totals are unchanged. Inspect every generated page in the
   representative boundary artifacts, not just extracted text or page counts.
   Temporary visual checks supplement maintained behavioral tests; do not commit
   brittle pixel/spacing assertions as product tests.

   Run focused report, projection, PostgreSQL endpoint, OpenAPI and affected UI
   checks, plus relevant formatting/lint/type checks. Configure tests through the
   existing disposable database procedure, never a shared tenant. Inspect the
   workbook in an available spreadsheet viewer and its print preview; identify
   the application used. If Microsoft Excel is unavailable, explicitly leave its
   print acceptance pending. PDF and Excel need matching facts, not identical
   page counts. Record actual commands, results and tested candidate; update
   project status and applicable standards adaptations without claiming acceptance.

7. **End with independent review.**
   A separate review-only agent that did not implement the corrections inspects
   requirements, actual diff, adjacent behavior and fresh evidence. It must not
   fix its own findings. The implementer resolves accepted findings and returns
   the candidate to the same reviewer. Stop only when blocking findings and
   verification gaps are resolved or explicitly reported as blocked; review does
   not authorize deployment or additional scope.

## Progress and evidence

- [x] Business choices and original plan confirmed.
- [x] Initial implementation exists; independent review identified seven findings.
- [x] Correction plan maps those findings to the existing implementation seams.
- [x] Restore audited delivery and declare the Excel response contract.
- [x] Correct historical signatories and content flow in both formats.
- [x] Correct final-page signature placement and printed dimensions.
- [x] Update regression tests and inspect generated boundary artifacts.
- [x] Obtain independent re-review of the implementation candidate.

### Findings-only correction pass — 2026-12-03

- PDF tables now split using ReportLab's rendered-height handling, including valid
  multiline names. The complete measured signature block stays together near the
  bottom of the final page.
- The real internal projection supplies separate Subtasks, current child spending,
  parent Task references and complete source/signatory identifiers to both formats.
- Excel wraps with measured font widths and explicit line breaks, uses bounded
  continuation rows and height-based page breaks, and fits all four content columns
  on landscape A4. The three signature columns remain together above the footer.
- Complete export identifier lists use the existing protected `Audit.business`
  evidence field, not the 2 KiB scalar metadata column. Its existing bounded storage
  is retained; oversized selections fail explicitly without partial evidence or
  delivery. No migration or new audit subsystem was introduced.
- Stale endpoint assertions and missing execution progress inputs are corrected.
  Coverage now includes actual projection-to-artifact delivery with 500 history
  entries, both formats' role checks/render failure/audit failure, Partner Excel
  denial, literal workbook text and the XLSX OpenAPI response.

Fresh evidence for the current working-tree fiche files:

- `backend/.venv/bin/pytest -q backend/tests/reports/test_activity_fiche_pdf.py
  backend/tests/partner_portal/test_partner_fiche.py`: **9 passed** after final fixes.
- Focused Ruff format/check and `git diff --check`: passed.
- Disposable PostgreSQL run of `tests/reports/test_fiche.py`,
  `tests/reports/test_activity_fiche_pdf.py` and
  `tests/partner_portal/test_partner_fiche.py`: **24 passed, 3 failed** before the
  final assertion/input repairs. The real 500-event PDF/XLSX delivery test passed.
  This is not a final passing endpoint suite.
- The rerun was interrupted by a concurrent migration chain mismatch:
  `0056_cross_year_transfer_dates` references `0055_notification_reviewer_settings`,
  while 0055 declares `0055_notification_reviewers`. The user explicitly left this
  correction to the other ongoing work. Final endpoint, new audit-failure and
  Partner-denial checks remain blocked until that work is coherent; rerun the
  affected suite against its final migration head. No compatibility claim is made
  for 0056 from the earlier run.
- Focused mypy reports five errors in unchanged expense-validation code in
  `authentication.py`; no new errors remain in the fiche code. The broader imported
  graph also has unrelated errors; neither invocation is a passing type gate.
- Generated 100-Subtask/multiline/long-signatory artifacts in
  `/tmp/mjl-fiche-db.pR5GQy`: final PDF and LibreOffice-converted Excel each have
  nine pages, preserve first/last Subtasks and all names, and keep signatures above
  the footer. Final pages were visually inspected. Microsoft Excel-specific print
  acceptance remains pending.
- Separate contract and specification reviewers rechecked accepted fixes and found
  no remaining scoped code blockers. The database verification gap remains open.

Durable lesson: exercise the actual report projection and printed workbook, not
only synthetic renderer inputs; character counts and row indices are not layout
measurements. Review and automated checks are not user acceptance or deployment
authorization.

### Follow-up review fixes — 2026-12-03

- Fixed exact Excel amounts: values beyond Excel's 15-digit numeric precision stay
  uninterrupted text with `F CFA`; signed amounts within that precision remain
  numeric currency cells. Layout measurement no longer changes stored digits.
- Added public-projection signatory tests covering Agent creator priority,
  reviewer-created Activities, approved-revision submitter fallback, changed roles
  and assignments, two approved revisions and a later returned revision.
- Fresh command: `backend/.venv/bin/pytest -q
  backend/tests/reports/test_activity_fiche_pdf.py
  backend/tests/reports/test_fiche_signatories.py
  backend/tests/partner_portal/test_partner_fiche.py` — **12 passed**. The exact-money
  regression failed before the writer fix and passed afterwards. Focused Ruff and
  `mypy --follow-imports=silent backend/app/planning/reports/activity_fiche_xlsx.py`
  passed, as did `git diff --check`.
- Both independent reviewers rechecked these two findings and closed them without
  new scoped findings. No additional business behavior was changed.
- The other work corrected the earlier migration predecessor mismatch. A fresh
  disposable PostgreSQL endpoint/Partner run was interrupted after repeated setup
  errors; it is not a passing run. A diagnostic rerun from `backend` of
  `.venv/bin/pytest -q -x --tb=short --show-capture=no tests/reports/test_fiche.py`
  ended with **1 setup error**: `eligibility_unverified` at
  `authentication.py:339`, where the migrated schema manifest hash is checked.
  This candidate's head is `0057_project_supervisors`. The schema guard and
  migrations remain owned by the concurrent work and were not changed here.
  Final endpoint verification remains open until that mismatch is resolved.

### Format selector and presentation corrections - 2026-12-03

Implemented on `main`: PDF remains the primary action; an adjacent selector
provides PDF and Excel, replacing the standalone Excel button. The PDF removes
section/signature rules and the forced chronology page break. Excel columns are
wider, timestamps use local readable values, and planned dates use `DD/MM/YYYY`.

Review corrections keep download ownership in the mounted Activity control,
using the same protected-download hook as other download buttons. Closing the
menu does not cancel a selected download; leaving the Activity does. Late success
and denied responses after cancellation cannot deliver files or act on the old
page. Chronology introduction flowables stay with the first event, without keeping
all events on one page. Activity and task/subtask planned dates are formatted
consistently without timezone conversion.

Verification of this working-tree candidate:

- `cd frontend && npx vitest run src/pages/Planning/pages/sections/ActivityFicheDownload.test.jsx src/pages/Execution/execution-realization.test.jsx`: **21 passed**.
- `backend/.venv/bin/python -m pytest backend/tests/reports/test_activity_fiche_pdf.py -q`: **10 passed**.
- `cd frontend && npm run build`: passed, with the existing large-chunk warning.
- Targeted ESLint, Prettier and Ruff pass. Cancellation, late-denial, page-boundary
  and workbook-date regressions were observed failing before their fixes.
- Independently reviewed source and rerun focused download/renderer tests: no
  blocking findings. Rendered the short and four-request boundary PDFs; inspected
  the boundary page visually for chronology grouping and line-free signatures.

No API, migration or environment changes. These checks cover the presentation
slice; they do not replace endpoint authorization suites or spreadsheet/browser
visual acceptance. The prior endpoint-run limitations above are not new results.

Prevention: test actual format selection with a deferred response and page exit,
not just menu visibility. Check PDF heading and first-content placement together
at a page boundary, and check date values in the generated workbook. Keep this
coverage at the user-facing export seams rather than duplicating layout internals.

Final arrow styling correction: remove inherited horizontal padding and retain the
shared strong outer border, with one joining edge. Local Chromium rendering using
the current component classes and built stylesheet confirms a 44px target, 16px
icon, zero horizontal padding and a visible continuous outline. Targeted ESLint,
Prettier, frontend build and `git diff --check` pass (build retains its large-chunk
warning). Independent read-only review found no issue in this correction. No new
runtime tests were added for the class-only adjustment.

PDF-only signature follow-up (2026-12-04): removed the numbered “Signatures”
heading. The same three-column signature table remains anchored above the footer
on the last page; Excel retains its heading and formatting. Updated the existing
PDF assertion to require the roles/names and absence of the heading.
`cd backend && .venv/bin/pytest -q tests/reports/test_activity_fiche_pdf.py`:
**10 passed**. No API or data changes.
