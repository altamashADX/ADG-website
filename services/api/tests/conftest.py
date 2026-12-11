"""Global pytest configuration and fail-closed primary-database protection."""

from __future__ import annotations

import functools
import os
import sys
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, event

API_ROOT = Path(__file__).resolve().parents[1]
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

import app.cli.bootstrap_owner as _bootstrap_cli_module  # noqa: E402
import app.db.session as _db_session_module  # noqa: E402
import app.services.rbac as _rbac_service_module  # noqa: E402
from app.core.config import Settings  # noqa: E402
from tests import disposable_db as _disposable_db  # noqa: E402
from tests.disposable_db import (  # noqa: E402
    capture_baseline_primary_url,
    parse_url_strict,
    validate_connection_target,
    validate_disposable_test_db_url,
)

capture_baseline_primary_url()


def assert_active_database_is_disposable() -> str:
    """Fail closed unless effective Settings.DATABASE_URL targets a valid disposable test DB."""
    baseline_url = _disposable_db.get_baseline_primary_url()
    if baseline_url is None:
        raise RuntimeError(
            "Fail-closed pytest safeguard: baseline primary DATABASE_URL is missing or invalid."
        )
    if (os.environ.get("ENVIRONMENT") or "").strip().lower() == "production":
        raise RuntimeError("Disposable DB tests must never run under ENVIRONMENT=production.")
    active_settings = Settings()
    active_url = parse_url_strict(
        active_settings.DATABASE_URL,
        label="active runtime DATABASE_URL",
    )
    return validate_disposable_test_db_url(
        active_url,
        primary_url=baseline_url,
        environment=active_settings.ENVIRONMENT,
    )


def _wrap_db_accessor(fn: Any) -> Any:
    if getattr(fn, "_adx_fail_closed_wrapped", False):
        return fn

    @functools.wraps(fn)
    def _guarded(*args: Any, **kwargs: Any) -> Any:
        assert_active_database_is_disposable()
        return fn(*args, **kwargs)

    setattr(_guarded, "_adx_fail_closed_wrapped", True)
    return _guarded


def _install_fail_closed_guards() -> None:
    """Install fail-closed DB validation hooks once for the entire pytest session."""
    if not getattr(_db_session_module, "_adx_fail_closed_installed", False):
        _db_session_module.get_async_engine = _wrap_db_accessor(
            _db_session_module.get_async_engine
        )
        _db_session_module.get_session_factory = _wrap_db_accessor(
            _db_session_module.get_session_factory
        )
        _rbac_service_module.get_session_factory = _wrap_db_accessor(
            _rbac_service_module.get_session_factory
        )
        _bootstrap_cli_module.get_session_factory = _wrap_db_accessor(
            _bootstrap_cli_module.get_session_factory
        )
        setattr(_db_session_module, "_adx_fail_closed_installed", True)

    if not event.contains(Engine, "do_connect", _guard_sqlalchemy_do_connect):
        event.listen(Engine, "do_connect", _guard_sqlalchemy_do_connect)


def _guard_sqlalchemy_do_connect(
    dialect: Any,
    conn_rec: Any,
    cargs: Any,
    cparams: dict[str, Any],
) -> None:
    """Intercept every SQLAlchemy Engine connection attempt before a DBAPI socket opens."""
    if dialect.name != "postgresql":
        raise RuntimeError(
            f"Fail-closed pytest safeguard: unexpected non-PostgreSQL dialect {dialect.name!r}."
        )
    assert_active_database_is_disposable()
    active_settings = Settings()
    validate_connection_target(
        database=cparams.get("database"),
        host=cparams.get("host"),
        port=cparams.get("port"),
        drivername=f"{dialect.name}+{dialect.driver}",
        primary_url=_disposable_db.get_baseline_primary_url(),
        environment=active_settings.ENVIRONMENT,
    )


_install_fail_closed_guards()
