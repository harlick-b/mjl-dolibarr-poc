# Project status

Updated 2026-12-07. SIGRE is under development. Implemented code is not, by
itself, production acceptance. [Business rules](business-rules.md) define
product behavior; [engineering](engineering.md), [security](security.md) and
[design](design.md) own their subjects. [README](../README.md) owns setup.

## Current product boundary

- Authentication uses Admin invitations, password credentials and email OTP.
- Planning follows Partner, Project, annual PTA, Activity, Task and Subtask.
- Activities use immutable revisions and two-stage Supervisor/Validator review.
- Execution, financial requests, withdrawals, annual transfers, closure and
  audit history follow `business-rules.md`.
- Admin account role changes remain disabled; deactivation is the available
  account mutation.
- Partner access is a separate read-only portal and is excluded from internal
  role workflows.
- Internal reports include the Activity fiche in PDF and Excel formats.
- Form validation runs on submit, then displays all detected errors together
  inline in French and preserves the editor after a failed save. Authentication
  errors remain deliberately generic.

## Delivery boundary

Staging uses the Render-based image and non-sensitive demonstration data. The
intended production topology is the Nginx, FastAPI and PostgreSQL VM described
in [the technical architecture](document-technique-architecture.md). The
`preprod` branch carries the production candidate configuration, but repository
configuration is not evidence that a live deployment, client access, email
delivery or external acceptance has completed.

The environment branches `main`, `staging` and `preprod` must carry the same
documentation set. New feature branches start from `main` and update their
documentation with code before promotion. Existing stale branches are not
maintained.

## Open operational decisions

- Confirm the production domain, certificate, client VM access and live email
  provider before deployment.
- Confirm security-log retention and the provider, plan and region that will
  host production data.
- Rehearse the VM release, backup monitoring and restore procedure with
  disposable data using the [VM operations runbook](vm-operations-runbook.md),
  then record the evidence separately from this status page.
- Validate notification summary scheduling and live delivery with the selected
  provider.

These are operational gates, not missing product rules. Do not mark production
ready until the relevant external evidence exists.
