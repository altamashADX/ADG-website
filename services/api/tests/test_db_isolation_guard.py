"""Verification tests proving pytest fails closed before touching non-test databases."""

from __future__ import annotations

import asyncpg
import pytest
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import get_settings
from app.db.session import dispose_engine, get_async_engine, get_db_session, get_session_factory
from tests import disposable_db as disposable_db_module


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.anyio
async def test_primary_and_protected_dbs_rejected_before_connection_opens(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _forbid_network_connect(*args, **kwargs):
        raise AssertionError("asyncpg.connect must never be reached when fail-closed guard triggers.")

    monkeypatch.setattr(asyncpg, "connect", _forbid_network_connect)

    baseline = disposable_db_module.get_baseline_primary_url()
    assert baseline is not None
    await dispose_engine()

    # 1. Default primary database (`adx_os`) from .env must fail closed immediately
    monkeypatch.delenv("DATABASE_URL", raising=False)
    get_settings.cache_clear()
    with pytest.raises(RuntimeError, match="matches configured primary database|protected DB"):
        get_async_engine()
    with pytest.raises(RuntimeError, match="matches configured primary database|protected DB"):
        get_session_factory()
    with pytest.raises(RuntimeError, match="matches configured primary database|protected DB"):
        await anext(get_db_session())

    # 2. Explicit protected or non-test database URLs must fail closed before opening any socket
    for bad_db in ("adx_os", "postgres", "template0", "template1", "staging_copy"):
        bad_url = baseline.set(database=bad_db).render_as_string(hide_password=False)
        monkeypatch.setenv("DATABASE_URL", bad_url)
        get_settings.cache_clear()
        with pytest.raises(RuntimeError):
            get_async_engine()

    # 3. Direct SQLAlchemy create_async_engine against `adx_os` must also fail in do_connect
    valid_disposable_url = baseline.set(database="adx_os_guard_probe_test").render_as_string(
        hide_password=False
    )
    monkeypatch.setenv("DATABASE_URL", valid_disposable_url)
    get_settings.cache_clear()

    direct_primary_engine = create_async_engine(baseline.render_as_string(hide_password=False))
    try:
        with pytest.raises(RuntimeError, match="matches configured primary database|protected DB"):
            async with direct_primary_engine.connect():
                pass
    finally:
        await direct_primary_engine.dispose()
        get_settings.cache_clear()


def test_missing_malformed_wrong_server_and_production_urls_fail_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    baseline = disposable_db_module.get_baseline_primary_url()
    assert baseline is not None

    # Blank / unparseable DATABASE_URL
    for bad_env in ("", "   ", "not-a-valid-url"):
        monkeypatch.setenv("DATABASE_URL", bad_env)
        get_settings.cache_clear()
        with pytest.raises(RuntimeError, match="Fail-closed"):
            get_async_engine()

    # Wrong host
    wrong_host = baseline.set(host="127.0.0.2", database="adx_os_guard_test").render_as_string(
        hide_password=False
    )
    monkeypatch.setenv("DATABASE_URL", wrong_host)
    get_settings.cache_clear()
    with pytest.raises(RuntimeError, match="host"):
        get_async_engine()

    # Wrong port
    wrong_port = baseline.set(port=5439, database="adx_os_guard_test").render_as_string(
        hide_password=False
    )
    monkeypatch.setenv("DATABASE_URL", wrong_port)
    get_settings.cache_clear()
    with pytest.raises(RuntimeError, match="port"):
        get_async_engine()

    # Production environment fails closed even with a _test database name & full prod settings
    disposable_url = baseline.set(database="adx_os_guard_test").render_as_string(
        hide_password=False
    )
    monkeypatch.setenv("DATABASE_URL", disposable_url)
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("COOKIE_SECURE", "true")
    monkeypatch.setenv("ENABLE_API_DOCS", "false")
    monkeypatch.setenv("JWT_SECRET_KEY", "unit-test-secret-key-at-least-32-characters-long")
    monkeypatch.setenv(
        "REFRESH_TOKEN_HMAC_SECRET",
        "unit-test-refresh-hmac-secret-at-least-32-chars",
    )
    get_settings.cache_clear()
    with pytest.raises(RuntimeError, match="production"):
        get_async_engine()

    # Missing baseline primary URL also fails closed
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setattr(disposable_db_module, "_baseline_primary_url", None)
    with pytest.raises(RuntimeError, match="baseline primary DATABASE_URL"):
        get_async_engine()

    get_settings.cache_clear()
