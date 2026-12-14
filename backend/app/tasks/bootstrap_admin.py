"""Provision the first local Admin through restricted operator access."""

import argparse
import os

from sqlalchemy.exc import SQLAlchemyError

import app.planning.core.models  # noqa: F401
from app.auth.policy import load_policy
from app.controllers.authentication import AuthError, AuthService
from app.core.database import make_engine
from app.core.vm_runtime import open_vm_runtime
from app.core.vm_settings import VMSettings
from AppMain.settings import database_url


def bootstrap_admin_from_settings(
    settings: VMSettings,
    email: str,
    name: str,
    operator: str,
    reissue: bool = False,
) -> None:
    """Bootstrap an Admin from settings retrieved by an explicit operator."""
    with open_vm_runtime(settings) as auth:
        auth.bootstrap(email, name, operator, reissue)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--reissue", action="store_true")
    args = parser.parse_args()
    url = database_url()
    policy = load_policy(url)
    engine = make_engine(url)
    try:
        AuthService(engine, policy).bootstrap(
            args.email, args.name, f"os-uid:{os.getuid()}", args.reissue
        )
    except (AuthError, ValueError, SQLAlchemyError):
        parser.exit(
            1, "Bootstrap refused. Check the isolated policy and security audit.\n"
        )
    finally:
        engine.dispose()
    print("Admin invitation delivered.")


if __name__ == "__main__":
    main()
