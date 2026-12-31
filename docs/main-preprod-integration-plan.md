# Main / preprod integration and migration preparation

Implementation update, 31 December 2026. The squash integration candidates are
prepared and independently reviewed in isolated worktrees. The user authorized local squash merges into main and preprod on 31 December.
Push and deployment remain separate steps. The preparation records below are historical where they describe an
aborted rehearsal or unfinished source reconciliation. No VM action occurred.

## Current candidate and remaining work

- All 19 conflicts are resolved in the isolated main candidate. Main retains
  `identity_source`, configurable roles, individual exceptions and reader scopes.
- Shared SSO, login UI, SMTP and private storage are integrated. Permission
  checks surround storage I/O; SSO role changes clear exceptions atomically.
- Forward revisions 0069–0072 extend main's existing chain through 0068.
  The unused validation VM may be reset once; subsequent updates preserve data.
- The preprod counterpart retains Vault, VM startup, Docker/Compose/gateway,
  schedules and release helpers. Shared factories accept resolved settings.
- An interruption removed temporary worktrees and logs. The staged candidate
  was recovered from Git; later fixes were reconstructed and retested.
  Earlier test evidence is historical, not a final pass for this recovered source.
- Final focused runs passed: 32 auth/migration, 95 SSO/storage, 42 finance
  remainder, 4 notification workflows, 47 preprod settings/probes, 13 earlier
  regression fixes and 2 financial-storage checks. UI: 66 checks in five files
  and production build passed. Main/preprod typing and Ruff passed.
- Independent review passed for integration preparation, with no blocking findings.
  This is not user acceptance, live SSO validation or deployment authorization.
- Local squash merges into main and preprod are now authorized.
  Push, release construction and VM execution remain separate steps.

The first recovery adapter run was launched from the wrong directory: two
Alembic setup errors and one factory-call test mismatch. The corrected run from
`backend/` passed all 47 checks. Earlier finance and auth runs were interrupted
for diagnosis (41 passed/4 failed and 80 passed/3 failed/2 skipped respectively);
focused corrections do not turn those interrupted runs into complete passes.

## Pinned source and deployed state

- Main integration source: `bbca5fb9ebef0a20a176b2db1c08626a273ca432`.
  The earlier transfer note's unpublished-main caveat is now obsolete.
- Preprod integration source: `9988e525812d2a517f2a72c7581015427b40c11a`, including shared login
  commit `e5001432` and VM activation commit `9988e525`.
- Common Git ancestor: `a894f65ee46efdd64f44e327c1d328d4621f23a0`.
- VM package actually deployed: `2eedf35b`; PostgreSQL was initialized by
  `alembic upgrade head`, with observed result `0065_vm_attachment_limit`.
  Backend and gateway then reported healthy, with HTTP 200 on port 8080.
- User confirms no operations have occurred and explicitly authorizes resetting
  the validation VM database without a backup. Existing initialization and
  attempted-login records may be discarded for this one-time cutover. This does
  not authorize resetting other databases or making reset the normal release path.
  No VM execution, first-admin creation/invitation or email occurs in preparation.

Preparation worktree: `/tmp/sigre-merge-preparation`, branch
`integration/main-preprod-20261230`, based on published main.
A real no-commit merge rehearsal found 19 conflicting files and was aborted in
this isolated worktree. Both source branches were unchanged during preparation. Auto-merged code was also inspected by the independent reviewer; absence of
markers alone was not treated as compatibility evidence.

## Intended feature result and ownership

1. Keep main's permission evaluator, role catalogue, individual exceptions,
   action enforcement and protected reader scopes. Do not restore preprod's
   old fixed-role authorization over main.
2. Integrate preprod's reusable OIDC/session lifecycle, login-source isolation,
   new login UI, SSO-only policy switch and safe diagnostic references. Align
   the canonical identity source with main's `identity_source`; preserve
   immutable identity origin, no local password for SSO, and collision refusal.
   Coordinate assigned-role resolution with the permissions owner.
3. Bring reusable SMTP/private-storage functionality across as explicit slices
   where required to preserve the running VM's behavior. Main's authorization
   checks must also cover storage-backed reads, writes, exports and attachments.
   Preserve storage support in the combined application; this reset permission
   does not authorize deleting MinIO objects or changing ministry services.
4. Preserve main's current product requirements. Shared support for SSO-only
   login does not itself complete SSO-only account administration; that is the
   separately owned follow-up. Do not imply unsupported roles or unfinished
   account-management flows are ready merely because branches were combined.
5. Keep ministry addresses, Vault/bootstrap wiring, VM Docker/Compose/gateway
   configuration, environment activation and release-helper deployment settings
   on preprod. Extract only genuinely shared provider contracts with consumers.
   Reconcile shared documentation by topic, not by replacing whole guides.

After shared slices pass on an integration branch, prepare their incorporation
into main. Then prepare a separate squash integration of main into preprod,
explicitly retaining the deployment overlay. Record source mappings because a
squash does not preserve commit ancestry. Do not delete either baseline branch.

## Database integration — one-time validation reset

The user superseded the requirement to upgrade the current VM database in place:
no operations have occurred, so it may be reset without a backup. We do not need
a bridge from its old `0065_vm_attachment_limit` schema for this cutover.

Use main's migration history through `0068_user_permissions` as the baseline.
Add forward migrations for the missing shared SSO/private-storage structures and
constraints. Reuse existing admission, identity-source, permissions and attachment
limit structures instead of replaying preprod's overlapping migrations. Keep one
unambiguous target head and its verified schema-integrity manifest. Preserve main's
existing migration identities and upgrade path for other environments; this is
not permission to reset staging or rewrite already-used main history.

The candidate reconciles the former `auth_type` field onto main’s canonical
`identity_source` and retains immutable identity origin, passwordless SSO and
business integrity. Database reset removes only the legacy VM upgrade requirement.

The reset will be an explicit one-time operator step for the confirmed SIGRE
validation database, with the app stopped. Preserve ministry-managed database
service, login/ownership and required grants; choose the narrow application-schema
reset procedure after inspecting its objects and dependencies. Do not use a broad
server-wide deletion or alter Vault, Keycloak, MinIO or unrelated schemas.
Then apply the unified migrations and reprovision required application ownership
context through its existing operator command. Neither step creates an Admin or
sends mail. The user still receives advance notice before first-Admin activation.
No backup is required for this authorized reset; do not add another approval gate
for that settled decision. Actual VM commands remain user-executed via SSH.

Historical audit: three older migration differences are formatting/import order;
`0042_zero_spending_closure` adds a downgrade refusal for approved closures.
Preserve the safeguard when selecting shared code. The legacy VM lineage remains
traceable in Git, but is not automatically replayed into the unified history.

## Future migration and release process

After this one-time reset, use the existing release helper and ordinary forward
migrations rather than a second migration framework. Never run reset automatically
on startup, push or subsequent deployments.
Record the current database revision and target image/revision before deployment.
The tested upgrade path must match that starting revision; unknown schema drift
is a deployment blocker with a useful error, not a reason to guess or reset.

Prefer additive, compatible schema changes. For removal/renaming, use staged
changes when necessary so the previous application can still operate during the
transition. Destructive or long-locking changes require an explicit release plan.
Serialize migrations; inspect the existing helper's guard before adding one.
A rerun at the target revision should do nothing.

Respect the existing backup policy and required interval. Do not add an automatic
full backup on every release, buffer a database dump in memory, or block every
safe additive migration on a new backup. For a change that could lose data or
cannot support application rollback, identify the recovery point required by
that release under the existing policy. Never assume image rollback reverses a
schema migration; record when the remedy is a forward fix or planned restore.

## Verification required before building the combined release

- Fresh database to unified target and existing main head to unified target.
  The retired VM head does not require an in-place upgrade test for this cutover.
- Data-preservation checks using disposable populated fixtures, including ownership
  context, existing main documents and roles/individual exceptions. Verify new
  private-storage references and their integrity in disposable fixtures.
- Exact schema/integrity-manifest agreement for all paths, one supported target,
  and a second upgrade run with no additional changes. Verify the one-time reset
  and context reprovisioning on an isolated fixture before supplying VM commands.
- A subsequent disposable migration from the new target, proving future evolution
  works; no fake production migration solely for this test.
- SSO login, waiting state, logout, renewal, failure references and blocked local
  auth in VM mode; permission enforcement and role-change invalidation; stored
  document authorization, finance and notification behavior affected by the merge.
- Old-image compatibility only where the release explicitly promises rollback.
- Independent review of actual code, migrations and final evidence; fix findings
  and return to the same reviewer. Existing 102 backend / 30 frontend passes cover
  the pre-merge login candidate only, not this integration.

The runtime checks below validate the implementation candidate. Build and scan
the combined release only after integration approval. No new ministry information
is required for this local preparation.

## Review and verification record

The independent review inspected the actual candidate, surrounding authentication,
storage authorization, migrations and VM composition, then verified final logs and
source manifests. No blocking finding remains for this integration preparation.

Recorded checks use local disposable PostgreSQL 17 and fake object storage.
They do not validate ministry sign-in, write MinIO objects, invite users or send
external mail. Failed and interrupted runs remain recorded separately; a focused
rerun does not turn an earlier incomplete suite into a full pass.

Final recovered-source evidence is retained locally in the primary checkout’s
ignored `.local/integration-evidence/` directory, including final gate commands, logs,
and per-file SHA-256 manifests. Before the CI packaging/whitespace correction,
the runtime-test candidate manifest digests were:

- Main: `39f732e4fb46a3563bcef5353f6263c3e3d5d59a9fb15e79a21ddd2f1d1931ea`.
- Preprod: `899203a188bda477723f269e53b63f190f526d9aa466e473e18081452b432e60`.

The manifests cover tracked runtime, test, build and deployment files, excluding
narrative documentation. Main typing covers 231 source files; preprod covers 237.
The Starlette test-client deprecation warning is recorded; no test is skipped in
the final completed runs. Earlier interrupted broad runs are not claimed complete.

## Follow-up review corrections — 31 December 2026

The next review found two CI blockers missed by the initial gate: the shared
Docker context excluded tests, and two task modules failed the mandatory formatter.
The shared `.dockerignore` now includes tests. Preprod’s
`backend/Dockerfile.vm.dockerignore` retains all secret/cache exclusions and excludes
tests only for its runtime image. Both task modules are formatted without behavior
changes. Actual CI-image verification passed: 1,285 tests collected, Ruff passed,
and all 505 image Python files passed formatting. The first collection exposed
three missing test-package markers; adding them fixed duplicate module imports.
Preprod collection passed with 1,332 tests; source Ruff/formatting passed with
438 files after combining one test import. Collection is discovery, not execution.
The independent reviewer confirmed that both findings and the verification gap
are closed. No broad runtime rerun was needed for packaging/whitespace changes.

The verification image digest is
`sha256:ae17aa8ffc06d1c2cc97ef0e87548a7a34bf5c2b3742537f545c38ea44071521`.
Current `*-after-ci-fix.sha256` manifests in the evidence directory have digests:

- Main: `f53f85d034dd253c877609d9465f10613141e810a84644a581326fa1493d0b8f`.
- Preprod: `11723c48f0caa552d32f674dfe3e90fec35ca2bf0a4033bf4340d9e83e733cee`.

## Next authorized boundary

Local squash integration into main and preprod is authorized, preserving the
overlay and shared source mapping. Push, release-image construction and VM
execution remain outside this merge step.
The next release needs the approved one-time validation-database reset; subsequent
releases use forward migrations. First-admin activation still needs advance notice.
