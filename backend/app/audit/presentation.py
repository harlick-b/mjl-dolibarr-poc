from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.audit.vocabulary import ACTION_LABELS
from app.auth.models import Audit, RoleDefinition, User
from app.planning.core.models import (
    Activity,
    ActivityRevision,
    AnnualPTA,
    OperationType,
    Partner,
    Project,
)

# Explicit public field projection: never return raw audit details or proof data.
CHANGE_FIELDS = {
    "permissions": "Permissions",
    "active": "Disponible pour attribution",
    "partner_name": "Partenaire",
    "application_access": "Accès à SIGRE",
    "user_state": "État du compte",
    "name": "Nom",
    "description": "Description",
    "label": "Libellé",
    "type_id": "Catégorie",
    "position": "Ordre",
    "placement_year": "Année du PTA",
    "full_name": "Nom complet",
    "first_name": "Prénoms",
    "last_name": "Nom",
    "state": "État",
    "role": "Rôle",
    "allocation": "Budget (F CFA)",
    "weight": "Poids (%)",
    "actual_spent": "Dépenses (F CFA)",
    "amount": "Montant (F CFA)",
    "planned_start": "Début prévu",
    "planned_end": "Fin prévue",
    "execution_completed": "Réalisation terminée",
    "execution_started_at": "Début de réalisation",
    "execution_observation": "Observation",
    "progress": "Avancement (%)",
    "effective_date": "Date effective",
    "transfer_date": "Date du virement",
    "return_date": "Date du reversement",
    "note": "Note",
}


def public_changes(
    row: Audit,
    identity_labels: dict[str, str] | None = None,
    operation_type_labels: dict[str, str] | None = None,
    *,
    role_labels: dict[str, str] | None = None,
    human_activity: bool = False,
    can_read_expenses: bool = True,
) -> list[dict[str, str | None]]:
    facts = (
        row.business if isinstance(row.business, dict) and row.business else row.details
    )
    if not isinstance(facts, dict):
        return []
    before = facts.get("before") or {}
    after = facts.get("after") or {}
    if not isinstance(before, dict) or not isinstance(after, dict):
        return []
    before, after = dict(before), dict(after)
    before.update(before.pop("content", {}) or {})
    after.update(after.pop("content", {}) or {})
    for key, old_key, new_key in (
        ("partner_name", "before_partner_name", "partner_name"),
        ("state", "before_state", "after_state"),
        ("user_state", "before_user_state", "user_state"),
        ("role", "before_role", "role"),
        ("application_access", "before_application_access", "application_access"),
        ("full_name", "before_full_name", "full_name"),
        ("first_name", "before_first_name", "first_name"),
        ("last_name", "before_last_name", "last_name"),
    ):
        if old_key in facts and new_key in facts:
            before[key], after[key] = facts[old_key], facts[new_key]
    result = []
    for key, label in CHANGE_FIELDS.items():
        if key == "actual_spent" and not can_read_expenses:
            continue
        old, new = before.get(key), after.get(key)
        if old != new and all(
            value is None or isinstance(value, (str, int, bool)) for value in (old, new)
        ):
            result.append(
                {
                    "field": label,
                    "before": display_value(old, key, role_labels),
                    "after": display_value(new, key, role_labels),
                }
            )
    for side in (before, after):
        if not isinstance(side.get("operations", []), list):
            side.pop("operations", None)
    old_ops = {
        item["id"]: item
        for item in before.get("operations", [])
        if isinstance(item, dict) and "id" in item
    }
    new_ops = {
        item["id"]: item
        for item in after.get("operations", [])
        if isinstance(item, dict) and "id" in item
    }
    for identifier in sorted(old_ops.keys() | new_ops.keys()):
        old, new = old_ops.get(identifier, {}), new_ops.get(identifier, {})
        for field in (
            "name",
            "description",
            "type_id",
            "allocation",
            "weight",
            "planned_start",
            "planned_end",
            "position",
        ):
            if old.get(field) != new.get(field):
                operation_name = old.get("name") or new.get("name")
                operation_label = (
                    str(operation_name)
                    if human_activity and operation_name
                    else "indisponible"
                    if human_activity
                    else identifier
                )
                before_value = display_value(old.get(field), field)
                after_value = display_value(new.get(field), field)
                if human_activity and field == "type_id":
                    labels = operation_type_labels or {}
                    before_value = (
                        labels.get(str(old.get(field)), "Catégorie indisponible")
                        if old.get(field)
                        else None
                    )
                    after_value = (
                        labels.get(str(new.get(field)), "Catégorie indisponible")
                        if new.get(field)
                        else None
                    )
                result.append(
                    {
                        "field": (f"Tâche {operation_label} · {CHANGE_FIELDS[field]}"),
                        "before": before_value,
                        "after": after_value,
                    }
                )
        old_subtasks = {
            item["id"]: item
            for item in old.get("subtasks", [])
            if isinstance(item, dict) and "id" in item
        }
        new_subtasks = {
            item["id"]: item
            for item in new.get("subtasks", [])
            if isinstance(item, dict) and "id" in item
        }
        for subtask_id in sorted(old_subtasks.keys() | new_subtasks.keys()):
            old_subtask = old_subtasks.get(subtask_id, {})
            new_subtask = new_subtasks.get(subtask_id, {})
            subtask_name = old_subtask.get("name") or new_subtask.get("name")
            subtask_label = (
                str(subtask_name)
                if human_activity and subtask_name
                else "indisponible"
                if human_activity
                else subtask_id
            )
            for field in (
                "name",
                "description",
                "allocation",
                "weight",
                "planned_start",
                "planned_end",
                "position",
            ):
                if old_subtask.get(field) != new_subtask.get(field):
                    result.append(
                        {
                            "field": (
                                f"Sous-tâche {subtask_label} · {CHANGE_FIELDS[field]}"
                            ),
                            "before": display_value(old_subtask.get(field), field),
                            "after": display_value(new_subtask.get(field), field),
                        }
                    )
    if before.get("agent_ids") != after.get("agent_ids"):
        labels = identity_labels or {}
        result.append(
            {
                "field": "Agents affectés",
                "before": ", ".join(
                    labels.get(value, "Identité indisponible")
                    for value in before.get("agent_ids") or []
                ),
                "after": ", ".join(
                    labels.get(value, "Identité indisponible")
                    for value in after.get("agent_ids") or []
                ),
            }
        )
    return result


def display_value(
    value: object, field: str, role_labels: dict[str, str] | None = None
) -> str | None:
    if value is None:
        return None
    if field == "role" and role_labels and str(value) in role_labels:
        return role_labels[str(value)]
    if field not in {"state", "user_state", "role"} and not isinstance(value, bool):
        return str(value)
    return {
        "True": "Oui",
        "False": "Non",
        "active": "Actif",
        "inactive": "Inactif",
        "pending": "En attente",
        "submitted": "Soumis",
        "approved": "Approuvé",
        "prevalidated": "Prévalidé",
        "closed": "Clôturé",
        "draft": "Brouillon",
        "amendment_draft": "Modification en préparation",
        "returned": "Retourné",
        "returned_supervisor": "Retourné par le superviseur",
        "returned_validator": "Retourné par le validateur",
        "cancelled": "Annulé",
        "withdrawn": "Retiré",
        "AGENT_SAISIE": "Agent de saisie",
        "AGENT_VERIFICATEUR": "Superviseur",
        "VALIDATEUR_DEFINITIF": "Validateur définitif",
        "ADMIN_PLATEFORME": "Admin technique",
        "PARTENAIRE": "Partenaire",
        "delivered": "Envoyée",
        "revoked": "Révoquée",
        "prepared": "En préparation",
        "consumed": "Acceptée",
    }.get(str(value), str(value))


def activity_identifier(row: Audit) -> str | None:
    for facts in (row.business, row.details):
        value = facts.get("activity_id") if isinstance(facts, dict) else None
        if isinstance(value, str) and len(value) == 36:
            return value
    if row.action.startswith("activity.") and row.target and len(row.target) == 36:
        return row.target
    return None


def event_reason(row: Audit) -> str | None:
    facts = row.business or row.details or {}
    for container in (
        facts,
        *(
            facts.get(key)
            for key in (
                "decision",
                "cancellation",
                "amendment",
                "revision",
                "withdrawal",
                "transfer",
            )
        ),
    ):
        if isinstance(container, dict):
            for key in ("reason", "correction_reason"):
                value = container.get(key)
                if isinstance(value, str) and value:
                    return value
    return None


def event_facts(row: Audit) -> list[dict[str, str | None]]:
    facts = row.business or {}
    labels = {
        "amount": "Montant (F CFA)",
        "approved_allocation": "Budget approuvé (F CFA)",
        "required_amount": "Reversement requis (F CFA)",
        "returned_amount": "Montant reversé (F CFA)",
    }
    return [
        {"field": label, "before": None, "after": value}
        for key, label in labels.items()
        if isinstance(value := facts.get(key), str)
    ]


def recorded_execution_subject(
    row: Audit, revision_snapshots: dict[str, dict[str, Any]]
) -> str | None:
    """Name the recorded Task/Subtask without borrowing current names."""
    facts = row.business if isinstance(row.business, dict) else {}
    revision_id = facts.get("approved_revision_id")
    snapshot = revision_snapshots.get(str(revision_id))
    operations = snapshot.get("operations") if isinstance(snapshot, dict) else None
    if not isinstance(operations, list):
        return (
            "Tâche indisponible"
            if row.action.startswith("operation.")
            else (
                "Tâche indisponible · Sous-tâche indisponible"
                if row.action.startswith("subtask.")
                else None
            )
        )
    operation_id = facts.get("operation_id") or facts.get("task_id")
    operation = next(
        (
            item
            for item in operations
            if isinstance(item, dict) and item.get("id") == operation_id
        ),
        None,
    )
    task_name = operation.get("name") if isinstance(operation, dict) else None
    task_label = str(task_name) if task_name else "indisponible"
    if row.action.startswith("operation."):
        return f"Tâche {task_label}"
    if row.action.startswith("subtask."):
        subtask_id = facts.get("subtask_id")
        subtasks = operation.get("subtasks", []) if isinstance(operation, dict) else []
        subtask = next(
            (
                item
                for item in subtasks
                if isinstance(item, dict) and item.get("id") == subtask_id
            ),
            None,
        )
        subtask_label = (
            str(subtask.get("name"))
            if isinstance(subtask, dict) and subtask.get("name")
            else "indisponible"
        )
        return f"Tâche {task_label} · Sous-tâche {subtask_label}"
    return None


def recorded_actor_role(
    row: Audit, role_labels: dict[str, str] | None = None
) -> str | None:
    facts = row.business if isinstance(row.business, dict) else {}
    for candidate in (facts.get("decision"), facts.get("revision"), facts):
        if (
            isinstance(candidate, dict)
            and candidate.get("actor_id") == row.actor
            and isinstance(candidate.get("actor_role"), str)
        ):
            return display_value(candidate["actor_role"], "role", role_labels)
    return None


def projected_rows(
    db: Session,
    rows: list[Audit],
    *,
    include_actor_role: bool = False,
    human_details: bool = False,
    submitted_only: bool = False,
    can_read_expenses: bool = True,
) -> list[dict[str, Any]]:
    role_labels = dict(db.execute(select(RoleDefinition.id, RoleDefinition.name)).all())
    submitted_names: dict[str, str] = {}
    if submitted_only:
        activity_ids = {activity_identifier(row) for row in rows}
        submitted_names = dict(
            db.execute(
                select(Activity.id, ActivityRevision.snapshot["name"].as_string())
                .join(
                    ActivityRevision,
                    ActivityRevision.id == Activity.current_revision_id,
                )
                .where(Activity.id.in_(activity_ids))
            ).all()
        )
    actor_ids = {row.actor for row in rows if len(row.actor) == 36}
    users = {
        user.id: user for user in db.scalars(select(User).where(User.id.in_(actor_ids)))
    }
    assignment_identity_ids: set[str] = set()
    for row in rows:
        assignment_facts = row.business if isinstance(row.business, dict) else {}
        for side_name in ("before", "after"):
            side = assignment_facts.get(side_name)
            if isinstance(side, dict) and isinstance(side.get("agent_ids"), list):
                assignment_identity_ids.update(
                    value for value in side["agent_ids"] if isinstance(value, str)
                )
    identity_labels = {
        user.id: (
            user.full_name
            or ("Identité indisponible" if include_actor_role else user.email)
        )
        for user in db.scalars(select(User).where(User.id.in_(assignment_identity_ids)))
    }
    operation_type_ids: set[str] = set()
    if include_actor_role or human_details:
        for row in rows:
            row_facts = row.business if isinstance(row.business, dict) else {}
            for side_name in ("before", "after"):
                side = row_facts.get(side_name)
                if isinstance(side, dict):
                    content = side.get("content")
                    if isinstance(content, dict):
                        side = {**side, **content}
                    operations = side.get("operations")
                    if isinstance(operations, list):
                        operation_type_ids.update(
                            str(operation["type_id"])
                            for operation in operations
                            if isinstance(operation, dict) and operation.get("type_id")
                        )
    operation_type_labels = {
        item.id: item.label
        for item in db.scalars(
            select(OperationType).where(OperationType.id.in_(operation_type_ids))
        )
    }
    activity_ids = {
        activity_id
        for row in rows
        if (activity_id := activity_identifier(row)) is not None
    }
    activities = {
        item.id: item
        for item in db.scalars(select(Activity).where(Activity.id.in_(activity_ids)))
    }
    target_ids = {row.target for row in rows if row.target}
    subjects = {
        user.id: user.full_name or user.email
        for user in db.scalars(select(User).where(User.id.in_(target_ids)))
    }
    for model in (Project, Partner, AnnualPTA, RoleDefinition):
        subjects.update(
            {
                item.id: item.name
                for item in db.execute(
                    select(model.id, model.name).where(model.id.in_(target_ids))
                )
            }
        )
    subjects.update(
        {
            item.id: item.label
            for item in db.scalars(
                select(OperationType).where(OperationType.id.in_(target_ids))
            )
        }
    )
    # Older withdrawal events link an immutable revision that already contains
    # the reason. Read only that recorded scalar; never reconstruct it from state.
    withdrawal_revisions = {
        facts["revision"]["id"]
        for row in rows
        if row.action.startswith("activity.withdrawal_")
        and isinstance(facts := row.business, dict)
        and isinstance(facts.get("revision"), dict)
        and isinstance(facts["revision"].get("id"), str)
    }
    withdrawal_reasons: dict[str, str | None] = (
        dict(
            db.execute(
                select(
                    ActivityRevision.id,
                    ActivityRevision.snapshot["withdrawal"]["reason"].astext,
                ).where(
                    ActivityRevision.id.in_(withdrawal_revisions),
                    ActivityRevision.activity_id.in_(activity_ids),
                )
            ).all()
        )
        if withdrawal_revisions
        else {}
    )
    data = []
    revision_ids = {
        facts.get("revision", {}).get("id") or facts.get("approved_revision_id")
        for row in rows
        if isinstance(facts := row.business, dict)
        and (
            isinstance(facts.get("approved_revision_id"), str)
            or (
                isinstance(facts.get("revision"), dict)
                and isinstance(facts["revision"].get("id"), str)
            )
        )
    }
    revision_snapshots = {
        revision.id: revision.snapshot
        for revision in db.scalars(
            select(ActivityRevision).where(
                ActivityRevision.id.in_(revision_ids),
                ActivityRevision.activity_id.in_(activity_ids),
            )
        )
    }
    for row in rows:
        user = users.get(row.actor)
        activity = activities.get(activity_identifier(row) or "")
        facts = row.business or {}
        revision = facts.get("revision")
        revision = revision if isinstance(revision, dict) else {}
        amendment = facts.get("amendment")
        amendment = amendment if isinstance(amendment, dict) else {}
        expense_snapshot = revision_snapshots.get(str(revision.get("id", "")), {})
        expense_facts = expense_snapshot.get("expense_correction")
        expense_changes = []
        if can_read_expenses and isinstance(expense_facts, dict):
            expense_changes = [
                {
                    "field": f"Dépense - {change['name']}",
                    "before": display_value(change["old_amount"], "actual_spent"),
                    "after": display_value(change["new_amount"], "actual_spent"),
                }
                for change in expense_facts["items"]
            ]
        data.append(
            {
                "id": row.id,
                "occurred_at": row.occurred_at.isoformat(),
                "action": row.action,
                "label": ACTION_LABELS.get(row.action, "Événement enregistré"),
                "outcome": row.outcome,
                "actor": (
                    {
                        "id": user.id,
                        "email": user.email,
                        "full_name": user.full_name,
                        **(
                            {"role": recorded_actor_role(row, role_labels)}
                            if include_actor_role
                            else {}
                        ),
                    }
                    if user
                    else None
                ),
                "changes": public_changes(
                    row,
                    identity_labels,
                    operation_type_labels,
                    role_labels=role_labels,
                    human_activity=include_actor_role or human_details,
                    can_read_expenses=can_read_expenses,
                )
                + expense_changes
                if not (
                    (include_actor_role or submitted_only)
                    and row.action == "activity.create"
                )
                else [],
                "amendment_id": amendment.get("id"),
                "reason": event_reason(row)
                or withdrawal_reasons.get(str(revision.get("id", "")))
                or expense_snapshot.get("amendment_reason"),
                "facts": event_facts(row),
                "milestone": row.action
                not in {
                    "activity.replace",
                    "activity.assign_agents",
                    "operation.execution_corrected",
                    "subtask.execution_corrected",
                    "virement_confirmation.corrected",
                    "reversement.corrected",
                }
                and not row.action.startswith("document."),
                "revision_id": revision.get("id") or facts.get("approved_revision_id"),
                "subject": recorded_execution_subject(row, revision_snapshots)
                if row.action.startswith(("operation.", "subtask."))
                else (
                    submitted_names.get(activity.id, "Activité")
                    if submitted_only
                    else activity.name
                )
                if activity
                else subjects.get(row.target or ""),
                "activity": (
                    {
                        "id": activity.id,
                        "reference": activity.reference,
                        "name": submitted_names.get(activity.id, "Activité")
                        if submitted_only
                        else activity.name,
                        "approved_revision_id": activity.approved_revision_id,
                    }
                    if activity
                    else None
                ),
            }
        )
    return data
