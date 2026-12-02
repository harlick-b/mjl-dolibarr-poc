# Domain language

- **Activity**: the approved body of work and the parent for planning, execution,
  finance, validation and closure.
- **Task (`Tâche`)**: a work unit inside an Activity. It owns its Category,
  planned and authorized amounts, weight, dates and, when it has no Subtasks,
  Agent-entered progress. The database keeps the historical `Operation` model
  name; public API and product language use `task` / `tasks`.
- **Subtask (`Sous-tâche`)**: an optional child of one Task. It inherits the
  Task Category, has no independent authorization workflow and cannot have
  children.
- **Physical progress**: work completion expressed as an exact percentage. It
  is independent of expenditure, validation and closure.
- **Closure Agent**: an active Agent who was assigned to an Activity at the exact
  moment it closed. The assignment ends with closure, but this preserved cohort
  remains responsible for any required Reversement declaration, reasoned
  correction and optional supporting document.
- **Required Reversement**: the exact positive difference between the approved
  allocation and final spending after décaissements and confirmed virements
  reconcile. It remains an obligation after Activity or Project closure without
  reopening either record or blocking their closure.
- **Weight**: an exact percentage contribution. Task weights total 100% inside
  an Activity; Subtask weights total 100% inside their Task at submission.
- **Brief creator**: a Supervisor or Validator who creates an Activity shell and
  assigns its Agents. Brief creation alone is setup work, not content authorship.
- **Current budget overrun**: the current recorded spending total is above the
  Activity's current approved budget. A corrected input may clear this condition
  without erasing the original audit history; a genuine overrun requires reviewed
  budget modification and separate complementary-funding approval.
- **Amendment Draft**: proposed old/new planning values that an assigned Agent is
  still preparing. The approved baseline remains authoritative for execution
  until the Agent submits the Draft for review.

