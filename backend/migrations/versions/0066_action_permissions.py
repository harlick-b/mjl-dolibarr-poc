"""Split action grants and explicit exceptions without changing account history."""

import sqlalchemy as sa
from alembic import op

revision = "0066_action_permissions"
down_revision = "0065_protected_documents"
branch_labels = None
depends_on = None

# Frozen migration data. Do not import the evolving application catalogue.
SPLIT = {
    "business.read": (
        "partner.read",
        "project.read",
        "pta.read",
        "activity.read",
        "execution.read",
        "expense.read",
        "finance.read",
    ),
    "partner.manage": ("partner.create", "partner.edit"),
    "project.manage": ("project.create", "project.edit"),
    "pta.manage": ("pta.create", "pta.edit"),
    "expense.record": ("expense.record", "expense.correct"),
    "expense.correction_propose": (
        "expense_correction.edit",
        "expense_correction.submit",
    ),
    "finance.cancel_request": (
        "funding.cancel_request",
        "disbursement.cancel_request",
        "transfer.cancel_request",
        "repayment.cancel_request",
        "zero_spending.cancel_request",
        "expense_correction.cancel_request",
    ),
    "document.read": ("document.read", "document.download"),
    "history.business_global": ("history.business_global", "history.business_export"),
    "business.export": ("pta.export", "activity.export"),
    "dashboard.read": ("dashboard.execution_read", "dashboard.finance_read"),
    "history.administration_read": (
        "history.administration_read",
        "history.administration_export",
    ),
}


def upgrade() -> None:
    db = op.get_bind()
    for table, owner, extra in (
        ("auth_role_permission", "role_id", False),
        ("auth_permission_exception", "user_id", True),
    ):
        db.execute(sa.text(f"LOCK TABLE {table} IN ACCESS EXCLUSIVE MODE"))
        fields = f"{owner}, permission" + (", effect" if extra else "")
        rows = list(db.execute(sa.text(f"SELECT {fields} FROM {table}")))
        new_keys = {key for keys in SPLIT.values() for key in keys} - SPLIT.keys()
        if any(row[1] in new_keys for row in rows):
            raise RuntimeError(
                "Split permission decisions already exist; reconcile before upgrade"
            )
        for row in rows:
            identity, source = row[:2]
            if source not in SPLIT:
                continue
            db.execute(
                sa.text(
                    f"DELETE FROM {table} WHERE {owner}=:owner AND permission=:key"
                ),
                {"owner": identity, "key": source},
            )
            for target in SPLIT[source]:
                values = {"owner": identity, "key": target}
                if extra:
                    values["effect"] = row[2]
                db.execute(
                    sa.text(
                        f"INSERT INTO {table} ({fields}) VALUES (:owner,:key"
                        + (",:effect)" if extra else ")")
                    ),
                    values,
                )


def downgrade() -> None:
    db = op.get_bind()
    # Collapse only decisions that still represent exactly one old decision.
    # Refuse to erase customization made after the split.
    for table, owner, extra in (
        ("auth_role_permission", "role_id", False),
        ("auth_permission_exception", "user_id", True),
    ):
        db.execute(sa.text(f"LOCK TABLE {table} IN ACCESS EXCLUSIVE MODE"))
        fields = f"{owner}, permission" + (", effect" if extra else "")
        grouped = {}
        for row in db.execute(sa.text(f"SELECT {fields} FROM {table}")):
            grouped.setdefault(row[0], {})[row[1]] = row[2] if extra else True
        for identity, decisions in grouped.items():
            for source, targets in SPLIT.items():
                values = [decisions.get(key) for key in targets]
                if len(set(values)) != 1:
                    raise RuntimeError(
                        "Refusing to discard split role or individual "
                        "permission decisions"
                    )
                if values[0] is None:
                    continue
                for target in targets:
                    db.execute(
                        sa.text(
                            f"DELETE FROM {table} WHERE {owner}=:owner "
                            "AND permission=:key"
                        ),
                        {"owner": identity, "key": target},
                    )
                params = {"owner": identity, "key": source}
                if extra:
                    params["effect"] = values[0]
                db.execute(
                    sa.text(
                        f"INSERT INTO {table} ({fields}) VALUES (:owner,:key"
                        + (",:effect)" if extra else ")")
                    ),
                    params,
                )
