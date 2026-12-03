# VM authentication readiness — implementation plan

Drafted 2026-12-01. Implementation has not started. This plan follows the
approved VM deployment scaffold on `preprod` and prepares authenticated local
rehearsal while the client VM data, production domain and live email service are
still unavailable.

## Outcome and boundaries

Make the existing invitation, password, email-code, logout and password-reset
flows work through the VM Nginx/FastAPI/PostgreSQL stack. People will open the
website directly by URL. Each approved environment uses its own self-hosted
PostgreSQL 17 database and persistent Docker volume; uploaded files continue to
be stored in PostgreSQL.

This slice uses disposable accounts, documents and a test mailbox. It does not
publish the application, select the final domain, configure a real certificate,
choose the client's live email provider, perform a production deployment or
authorize real client data. Existing Render/Supabase staging remains unchanged.
Completed and independently reviewed production-readiness changes are committed
on `preprod` only.

## Why the working staging configuration cannot be reused as production

Staging and the future VM installation run the same business application, but
they enter through different infrastructure:

- staging is explicitly limited to non-sensitive demonstration data;
- staging connects to Supabase and expects encrypted provider database settings;
- staging receives visitor-address evidence from Cloudflare/Render;
- staging currently sends email through Resend;
- the VM stack uses a private, self-hosted PostgreSQL 17 container and its own
  Nginx front door;
- the production domain, certificate and email provider are not known yet.

The existing authentication loader deliberately rejects an environment that does
not match its known local, staging or isolated-test rules. This fail-closed
behavior prevents a staging setting or caller-supplied proxy header from silently
becoming a production trust rule. The slice adds the narrow VM rules instead of
weakening the staging checks.

## Invariants

- Reuse the existing application-managed accounts, sessions, roles, password and
  one-time-code behavior. Do not introduce LDAP, SSO or a second account system.
- Keep FastAPI and PostgreSQL without host ports. Browser traffic enters through
  Nginx on the same HTTPS origin as `/api`.
- Trust a visitor address only when Nginx has replaced the incoming value and the
  request reaches FastAPI over the private Compose network. Never trust generic
  caller-controlled `X-Forwarded-For` values.
- Keep secure cookie, exact Origin, CSRF, session expiry, account/resource access
  and existing abuse-limit behavior.
- Keep migrations, ownership-context provisioning and first-Admin bootstrap as
  deliberate operator commands. Container startup must not run them.
- Keep preprod and production databases, Docker volumes, authentication keys,
  passwords, certificates and accounts separate.
- No real credential, certificate, test mailbox contents or client data enters
  Git or a container image.

## Implementation changes

### 1. Add a fail-closed VM authentication policy

Extend the existing authentication policy loader with a VM mode rather than
copying the authentication system. Require:

- an exact HTTPS application address;
- a strong generated authentication key;
- the expected VM environment name;
- the self-hosted PostgreSQL database name used by that environment;
- exactly one allowed email-delivery configuration.

Support the existing file mailbox only for an explicitly disposable VM rehearsal.
For a real VM environment, use the existing Resend delivery only if the client
approves Resend. If the client chooses another email system, add that one provider
in a later authorized slice after receiving its protocol and credentials; do not
add an unused generic email framework now.

Preserve the strict application schema, migration and lifecycle checks for self-hosted
PostgreSQL. Do not grant the VM policy the Supabase metadata exceptions used by
staging.

Expected seams: `backend/app/auth/policy.py`, focused policy/lifecycle tests and
the VM environment example. No UI, business workflow or database-schema change is
expected.

### 2. Pass and accept the visitor address safely

Configure VM Nginx to discard any visitor-address header supplied by the browser
and set one application-specific header from the connection address Nginx sees.
Extend the backend address helper to accept that header only for the VM policy and
only when the direct caller is the private Nginx gateway. Other policies retain
their current behavior.

Because the client says users will open the VM website directly, Nginx's observed
address is the current approved source. If the client later adds a load balancer,
VPN gateway or security portal, its exact trusted address contract must be added
before enabling it; do not trust a new forwarding chain automatically.

Expected seams: `frontend/nginx.vm.conf`,
`backend/app/auth/client_address.py` and focused address/abuse-limit tests.

### 3. Configure the Compose rehearsal

Replace the scaffold's hard-coded authentication-off setting with explicit,
required VM authentication inputs while preserving a deliberate scaffold/off
choice when needed. Continue to use PostgreSQL 17 with its project-specific named
volume. Add no public port beyond the existing loopback Nginx binding.

Document separate preprod and production environment files and Compose project
names. The disposable rehearsal uses a temporary certificate, a disposable
database volume, a generated key and the test mailbox. Secrets remain in ignored
local files or runtime mounts.

Expected seams: `compose.vm.yaml`, `.env.vm.example`, `README.md` and, only if a
clean separation is needed, one small rehearsal Compose override.

### 4. Verify the authenticated journey

Build the exact candidate and start an isolated stack with disposable PostgreSQL,
a temporary HTTPS certificate and the test mailbox. Explicitly apply migrations,
initialize the ownership context and bootstrap one disposable administrator. Verify:

- invitation acceptance and password creation;
- password plus email-code login;
- logout and session expiry;
- password reset;
- secure cookie, Origin and CSRF rejection behavior;
- two visitor addresses receive separate abuse-limit accounting;
- a forged visitor-address header cannot evade limits;
- FastAPI and PostgreSQL remain private;
- data and uploaded-file persistence across container restart;
- existing local authentication and Render staging policy checks still pass.

Use focused backend authentication tests plus the live Compose journey. Do not run
unrelated application suites unless a shared seam or failure justifies them.

### 5. Document, review and commit

Update README setup, engineering/security guidance and project status with the
tested behavior, actual commands/results and remaining external gates. A separate
review-only agent must inspect the requirements, actual diff, surrounding code
and evidence without editing. Resolve blocking findings and return corrections to
the same reviewer.

Commit the completed reviewed slice on `preprod`. Do not merge, push or deploy it
as part of this slice, and do not modify the existing staging deployment package.

## Completion criteria

The slice is complete when the exact committed candidate runs the existing login
journey through local VM Nginx with disposable PostgreSQL data, visitor-address
spoofing is rejected, existing staging behavior is unchanged, focused checks pass
and independent review has no unresolved blocking finding.

Production remains gated on the client VM details and access, final domain and
certificate, approved live email service and sender, protected off-VM backups with
a tested restore, hosting/security approvals, monitoring and a preproduction
rehearsal using the final infrastructure.
