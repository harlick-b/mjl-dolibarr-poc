"""Typed History identities from recorded links, with an event fallback."""

from sqlalchemy import String, and_, case, cast, func, select
from sqlalchemy.sql.elements import Label

from app.auth.models import Audit
from app.planning.core.models import ReversementDeclaration, VirementConfirmation

REQUESTS = {
    "funding": ("funding_request", "Demande de complément de financement"),
    "disbursement": ("disbursement_request", "Demande de décaissement"),
    "virement": ("virement_request", "Demande de virement"),
    "zero_spending": ("zero_spending_declaration", "Déclaration sans dépense"),
    "reversement": ("reversement_request", "Demande de reversement"),
}
LABELS = {
    "activity": "Activité",
    "pta": "PTA",
    "event": "Dossier indisponible",
    **{kind: label for kind, label in REQUESTS.values()},
}


def group_identity() -> tuple[Label[str], Label[str]]:
    activity = func.coalesce(
        Audit.business["activity_id"].astext,
        Audit.details["activity_id"].astext,
        case((Audit.action.startswith("activity."), Audit.target)),
    )
    declaration = (
        select(ReversementDeclaration.reversement_request_id)
        .where(
            ReversementDeclaration.id == Audit.business["declaration_id"].astext,
            ReversementDeclaration.activity_id == activity,
        )
        .scalar_subquery()
    )
    confirmation = (
        select(VirementConfirmation.request_id)
        .where(
            VirementConfirmation.id == Audit.business["confirmation_id"].astext,
            VirementConfirmation.activity_id == activity,
        )
        .scalar_subquery()
    )
    rules = [
        (
            Audit.action.in_(("reversement.declared", "reversement.corrected")),
            "reversement_request",
            declaration,
        ),
        (
            Audit.action.startswith("virement_confirmation."),
            "virement_request",
            func.coalesce(Audit.business["request_id"].astext, confirmation),
        ),
        (Audit.action.startswith("activity."), "activity", activity),
        (Audit.action.startswith("operation."), "activity", activity),
        (Audit.action.startswith("subtask."), "activity", activity),
        (Audit.action.startswith("pta."), "pta", Audit.target),
    ]
    for prefix, (kind, _label) in REQUESTS.items():
        condition = Audit.action.startswith(prefix + ".")
        if prefix == "reversement":
            condition = and_(
                condition,
                Audit.action.not_in(("reversement.declared", "reversement.corrected")),
            )
        field = "declaration_id" if prefix == "zero_spending" else "request_id"
        rules.append((condition, kind, Audit.business[field].astext))
    kind_expression = case(*[(condition, label) for condition, label, _ in rules])
    identifier = case(*[(condition, value) for condition, _, value in rules])
    valid = identifier.op("~")(
        "^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
    )
    return (
        case((valid, kind_expression), else_="event").label("record_type"),
        case((valid, identifier), else_=cast(Audit.id, String)).label("record_id"),
    )
