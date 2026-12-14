# Verification history

This is a dated evidence summary, not a production-readiness certificate. Current
capabilities and outstanding failures belong in [project status](project-status.md);
operating instructions belong in the [VM guide](../deploy/vm/README.md).
No runtime checks were repeated for the documentation cleanup.

The removed completed plans and their full command transcripts remain recoverable
from commit `a79a9cce` (for example,
`git show a79a9cce:docs/production-cicd-plan.md`). Temporary `/tmp` harnesses are
not durable repository dependencies. Older results must not be presented as
verification of a later candidate.

## VM configuration and installation package — 2026-12-14

Candidate: `a79a9cce`, migration head `0061_financial_storage`. Independent review
closed the environment-variable leak and missing workflow verification findings.
VM security logging now uses its existing bound of 120 events per minute; staging
retains its environment configuration. No client VM operation occurred.

From `backend/`, with `TEST_DATABASE_URL` selecting disposable PostgreSQL 17:

```text
PYTHONPATH=. .venv/bin/python -m pytest -q tests/core/test_vm_settings.py tests/auth/test_auth_policy.py tests/auth/test_mail_smtp.py tests/auth/test_security_logging.py tests/tasks/test_reviewer_summaries.py tests/execution/test_reminders.py::test_exact_due_cycle_is_deduplicated_and_recipient_only tests/tasks/test_reviewer_summary_workflows.py::test_old_pending_without_notification_is_sent_once_and_stays_pending --tb=short --show-capture=no
53 passed, no skips/deselections, 1 deprecation warning, 24.62s

PYTHONPATH=. .venv/bin/python -m pytest -q /tmp/test_vm_findings_integration.py --tb=short --show-capture=no
2 passed, no skips/deselections, 1 deprecation warning, 10.07s
```

The external harness used fresh migrated databases, real runtime/operator/job
code, and captured SMTP at the transport boundary. It checked startup without
provisioning/mail side effects, context/Admin creation, audit/invitation delivery,
engine disposal on success/error, reminders, summaries and duplicate prevention.
Only the test object's database transport was substituted for a local loopback
port. No production settings bypass was added. The previously unfinished
TestClient case completed outside the sandbox. Disposable databases/container
were removed. These checks do not establish client SMTP or MinIO connectivity.

Ruff/format passed for nine changed production files and the settings tests;
mypy passed for those nine production files. Compose validation passed. The
corrected backend was rebuilt, archived and reloaded with the same image ID:
`sha256:d4c85cd9c5fc2453edb3a798300157711477a7289693baea9ea4c932c9f230e5`.
Gateway: `sha256:8f942958699e06563a18ab5d6b3f6b39e6655b8130e34b6700df62c3546290fc`.
PostgreSQL: `sha256:fa7e2700e906190f900a3c9d47e87f9032cfa38b60d9ac25129a357f85c2da8c`.
Image IDs were transcribed from the local package inventory
`/tmp/mjl-vm-package-final-wzCljl/images.txt`, not inferred from Git history.
That temporary package is not a durable repository dependency.
All three images were `linux/amd64`; archive and source/migration checksums passed.
The network-disabled backend command `python -m AppMain.vm` exited 2 with a safe
Vault-unavailable message before opening a listener. PostgreSQL's local tag
survived removal and offline reload. The archives are local installation evidence,
not a published release or evidence of a live deployment.

## MinIO and restored schema — 2026-12-11

Local real-MinIO rehearsals covered protected Activity documents, Partner logos,
shared/private downloads and financial attachments, immutable versions, outage
rollback, restart persistence and authorization changes during reads. Staging
retains PostgreSQL file bytes. No preprod files required migration.

Restore compatibility was verified at migration head `0061_financial_storage`
using PostgreSQL server/dump/restore 17.11. Candidate was based on `12fd97ce`;
the tested authentication source hash was
`a05eb1bf5ad1d37560a0b4435244a462e1741e02803c765def542ac6b0d5b72a`.
Independent review of the 974-entry schema manifest found 54 equivalent
restored definition changes (48 CHECK casts, five partial-index casts, one CHECK
grouping); no column, function or trigger definition changed.

- Fresh fingerprint: `b1a8d3f852a5fe4679051de49f89aa48652bb3fe8c049374d40536b6c5a97423`.
- Restored fingerprint: `79cdcac4a81d15a06cf470a34192de80e4240875f5679aced972aaf71e125c9b`.
- Restore/negative guard checks: 15 passed; application recovery: 1 passed;
  focused lifecycle/recovery checks: 18 passed, 114 deselected. The full auth
  suite was not run. Each run had the TestClient deprecation warning.

The application recovered seven exact MinIO references (1,105 bytes), ten
authorized downloads and twelve denied downloads, including legacy PostgreSQL
bytes. Missing/corrupt restored objects returned sanitized 503/no-store responses.
Source pause was 1.180s; restore to first protected download was 2.075s. Tiny,
sequential data with no concurrent writers does not establish VM interruption,
production capacity or the four-hour recovery target. Operational combined
backup, retention, monitoring and Vault integration remain pending. Revalidate
both fingerprints after schema changes; never learn them from a live database.

## Inherited verification gaps — 2026-12-10

The repair above `3bd38f07` corrected lint/types and document/report fixtures.
Historical results, not a current CI run:

| Check | Recorded result and unresolved boundary |
| --- | --- |
| Backend document/report/closure/reversement selection | 103 passed, 6 failed; all 64 document/report checks passed. One adjacent date failure subsequently passed alone; five closure failures remained. |
| Frontend unit | 459 passed, 10 failed, 5 skipped; build passed separately. |
| Browser selection | 90 passed, 46 failed, 7 skipped; connected planning journey not run. |
| VM Python tooling | 43 passed, 1 failed, 1 skipped; monitor malformed email raised `HeaderParseError` on Python 3.13. |

The five closure failures concerned required approvals in three declaration
fixtures, an older downgrade guard/head expectation and audit rollback response
handling. Later focused successes do not make these broad runs pass. Reconcile
against the next exact release candidate rather than assuming they remain
identical or silently discarding them.

## Earlier VM safeguards — 2026-12-01/02

Historical environment-based scaffolding verified disposable HTTPS login/OTP,
origin/CSRF/cookies, exact Nginx visitor-address trust, private PostgreSQL,
restricted runtime grants, backup publication and guarded restore. Security
remediation covered 12-character passwords, bounded attempts and retry delays,
error/cache headers, parsed PDF active-content checks and independent monitoring.
Restricted-role authentication/document/finance journeys passed (3 checks);
runtime migration-marker protection passed (3 checks). The implementation
manifest recorded in the old security plan was
`b9c311cde61ab72933dd36f089cbe103c9fbfe656c00af6a5cbbc10b225cfd01`.

Backup/restore accepted a separate empty target, verified bytes/hash and rejected
damaged/populated targets. Monitoring's 21 focused checks included a local TLS
receiver. Installed-systemd slow-backup behavior and client email were not
verified; one host-systemd check was skipped. A password browser check timed out
before the changed assertion. None of these old checks establishes compatibility
with the current Vault-only target or resolves the later failures listed above.
