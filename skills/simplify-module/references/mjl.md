# MJL adaptation

Use this reference only in MJL. The repository guides remain authoritative;
this file routes to them rather than redefining their requirements.

- Read `AGENTS.md` and `docs/business-rules.md`, then the relevant sections of
  `docs/engineering.md`, `docs/security.md` and `docs/project-status.md`.
- For application changes, consult the applicable accepted API/UI standards.
  Record adaptations in `docs/engineering-standards-adoption-plan.md`. Visual
  changes also require `docs/design.md`.
- Router owns navigation, Query owns server state and React owns temporary
  forms. Context should not introduce another copy of server data.
- Preserve exact XOF amounts, immutable approvals, no-self-validation and
  server-side role/resource isolation. Internal audit identity may remain
  necessary even when a public response does not need its identifier.
- Reference projects in `example/` are optional inspiration. Keep their contents
  ignored, and reuse patterns only where they fit the approved MJL model.
- “Remove useless data” covers code, duplicate UI state and unnecessary API
  fields; it does not authorize deleting stored business records.
- Respect the user's feature-branch requirement and preserve unrelated changes.
  Complete the selected module without inferring authorization for the next.
- Use the repository's independent review requirement and relevant existing
  skills: `code-review`, `security-baseline-review`, and
  `confidence-review-loop` when their concerns apply. Setup and test commands
  belong to `README.md`; use disposable data for database checks.

## Lessons from response cleanup

- A FastAPI response model does not filter an explicitly returned JSON response.
  Verify the actual HTTP body, including mutations and idempotent replay.
- Internal payload IDs may still construct a Location header. Preserve that
  behavior when filtering the public payload.
- Trace removal through reusable test helpers as well as UI consumers. Helpers
  that compare a displayed name to a now-hidden actor ID must instead verify
  the intended public outcome, while authorization coverage remains meaningful.
- Distinguish omitted public fields from reduced query work and simpler internal
  models. Measure or inspect the claimed gain rather than treating them as equal.
- Group related response cleanup by module and inspect its consumers together;
  repeatedly removing individual fields adds review work without improving
  ownership.

Evaluate relevant entries in `tasks/lessons.md` after meaningful work. Keep
reusable pitfalls there, current requirements in their owning guides, and
completed-slice evidence in the existing plan.
