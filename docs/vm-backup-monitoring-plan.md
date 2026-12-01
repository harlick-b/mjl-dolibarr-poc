# VM backup monitoring — implementation plan

Implemented on `preprod` after the VM backup and restore slice.

## Outcome and boundaries

Check backup health every 15 minutes and email the configured operator when a
backup fails, no complete recovery point exists, the newest recovery point is
older than the accepted 24-hour window, its timestamp is in the future, or backup
storage falls below the configured threshold. Send one alert when the problem
begins, one reminder per day while the same problem remains and one recovery
message when all checks clear.

The mail server, sender, recipient and optional credentials are client-supplied
values in a root-private configuration file. This slice does not choose those
values, monitor the application itself, replace external VM monitoring or detect
an outage that prevents the VM from sending mail. Existing staging remains
unchanged.

## Invariants

- Use only recognized complete backup/checksum pairs for the configured VM
  environment. Keep the accepted maximum backup age fixed at 24 hours.
- Read the actual backup systemd result and the filesystem containing the backup
  directory. Do not inspect application records or uploaded file contents.
- Require encrypted SMTP (`STARTTLS` or implicit TLS). Keep mail credentials and
  delivery state root-private and outside Git.
- Update suppression state only after the mail server accepts a message. A failed
  send remains eligible for the next 15-minute attempt.
- Status mode performs the checks without sending mail or changing state.
- Run from an installed root-owned command with a bounded service timeout and
  keep application startup independent from monitoring.

## Implementation

1. Add a host command that validates its private configuration and reports backup
   service result, complete recovery-point age and free disk percentage.
2. Add encrypted SMTP delivery with problem, daily reminder and recovery messages
   containing only operational facts and actions.
3. Add atomic root-private state for duplicate suppression and retry-safe delivery.
4. Add a hardened systemd service and persistent 15-minute timer.
5. Extend operator setup, status, troubleshooting, security and project status.

## Verification and progress

Focused command tests cover healthy, failed, missing, stale, future-dated and
low-space results; private path/configuration enforcement; status without email;
initial alert, duplicate suppression, daily reminder, recovery and failed-send
retry. The SMTP boundary is checked with both a controlled transport and a
disposable local TLS receiver. Static checks cover the installed command, private
state directory, service timeout, hardening, 15-minute schedule and fixed
thresholds.

The corrected candidate passed all 21 focused Python tests, including delivery to a
disposable encrypted local SMTP receiver. All six VM backup, restore and package
shell tests also passed, as did Python compilation, shell syntax, Ruff lint and
format checks, the timer-calendar check, diff formatting and the explicit staging
boundary check.

Independent review found one behavioral defect in the initial candidate: a
rounded age delayed the stale-backup alert until about 25 hours. The implementation
now compares the exact elapsed time and has a regression check at 24 hours and one
minute. The same reviewers found no remaining blocking or medium issue. Their one
low-severity formatting finding was corrected and the affected checks rerun.
Live delivery through the client's mail server and execution of the installed
systemd units remain external deployment checks; host-level systemd verification
was inconclusive in the development sandbox.

A later committed-diff review found three alert-availability edge cases: damaged
suppression state stopped all delivery, a saved timestamp ahead of the VM clock
could postpone reminders and two malformed mail fields escaped the bounded
configuration error. The correction treats damaged suppression state as absent
while preserving path-security failures, sends a reminder after clock rollback
and reports missing ports or malformed addresses cleanly. Focused regressions
cover each case. The same independent reviewers rechecked the corrections and
found both medium findings and the low finding resolved, with no new blocking or
medium issue.

## Remaining work

Enter the client's approved mail values and verify delivery to the real operator
address from each client VM. Assign the human incident owner and add monitoring
outside the VM for VM, network and mail-route outages. Confirm the 20% disk
threshold against measured database and document growth on representative client
storage.
