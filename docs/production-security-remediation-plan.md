# Production security remediation plan

Date: 2026-12-02. Status: implemented candidate on `preprod`; independent review
cleared the commit gate and external production gates remain.

## Outcome and scope

Address the production security audit findings and verification gaps, raise the
minimum password length to 12 characters, and complete API/Nginx security-header
coverage. Production readiness is not established by this plan or its review.

The audited candidate is `preprod` commit
`fe7b0b2df90d56d50ddece8b2998523d4e1dff20`. Implementation commits belong on
`preprod`, using an isolated checkout and preserving unrelated work and staging.
Reconcile intervening changes before implementation; do not overwrite the current
rebranding work. This document alone does not authorize deployment, public ingress,
real client data, or changes to the running staging environment.

The scope includes application code, frontend password guidance, VM configuration,
focused tests and operator documentation. PostgreSQL remains self-hosted on the VM;
uploaded files remain in PostgreSQL. No new authentication provider, storage service,
forced password reset, or external backup storage is introduced.

## Invariants

- Preserve server-side role/resource isolation, immutable approvals and audit,
  no-self-validation, exact XOF values and existing session/CSRF protections.
- Database permissions must allow normal authorized workflows while preventing
  runtime credentials from disabling integrity protections.
- Rejected recovery requests retain a neutral response without allocating a new
  per-email counter after endpoint/IP rejection.
- Private responses and documents remain uncached; image-preview restrictions
  survive changes to general headers.
- Password creation/reset requires at least 12 and at most 128 characters, with
  uppercase, lowercase, decimal digit, non-whitespace special character and matching
  confirmation. Preserve current Unicode criteria. Existing passwords remain usable;
  no forced reset is included.

## Current findings and planned changes

### 1. Restrict PostgreSQL runtime permissions — high priority

`compose.vm.yaml` currently passes the PostgreSQL initialization account to the
application. The audit confirmed that this account is a superuser.

Separate runtime credentials from bootstrap/migration ownership. Grant only the
required table and sequence operations; the runtime account must not own protected
objects or have administrative, DDL or TRUNCATE privileges. Account for objects
created by future migrations and explicit operator provisioning steps.

Impact: credentials, provisioning, migration commands, backup duties and restored
ownership/grants must remain consistent. Do not run provisioning at app startup or
change staging database roles as part of this VM slice.

Verify normal authentication and financial/document workflows with the restricted
role, denial of protected mutations and administrative operations, and restore into
a disposable database with correct ownership and grants.

### 2. Password minimum and request-limit correction

The current API policies and frontend guidance use a minimum of eight characters.
Change both to 12 under the invariant above, including invitation acceptance and
password reset. Shared code must remain compatible with local/staging operation;
running staging is not redeployed by this work.

Existing controls to preserve:

| Action | Current limit |
| --- | --- |
| Password login | 10 attempts per email address per 15 minutes |
| Endpoint/IP controls | 120 requests per minute; endpoint and login counters are separate |
| Incorrect email codes | Five attempts, then a ten-minute lock |
| Email-code resend | At least 60 seconds apart, maximum three resends |
| Recovery email | Three per address per ten minutes |
| Recovery IP | 20 requests per minute |

These are request/attempt budgets, not a promise that only failed logins count.
Preserve VM peer-bound client-IP handling so users do not all share Nginx's address.

Stop recovery processing before per-email counter allocation when endpoint/IP
budgets deny the request. Preserve the neutral response and avoid leaking whether
an account exists. Return `Retry-After` on applicable 429 responses using the actual
limiter deadline; do not change neutral recovery responses into account disclosures.
Expired-counter retention remains a separately assessed follow-up unless necessary
to complete this bounded fix.

Verify 11/12-character boundaries, existing composition rules, frontend/API agreement,
existing-password login, simultaneous attempts, limit expiry and OTP behavior. Assert
that rejected distinct recovery addresses do not keep adding database rows.

### 3. Complete API and Nginx response-header coverage

Normal API responses already have `nosniff`, `Referrer-Policy`,
`Permissions-Policy` and, in secure mode, HSTS. Protected responses have no-store.
Frontend pages have CSP and frame protections; previews have a specialized CSP.

Close coverage gaps for unexpected API errors and Nginx-generated API errors.
Remove duplicate HSTS values and define clear header ownership without removing
protection from directly served staging responses. Preserve specialized document
headers, private caching rules and immutable caching only for existing built assets.
Do not indiscriminately add browser-isolation headers or replace preview CSP with
the frontend policy. JSON and HTML do not require identical headers.

Verify actual responses for API success, 401, 403, 422, 429 and unexpected 500;
Nginx 413 and 502; HTML, deep links, assets, document downloads and image previews.
Check header values, duplicate handling, caching and existing browser/PWA behavior.

### 4. Correct PDF active-content validation

The current raw-byte keyword search can miss prohibited features represented by
valid PDF encodings. Replace reliance on that search with bounded inspection of
normalized parsed objects for the prohibited features. Reject unsupported unsafe
documents rather than silently rewriting original evidence.

Impact: some formerly accepted PDFs may be rejected. Keep download-only delivery
for PDFs, existing upload/size/access restrictions and original accepted bytes.
Test ordinary PDFs and encoded/indirect prohibited features, with bounded traversal.
Do not claim parser acceptance proves a document malware-free. Stop for a scope
decision if a reliable solution requires a new sanitization service or architecture.

### 5. Restore VM mail connectivity

The backend currently belongs only to internal Docker networks although the VM
authentication mode uses Resend over outbound HTTPS. Provide the outbound path
needed by the selected mail provider while keeping backend ports private and
PostgreSQL isolated.

Verify disposable connectivity and configuration behavior. Actual mail receipt and
provider-specific configuration depend on the client's provider decision. Do not
introduce a replacement provider based on an assumption.

### 6. Keep backup monitoring independent

Remove the monitor's ordering dependency on the backup service. A long-running
oneshot backup must not delay the monitor for its four-hour timeout. Inspect the
last completed backup while a new backup is being written.

Verify with a deliberately slow fake backup in a disposable systemd environment:
monitoring still runs and can report a stale completed backup. Preserve existing
backup/retention behavior and bounded alert handling.

### 7. Resolve regression gaps and independently review

Audit evidence: authentication coverage had 100 passes and three failures;
document/partner coverage had 21 passes and 16 failures. Some migration tests try
to downgrade through an intentionally irreversible migration. Construct genuine
predecessor schemas for upgrade checks rather than removing the protective guard.

Investigate remaining document access, expected PDF output and export failures
against the approved business rules. Never weaken authorization just to make a
test pass. Record unresolved discrepancies and stop if a business decision is needed.

Run focused affected checks with disposable PostgreSQL, Compose configuration and
the required header/network/systemd checks. Record commands, results, skips and
the exact tested source/artifact. Do not treat a focused pass as completion of an
unfinished broader run. Update this plan and project status as work completes.

End implementation with a separate review-only agent that did not implement it.
The reviewer must inspect requirements, actual changes, surrounding code and test
evidence using filesystem access. The implementer resolves accepted findings and
returns corrections to the same reviewer. Do not declare completion with blocking
findings or verification gaps. Commit production changes on `preprod` only.

## Later production gates and dependencies

- Actual VM/domain, HTTPS certificate/key handling, firewall, public ingress and
  trusted client-address handling require checks on the eventual hosting setup.
- Confirm encryption and key custody for sensitive database files and backups.
- Client must select/approve the email service and supply sender/alert configuration.
- Scan final Python dependencies and container/OS images. The audit's npm production
  dependency scan reported no known vulnerabilities; it does not cover these layers.
- Demonstrate recovery with representative data within four hours. Accepted targets
  are up to 24 hours of lost changes and 30-day retention, subject to disk capacity.
- Backups remain on the VM as requested. They cannot survive loss of that VM/disk;
  a monitor on that VM cannot report a total VM outage. Record this limitation.
- Obtain required hosting/security approvals before sensitive client data use.

## Review record and progress

Independent read-only review: `security_remediation_plan_review`, 2026-12-02.
The reviewer inspected the audited code and plan proposal and found no plan blocker.
Clarifications incorporated here cover prospective password enforcement, actual
limit values, response-header error paths, real retry deadlines, preserved preview
CSP, migration/restore privileges and failed-test reconciliation.

Independent implementation review: `security_remediation_implementation_review`,
2026-12-02. Its first pass found an inaccurate OTP resend-limit wait deadline and
missing restore/migration evidence. The implementation now uses the counter's real
reset time in both login and resend paths, tests migration 0042 round trips and
used-data refusal, and rehearses restore plus restricted/default database grants.
The same reviewer reproduced the final manifest and cleared the implementation
commit gate with no blocking, high or medium finding. The installed-systemd
slow-backup exercise remains the explicit client-VM release gate described below;
review clearance is not production readiness or deployment authorization.

Correction re-review: `session_security_spec_review` and
`session_security_standards_review`, 2026-12-02. They found that the runtime role
could write the Alembic version marker, the password owning documents still said
eight characters, static package lint was overstated as runtime evidence and the
restricted-role application workflow was unproven. The corrected candidate makes
migration history read-only to the application, aligns the owning guides, labels
the static checks accurately and runs existing authentication, document and
financial API journeys through the restricted role. Both reviewers independently
inspected the final diff and manifest and cleared the correction with no remaining
finding.

Implementation completed in one isolated `preprod` candidate. The application now
uses a restricted PostgreSQL runtime role while the owner remains limited to
explicit provisioning and migration commands. Password creation and reset require
12 characters. Recovery limiting stops before new per-address rows are allocated
after an IP or endpoint denial, and applicable 429 responses carry the actual
`Retry-After` delay. API and Nginx errors retain no-store and shared security
headers. Parsed PDF objects are checked for encoded active actions. The backend has
an outbound-only route for the configured mail provider while PostgreSQL remains on
its private network. Backup monitoring no longer waits for the backup job.

The regression reconciliation also added forward migration
`0042_zero_spending_closure`: a completed zero-cost Activity can close only with its
approved, matching no-spending declaration. Activity reports retain current and
withdrawn document names and correction facts. Tests now build genuine predecessor
schemas and preserve the intentional destructive-downgrade guards.

The final implementation source was checked from the isolated `preprod` worktree
based on `fe7b0b2df90d56d50ddece8b2998523d4e1dff20`. The SHA-256 manifest of changed
files excluding this plan and project status is
`b9c311cde61ab72933dd36f089cbe103c9fbfe656c00af6a5cbbc10b225cfd01`.
It is the SHA-256 of the `sha256sum` lines for the byte-sorted changed-file list;
this binds the corrected implementation, tests, operator package and owning guides
to the evidence below.

Final command matrix:

| Check | Command | Result |
| --- | --- | --- |
| Authentication/recovery | `pytest -q tests/auth/test_auth.py tests/auth/test_auth_policy.py tests/auth/test_client_address.py tests/auth/test_recovery.py` | 60 passed against disposable PostgreSQL 17 |
| Restricted-role application workflows | `MJL_TEST_DATABASE_ROLE=runtime pytest -q tests/auth/test_auth.py::test_full_http_journey_requires_otp_and_revokes_old_session tests/execution/test_documents.py::test_optional_attachment_upload_list_and_guarded_download tests/execution/test_zero_spending.py::test_agent_declares_zero_distinct_reviewers_approve_and_agent_closes` | 3 passed against disposable PostgreSQL 17; application connections used the provisioned runtime role |
| Retry and migration corrections | `pytest -q tests/auth/test_recovery.py::test_otp_resend_limit_reports_the_counter_reset_deadline tests/execution/test_closure.py::test_zero_spending_closure_migration_round_trips_clean_predecessor tests/reports/test_annual_export.py::test_used_zero_spending_closure_refuses_destructive_downgrade` | 4 passed |
| Documents/partner access | `pytest -q tests/execution/test_documents.py tests/partner_portal/test_partner_documents.py` | 38 passed |
| API/frontend headers | `pytest -q tests/core/test_frontend.py` | 3 passed |
| Backup monitor | `python3 -m unittest scripts/tests/test_vm_backup_monitor.py` | 21 passed; one host-systemd check skipped |
| VM package lint | `scripts/tests/test-vm-security-package.sh`, `test-vm-database-roles-package.sh`, `test-vm-backup-package.sh`, `test-vm-backup-monitor-package.sh` | all four passed; grep-based checks are static package lint, not runtime evidence |
| Backend static checks | `ruff check app tests migrations/versions/0042_zero_spending_closure.py`; `ruff format --check ...`; `mypy app AppMain` | passed; 306 formatted files and 174 typed source files |
| Frontend affected files | `eslint` and `prettier --check` on `AuthView.jsx`, `auth.test.jsx` and `navigation-transitions.spec.js`; `npm run test:unit -- --run src/features/auth/auth.test.jsx` | passed; 15 tests |
| Compose | `docker compose ... config --quiet`, image builds and disposable stack checks | passed; migration 0042, restricted `mjl_app`, private PostgreSQL and backend outbound route verified |
| Backup/restore | `scripts/vm-backup.sh --config ...`; `scripts/vm-restore.sh --config ... --target-database mjl_restore_security_review`; runtime SQL probes after `database-provision` | backup passed; restore completed in one second; CRUD/default grants passed; CREATE, TRUNCATE and ALTER denied |

Correction verification ran `pytest -q tests/core/test_database.py` against
disposable PostgreSQL 17: **3 passed**. The focused runtime-role check proved that
the account can read but cannot insert, update or delete `alembic_version`, while
retaining ordinary DML on a table created by the migration owner through default
privileges. Operators run migrations first and rerun `database-provision`
afterward so this table-specific restriction is reapplied.

Actual HTTPS checks covered the app shell, a deep link, readiness, Nginx 413 and
502 responses and their cache/security headers. The production frontend build
passed with its existing large-chunk warning. A focused Playwright password test
did not reach the password screen and timed out before the changed assertion; the
unit/API boundary is covered, but this browser-route issue remains recorded rather
than presented as a pass.

The slow-backup systemd exercise is an unresolved **client-VM release gate**. This
environment has systemd tools but no usable system bus, so only the unit dependency
and package checks ran. Before deployment, run the real installed monitor while a
deliberately slow disposable backup is active and confirm that it still reports the
last completed backup. The client's real mail provider, VM, domain, certificate and
firewall checks also remain external gates. A disposable restore passed here; a
representative-data restore timed against the four-hour target remains a client-VM
gate. This work and its review do not authorize deployment, public access or
sensitive client data.

## References

- [Business rules](business-rules.md)
- [Security requirements](security.md)
- [Engineering guide](engineering.md)
- [Project status](project-status.md)
- [Nginx header inheritance and always behavior](https://nginx.org/en/docs/http/ngx_http_headers_module.html)

Detailed audit evidence from this session is in
`/tmp/mjl-production-security-audit-2026-12-02.txt`; this temporary artifact is not a
durable repository dependency. Findings and acceptance checks are recorded above.
