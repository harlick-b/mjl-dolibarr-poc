# VM backup and restore — implementation plan

Implemented 2026-12-01 on `preprod` after the authenticated VM scaffold.

## Outcome and boundaries

Create one complete PostgreSQL backup every 24 hours, keep successful backups for
30 days and provide a guarded restore procedure targeting recovery within four
hours. PostgreSQL contains both application records and uploaded file bytes.

Backups remain on the same VM by client decision. This slice covers database
damage and operator mistakes. It does not recover loss or compromise of the VM or
disk, configure public hosting, select live email, supply monitoring or authorize
real data. Existing Render/Supabase staging remains unchanged.

## Invariants

- Bind every operation to an explicit Compose project, private environment file
  and expected `vm-rehearsal`, `vm-preprod` or `vm-production` environment.
- Publish a backup only after `pg_dump` succeeds, PostgreSQL can list the archive
  and a SHA-256 checksum exists. Preserve prior backups on every failure.
- Apply the fixed 30-day retention only after a new backup succeeds and always
  preserve the newest complete recovery point.
- Keep operational scripts, the Compose definition, configuration and backups
  root-owned and outside the PostgreSQL Docker volume. Reject noncanonical or
  broadly rooted backup directories before changing or opening them. Never write
  credentials into filenames, logs or Git.
- Restore only a checksum-valid backup for the selected environment into a
  separate existing empty database. Never clean or overwrite the source database.
- Serialize backup, retention and restore operations. Keep all operations outside
  application startup.

## Implementation

1. Add a host backup command that checks environment identity and free space,
   creates a PostgreSQL 17 custom archive under a temporary name, validates it,
   publishes its checksum and archive atomically, then applies retention.
2. Add a retention preview that lists only recognized complete backups older than
   30 days without deleting them.
3. Add a restore command that verifies the checksum and environment, rejects the
   live/system databases and populated targets, and restores in one transaction.
4. Add a root-operated systemd oneshot with a four-hour limit and daily 02:00
   timer with persistent catch-up after downtime.
5. Document setup, routine checks, restore selection and the deliberate database
   switch after validation.

## Verification and progress

Command-level tests cover successful publication and retention, failed-dump
cleanup and preservation, preview behavior, checksum rejection, source-database
protection, populated-target refusal, an empty-target restore and rejection of a
noncanonical broad path before any permission or file change. Static checks cover
the trusted installed command path, four-hour timeout, daily timer and 30-day
operator configuration.

A live disposable PostgreSQL 17 rehearsal backed up an invited administrator and
an Activity document with binary content, restored them into a separate empty
database and verified the migration head, document bytes and stored hash. It also
rejected a damaged archive and the populated restore target. A final rehearsal
used separately installed script and Compose copies and the application accepted
the restored schema. Independent review found four concrete safety/availability
gaps; after correction, the same reviewer cleared the candidate with no remaining
blocking or medium finding. Detailed evidence and reviewer limitations are
recorded in project status.

## Remaining work

Confirm the four-hour recovery target and disk capacity with representative data
on the client VM. Add monitoring that alerts operators when the daily service
fails or the newest successful backup exceeds 24 hours. The on-VM-only decision
leaves whole-VM loss unresolved; changing that decision requires a later approved
storage destination and key/access design.
