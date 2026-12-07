# API engineering standard

Project-specific standard for FastAPI, SQLAlchemy 2, PostgreSQL and Alembic.
The [engineering guide](engineering.md) and [business rules](business-rules.md)
remain the authorities. These rules apply to new and substantially modified API
code; existing deviations are changed deliberately.

## Ownership

Routes parse requests, authenticate the actor, authorize the resource and map
domain errors to the HTTP contract. Use cases own state checks, transactions
and business audit. Query modules return actor-scoped projections. Persistence
helpers do not commit and do not decide permissions. A mutation commits its
business change and audit evidence atomically.

Keep the modular monolith. Do not add a generic workflow engine, repository
framework, event bus, mutation queue or service split for a single feature.
Domain code must not depend on HTTP or frontend state.

## HTTP contract

- Routes live under `/api/v1`, use plural resource names and snake_case fields.
- Keep existing route shapes and trailing-slash conventions; change backend and
  frontend callers together.
- FastAPI's generated OpenAPI is the contract. Do not maintain a second manual
  schema that can drift.
- Reject unknown fields and invalid filter/sort values with `422`.
- Use `401` for missing/invalid authentication, `403` for an authenticated actor
  without access, `404` when the authorized resource is absent, and `409` for a
  valid request blocked by current workflow state.
- Return safe, human-readable French messages for business errors. Never expose
  stack traces, secrets or another user's data. Authentication errors remain
  deliberately generic.

## Collections and mutations

Collection endpoints use cursor pagination with a default limit of 60 and a
maximum of 100. Invalid limits return `422`. The list envelope is
`{count, data, next, previous, object: "list"}`. `count` is the exact filtered,
authorized total from the request snapshot; an empty collection returns `0`,
`[]` and null links. Preserve persisted creation order and use an identifier only
as a deterministic tie-breaker.

Every mutation rechecks actor, organization/resource scope and current state on
the server. UI visibility never replaces these checks. Use immutable revisions
and append-only audit facts where the business rules require history. Do not
rewrite approved evidence or silently convert missing values to zero.

## Database and verification

Use synchronous SQLAlchemy sessions outside async event loops. Keep transaction
boundaries in use cases and use row/database constraints for invariants that
must hold under concurrency. Alembic migrations must be forward-applicable to a
disposable PostgreSQL database and preserve existing data. Verify changed API
behavior with focused isolated tests covering authorization, validation,
persistence and the response consumed by the frontend.
