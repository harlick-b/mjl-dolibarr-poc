"""Operator-only runtime schema probe used during VM deployments."""

from __future__ import annotations

import argparse
import os

from sqlalchemy import Connection, create_engine, text
from sqlalchemy.exc import SQLAlchemyError


def probe_release(connection: Connection, *, expected_head: str) -> str:
    revisions = list(
        connection.scalars(text("SELECT version_num FROM public.alembic_version"))
    )
    if revisions != [expected_head]:
        return "schema_mismatch"
    # These reads exercise both authentication and planning data through the
    # restricted runtime role. They intentionally return no application records.
    connection.execute(text("SELECT 1 FROM public.auth_user LIMIT 0"))
    connection.execute(text("SELECT 1 FROM public.pta_activity LIMIT 0"))
    return "ok"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-head", required=True)
    arguments = parser.parse_args(argv)
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        print("configuration_error")
        return 2
    try:
        engine = create_engine(
            database_url,
            pool_pre_ping=True,
            hide_parameters=True,
            connect_args={"connect_timeout": 3, "options": "-c statement_timeout=3000"},
        )
        with engine.connect() as connection:
            outcome = probe_release(connection, expected_head=arguments.expected_head)
    except SQLAlchemyError:
        print("database_error")
        return 1
    print(outcome)
    return 0 if outcome == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
