# VM operations runbook

This runbook covers the intended production VM release, backup and restore
procedures. It is not evidence that a production VM, domain, certificate,
firewall or deployment adapter is configured. Use it only after the client-owned
connection and external activation gates are complete.

## Release before-checks

1. Confirm the approved `preprod` commit and foundation checks for that exact
   commit.
2. Confirm the release descriptor names immutable backend and gateway image
   digests, the expected Alembic head, PostgreSQL image digest and predecessor
   compatibility evidence.
3. Confirm root-owned VM configuration, certificate hostname/key match, disk
   space, Docker/Compose, GHCR access and a healthy backup monitor.

## Release procedure

1. Acquire the deployment lock and verify release ordering and checksums.
2. Pull only the named application/operator image digests while the current
   release remains available. Do not recreate or upgrade PostgreSQL during an
   ordinary application release.
3. Enable the persistent Nginx maintenance response and drain application work.
4. Create and verify a fresh database backup after the write freeze and before
   any schema change.
5. Run the approved Alembic migration with the owner account and provision the
   runtime grants.
6. Start the candidate gateway and backend without rebuilding dependencies.
7. Check the actual schema head, runtime-role read access, private readiness and
   the HTTPS shell. A public anonymous `401` alone is not a release check.
8. Open traffic only after internal checks pass, then perform the final external
   HTTPS/API check. If it fails, close the gate and follow the rollback procedure.
   Record the commit, digests, stage, duration and outcome without secrets only
   after the external check passes.

Automatic application rollback is allowed only when the descriptor contains
compatibility evidence for the tested predecessor and the predecessor passes its
health checks. Never run an automatic Alembic downgrade or restore the database
automatically. If compatibility is absent, preserve the backup and diagnostics
and use the controlled restore procedure.

## Daily backup checks

- Run the configured backup service every 24 hours and keep complete,
  checksum-verified recovery points for 30 days.
- Confirm the newest complete archive is no more than 24 hours old, its timestamp
  is not in the future and backup storage remains above the configured threshold.
- Preserve the previous recovery point when a dump, checksum or publication
  fails. Monitoring should alert once when a problem starts, remind operators
  daily, and report recovery.

## Controlled restore

1. Identify the explicit environment and a checksum-valid archive. Never use an
   unrecognized path or an archive from another environment.
2. Stop application writes and select a separate existing empty database target.
   Never clean or overwrite the source database.
3. Verify the archive checksum, restore it with the approved PostgreSQL command,
   and confirm the migration head, representative records and uploaded-file
   bytes/hash.
4. Run the application against the restored target only after those checks pass.
   Keep the original database available until the operator approves the switch.
5. Record the archive, checksum, target, migration head, checks performed,
   operator and outcome.

The restore command must reject a populated target, the live/system database,
noncanonical paths and invalid checksums before changing permissions or data.
Whole-VM loss and off-VM backup storage remain separate decisions.

## Evidence and boundary

Record exact commits, image digests, migration heads, backup checksums, health
checks and final outcomes. A successful repository workflow or image publication
does not prove that the VM is reachable or that external email delivery works.

## Reviewer summary schedule

Integrate this notification slice into the VM-capable `preprod` candidate;
do not deploy a `main` image directly because it lacks the VM authentication
policy. The production candidate must include the current notification code and the
`deploy/vm/systemd/mjl-reviewer-summaries.service` and `.timer` units. Deploying
the units against an older backend does not enable the corrected behavior.
The timer runs at 08:00 Africa/Porto-Novo Monday through Friday. Its service
executes the dispatcher inside the running backend container, using that
container's existing database, origin and mail configuration.

After the approved application deployment, run this once from the release's
repository directory on the VM:

```bash
sudo python3 scripts/install_reviewer_summaries.py
```

The installer reads the existing root-owned, mode `0600`
`/etc/mjl/vm-deploy.conf`. It reuses its Compose project, Compose file and
environment file, checks that the running backend contains the summary command,
then installs and enables the timer. No additional configuration file or copied
credentials are needed. Do not copy the service template directly.
Repeat installation only if the scheduling files or deployment paths change.
Enabling the timer may immediately catch up a missed execution.

To inspect the next execution and delivery logs:

```bash
sudo systemctl list-timers mjl-reviewer-summaries.timer
sudo journalctl -u mjl-reviewer-summaries.service --since today
```

Validate the scheduled execution, configured recipients and actual mailbox
receipt. A missed timer may run when the VM resumes; the command still applies
the weekday/cutoff rule and does not replay past days. A failed or uncertain
recipient attempt is not retried that day. Monitor nonzero service exits and
recipient delivery failures. Stop the timer during maintenance or rollback to
an incompatible backend; re-enable it only with the compatible release.
Repository configuration and local tests do not prove live activation.
