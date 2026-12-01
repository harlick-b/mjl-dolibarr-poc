# VM authentication readiness — implementation plan

Implemented 2026-12-01. This work follows the approved VM deployment scaffold
on `preprod` and prepares authenticated local rehearsal while the client VM data,
production domain and live email service are unavailable.

## Outcome and boundaries

Make the existing invitation, password, email-code, logout and password-reset
flows work through the VM Nginx/FastAPI/PostgreSQL stack. People open the website
directly by URL. Each approved environment uses its own self-hosted PostgreSQL 17
database and persistent Docker volume; uploaded files remain in PostgreSQL.

The rehearsal uses disposable accounts, documents and a test mailbox. It does
not publish the application, select the final domain, configure a real
certificate, choose the client's live email provider, deploy production or
authorize real client data. Existing Render/Supabase staging remains unchanged.
Completed and independently reviewed production-readiness changes are committed
on `preprod` only.

## Why staging configuration cannot be reused as production

Staging and the future VM installation run the same business application but use
different infrastructure. Staging is limited to demonstration data, connects to
Supabase, receives visitor-address evidence from Cloudflare/Render and sends mail
through Resend. The VM stack uses its own Nginx and private self-hosted PostgreSQL
17. Its production domain, certificate and email provider are not known yet.

The authentication loader deliberately rejects an environment that does not
match its known rules. The slice adds narrow VM rules without weakening the
staging checks.

## Invariants

- Reuse existing accounts, sessions, roles, password and one-time-code behavior.
- Keep FastAPI and PostgreSQL without host ports; browser traffic enters through
  Nginx on the same HTTPS origin as `/api`.
- Trust a visitor address only after Nginx replaces the caller's value and sends
  it over the private Compose network. Never trust generic `X-Forwarded-For`.
- Preserve secure cookies, exact Origin, CSRF, session expiry, resource access
  and abuse limits.
- Keep migrations, ownership provisioning and first-Admin bootstrap as explicit
  operator commands rather than container startup actions.
- Keep preprod and production data, volumes, keys, passwords, certificates and
  accounts separate. Commit no real secret or client data.

## Implementation changes

1. Add a fail-closed VM policy requiring an exact HTTPS address, generated key,
   recognized VM environment, self-hosted database and one email-delivery mode.
   Permit the file mailbox only with an explicit disposable-rehearsal marker.
   Permit existing Resend delivery for real VM environments only if approved.
2. Configure Nginx to replace the application visitor-address header with the
   connection address it sees. Accept it in FastAPI only for VM policies over the
   private gateway path. A future external load balancer requires a new explicit
   trust decision.
3. Wire the VM Compose environment while retaining an intentional authentication-
   off scaffold option. Document separate preprod/production project names,
   volumes and secrets.
4. Run an isolated HTTPS Compose journey with disposable PostgreSQL and mailbox:
   explicit migrations, ownership and Admin bootstrap; invitation, password plus
   email-code login, logout, expiry, reset, CSRF/Origin/cookie checks, visitor-
   address spoofing, private networking, restart persistence and existing staging
   regression checks.
5. Update setup, engineering/security guidance and project status with actual
   evidence. Resolve findings from a separate review-only agent, then commit the
   completed slice on `preprod` without pushing, deploying or changing staging.

## Completion criteria

The exact committed candidate must run the login journey through local VM Nginx
with disposable PostgreSQL data, reject visitor-address spoofing, preserve
staging, pass focused checks and have no unresolved blocking review finding.

Production remains gated on client VM access, the final domain and certificate,
approved live email service and sender, protected off-VM backups with tested
restore, hosting/security approvals, monitoring and a final preproduction
rehearsal.

## Progress and lessons

The disposable HTTPS Compose journey passed the account flows and security checks
listed above using self-hosted PostgreSQL 17. Nine focused policy, address and
endpoint-limit tests, Ruff, formatting, mypy and Compose validation passed. The
existing staging deployment files have no diff. After corrections, the same
independent reviewer found no remaining blocking or medium issue.

Independent review found that a generic private-network check was too broad and
that VM mode initially accepted an external PostgreSQL host. It also found one
global limiter call that still grouped all Nginx visitors. The final candidate
binds visitor-address trust to Nginx's configured application-network address and
requires the Compose `postgres:5432` database seam, with negative tests for both.
The client VM, domain, certificate, email service, backup destination and approvals
remain external inputs for the next slice.
