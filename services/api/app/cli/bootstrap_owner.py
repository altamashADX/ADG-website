"""Privileged operator CLI for one-time ADG Owner Bootstrap."""

from __future__ import annotations

import argparse
import asyncio
import getpass
import sys
import warnings
from collections.abc import Sequence

from app.core.config import get_settings
from app.db.session import dispose_engine, get_session_factory
from app.services.owner_bootstrap import OwnerBootstrapError, OwnerBootstrapService


def build_parser() -> argparse.ArgumentParser:
    """Create CLI argument parser without accepting plaintext password flags."""
    parser = argparse.ArgumentParser(
        prog="python -m app.cli.bootstrap_owner",
        description="Secure one-time Owner Bootstrap for AD Graphics & Company (ADG).",
    )
    parser.add_argument(
        "--email",
        required=True,
        help="Owner email address (normalized to lowercase).",
    )
    parser.add_argument(
        "--full-name",
        required=True,
        help="Owner full name.",
    )
    parser.add_argument(
        "--password-stdin",
        action="store_true",
        help="Read password securely from piped standard input instead of interactive TTY prompt.",
    )
    return parser


def _read_password(*, password_stdin: bool) -> str:
    if password_stdin:
        raw = sys.stdin.read()
        if raw.endswith("\r\n"):
            return raw[:-2]
        if raw.endswith("\n"):
            return raw[:-1]
        return raw

    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        try:
            password = getpass.getpass("Initial Owner password: ")
            confirm = getpass.getpass("Confirm password: ")
        except getpass.GetPassWarning as exc:
            raise ValueError(
                "Secure terminal echo suppression is unavailable; cannot read password interactively without visible echo. "
                "Re-run using --password-stdin in a controlled environment."
            ) from exc

    if password != confirm:
        raise ValueError("Password confirmation did not match.")
    return password


async def _execute_bootstrap(
    *,
    email: str,
    full_name: str,
    password: str,
) -> int:
    settings = get_settings()
    session_factory = get_session_factory()
    try:
        async with session_factory() as db:
            report = await OwnerBootstrapService.bootstrap_owner(
                db,
                email=email,
                full_name=full_name,
                password=password,
                settings=settings,
            )
    except OwnerBootstrapError as exc:
        print(f"OWNER_BOOTSTRAP_FAILED: {exc.detail}", file=sys.stderr)
        return 1
    finally:
        await dispose_engine()

    print("OWNER_BOOTSTRAP_OK")
    print(f"ORGANISATION: {report.organisation_code}")
    print(f"USER_ID: {report.user_id}")
    print(f"MEMBERSHIP_ID: {report.membership_id}")
    print(f"ROLE: {report.role_code}")
    print(f"AUDIT_LOG_ID: {report.audit_log_id}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    settings = get_settings()
    if not settings.OWNER_BOOTSTRAP_ENABLED:
        print(
            "OWNER_BOOTSTRAP_FAILED: Owner bootstrap is disabled. Set OWNER_BOOTSTRAP_ENABLED=true for initial provisioning.",
            file=sys.stderr,
        )
        return 1

    try:
        password = _read_password(password_stdin=bool(args.password_stdin))
    except (ValueError, EOFError, KeyboardInterrupt) as exc:
        detail = str(exc) if isinstance(exc, ValueError) else "Password entry cancelled."
        print(f"OWNER_BOOTSTRAP_FAILED: {detail}", file=sys.stderr)
        return 1

    return asyncio.run(
        _execute_bootstrap(
            email=args.email,
            full_name=args.full_name,
            password=password,
        )
    )


if __name__ == "__main__":
    raise SystemExit(main())
