# ruff: noqa: F401, F811
from tests.execution.test_closure import partial_settled_activity
from tests.planning.test_planning import admin, planning


def test_dashboard_return_obligation_uses_all_partial_transfers(planning):
    activity, _, _ = partial_settled_activity(planning, allocations=(150_000, 250_000))
    response = planning["agent"].get(f"/api/v1/ptas/{activity['pta_id']}/dashboard/")
    assert response.status_code == 200, response.text
    assert response.json()["finance"]["reversement_due"] == "100000"
    assert response.json()["finance"]["reversement_confirmed"] is None


def test_settlement_summary_and_attention_reads_stay_batched(planning):
    from sqlalchemy import event, text
    from sqlalchemy.orm import Session

    partial_settled_activity(planning, allocations=(150_000, 250_000))

    def read():
        statements = []
        engine = planning["auth"].engine

        def record(_conn, _cursor, statement, *_args):
            statements.append(statement)

        event.listen(engine, "before_cursor_execute", record)
        try:
            summary = planning["agent"].get("/api/v1/dashboard/")
            attention = planning["agent"].get("/api/v1/dashboard/attention/")
        finally:
            event.remove(engine, "before_cursor_execute", record)
        assert summary.status_code == attention.status_code == 200
        return len(statements), summary.json(), attention.json()

    one_count, one, one_attention = read()
    assert one["total"]["pending_returns"]["value"] == "100000"
    assert one_attention["count"] == 1
    # These two full workflows share only this disposable fixture's IP bucket.
    # Rate limiting is covered elsewhere; reset it between the two setups.
    with Session(planning["auth"].engine) as db, db.begin():
        db.execute(text("DELETE FROM auth_abuse"))
    partial_settled_activity(planning, allocations=(150_000, 250_000))
    two_count, two, two_attention = read()
    assert two["total"]["pending_returns"]["value"] == "200000"
    assert two["total"]["confirmed_transfers"]["value"] == "600000"
    assert two["total"]["accepted_spending"]["value"] == "600000"
    assert two_attention["count"] == 2
    assert two_count == one_count
