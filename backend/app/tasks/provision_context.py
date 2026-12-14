"""Provision the single synthetic ownership context."""

import argparse
import os

from sqlalchemy.exc import SQLAlchemyError

from app.auth.policy import load_policy
from app.controllers.authentication import AuthError, AuthService
from app.core.database import make_engine
from app.core.vm_runtime import open_vm_runtime
from app.core.vm_settings import VMSettings
from AppMain.settings import database_url


def provision_context_from_settings(
    settings: VMSettings, reason: str, operator: str
) -> None:
    """Provision context from settings retrieved by an explicit operator."""
    with open_vm_runtime(settings) as auth:
        auth.provision_context(operator, reason)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reason", required=True)
    args = parser.parse_args()
    url = database_url()
    policy = load_policy(url)
    engine = make_engine(url)
    try:
        AuthService(engine, policy).provision_context(
            f"os-uid:{os.getuid()}", args.reason
        )
    except (AuthError, ValueError, SQLAlchemyError):
        parser.exit(1, "Ownership-context provisioning refused.\n")
    finally:
        engine.dispose()
    print("Synthetic ownership context verified.")


if __name__ == "__main__":
    main()
