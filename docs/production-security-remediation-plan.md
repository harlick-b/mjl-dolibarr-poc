# Production security remediation plan

Date: 2026-12-02. Status: reviewed draft; implementation has not started.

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

All implementation steps remain pending. Review establishes a workable plan, not
production acceptance or a guarantee that no further issue will be found.

## References

- [Business rules](business-rules.md)
- [Security requirements](security.md)
- [Engineering guide](engineering.md)
- [Project status](project-status.md)
- [Nginx header inheritance and always behavior](https://nginx.org/en/docs/http/ngx_http_headers_module.html)

Detailed audit evidence from this session is in
`/tmp/mjl-production-security-audit-2026-12-02.txt`; this temporary artifact is not a
durable repository dependency. Findings and acceptance checks are recorded above.
