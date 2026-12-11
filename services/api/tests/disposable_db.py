"""Shared disposable PostgreSQL database helper and fail-closed safeguards for pytest."""

from __future__ import annotations

import asyncio
import os
import re
import subprocess
import sys
import uuid
from collections.abc import Awaitable, Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import asyncpg
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError

from app.core.config import Settings, get_settings
from app.db.seed.foundation import seed_foundation
from app.db.session import dispose_engine, get_session_factory

_SAFE_DB_NAME_RE = re.compile(r"^[A-Za-z0-9_]+$")
_PROTECTED_DB_NAMES: frozenset[str] = frozenset({"adx_os", "postgres", "template0", "template1"})
_UNSET = object()
_baseline_primary_url: URL | None | object = _UNSET


def capture_baseline_primary_url() -> URL | None:
    """Capture and freeze the baseline primary URL once at pytest startup."""
    global _baseline_primary_url
    if _baseline_primary_url is _UNSET:
        try:
            baseline_settings = Settings()
            _baseline_primary_url = parse_url_strict(
                baseline_settings.DATABASE_URL,
                label="baseline primary DATABASE_URL",
            )
        except Exception:
            _baseline_primary_url = None
    return _baseline_primary_url  # type: ignore[return-value]


def get_baseline_primary_url() -> URL | None:
    """Return the immutable baseline primary URL captured at pytest startup."""
    if _baseline_primary_url is _UNSET:
        return capture_baseline_primary_url()
    return _baseline_primary_url  # type: ignore[return-value]


def url_to_str(url: URL) -> str:
    """Render a SQLAlchemy URL preserving credentials for local driver connection."""
    return url.render_as_string(hide_password=False)


def parse_url_strict(raw_url: str | None, *, label: str) -> URL:
    """Parse a non-empty database URL or fail closed with RuntimeError."""
    if not raw_url or not isinstance(raw_url, str) or not raw_url.strip():
        raise RuntimeError(f"Fail-closed DB safeguard: {label} is missing or blank.")
    try:
        parsed = make_url(raw_url.strip())
    except (ArgumentError, ValueError) as exc:
        raise RuntimeError(f"Fail-closed DB safeguard: {label} is malformed.") from exc
    if not parsed.drivername.startswith("postgresql"):
        raise RuntimeError(f"Fail-closed DB safeguard: {label} must use PostgreSQL.")
    if not parsed.host or parsed.port is None or not parsed.database:
        raise RuntimeError(
            f"Fail-closed DB safeguard: {label} must include host, port, and database name."
        )
    return parsed


def validate_disposable_test_db_url(
    candidate_url: URL | str | None,
    *,
    primary_url: URL | str | None,
    environment: str,
) -> str:
    """Validate that candidate_url is a safe disposable test DB on the same server."""
    if environment == "production":
        raise RuntimeError("Disposable DB tests must never run under ENVIRONMENT=production.")

    primary = (
        primary_url
        if isinstance(primary_url, URL)
        else parse_url_strict(primary_url, label="primary DATABASE_URL")
    )
    candidate = (
        candidate_url
        if isinstance(candidate_url, URL)
        else parse_url_strict(candidate_url, label="candidate test DATABASE_URL")
    )

    if candidate.drivername != primary.drivername:
        raise RuntimeError(
            f"Test database driver {candidate.drivername!r} does not match configured driver {primary.drivername!r}."
        )
    if (candidate.host or "").lower() != (primary.host or "").lower():
        raise RuntimeError(
            "Test database host does not match the configured primary database server; refusing to proceed."
        )
    if candidate.port != primary.port:
        raise RuntimeError(
            "Test database port does not match the configured primary database server; refusing to proceed."
        )

    db_name = candidate.database or ""
    if not _SAFE_DB_NAME_RE.fullmatch(db_name):
        raise RuntimeError(f"Unsafe test database identifier: {db_name!r}")

    lowered = db_name.lower()
    if lowered in _PROTECTED_DB_NAMES:
        raise RuntimeError(
            f"Refusing to run tests against protected DB {db_name!r}."
        )
    if primary.database and lowered == primary.database.lower():
        raise RuntimeError(
            f"Test database {db_name!r} matches configured primary database; refusing to proceed."
        )
    if not (lowered.endswith("_test") or "_test_" in lowered):
        raise RuntimeError(
            f"Disposable test database name {db_name!r} must include '_test_' or end with '_test'."
        )
    return db_name


def validate_connection_target(
    *,
    database: str | None,
    host: str | None,
    port: int | None,
    drivername: str | None,
    primary_url: URL | None,
    environment: str,
) -> str:
    """Fail closed if low-level DB connection params target primary/protected/non-test DB."""
    if primary_url is None:
        raise RuntimeError(
            "Fail-closed DB safeguard: baseline primary DATABASE_URL is missing or invalid."
        )
    if not database or not host or port is None or not drivername:
        raise RuntimeError(
            "Fail-closed DB safeguard: connection target is missing required host, port, driver, or database."
        )
    candidate = URL.create(
        drivername=drivername,
        host=host,
        port=int(port),
        database=database,
    )
    return validate_disposable_test_db_url(
        candidate,
        primary_url=primary_url,
        environment=environment,
    )


async def _open_maintenance_connection(*, maintenance_url: URL) -> asyncpg.Connection:
    """Open a raw asyncpg maintenance connection strictly to the 'postgres' catalog DB."""
    if maintenance_url.database != "postgres":
        raise RuntimeError("Maintenance DDL operations may connect only to the 'postgres' DB.")
    return await asyncpg.connect(
        host=maintenance_url.host,
        port=maintenance_url.port,
        user=maintenance_url.username,
        password=maintenance_url.password,
        database="postgres",
    )


async def database_exists(*, maintenance_url: URL, db_name: str) -> bool:
    """Check whether a PostgreSQL database exists."""
    if not _SAFE_DB_NAME_RE.fullmatch(db_name):
        raise RuntimeError(f"Unsafe database identifier: {db_name!r}")
    conn = await _open_maintenance_connection(maintenance_url=maintenance_url)
    try:
        found = await conn.fetchval(
            "SELECT 1 FROM pg_database WHERE datname = $1",
            db_name,
        )
        return found is not None
    finally:
        await conn.close()


async def create_disposable_db(
    *,
    maintenance_url: URL,
    db_name: str,
    template_name: str | None = None,
) -> None:
    """Create a fresh disposable database cleanly without dropping any pre-existing database."""
    if not _SAFE_DB_NAME_RE.fullmatch(db_name):
        raise RuntimeError(f"Unsafe database identifier: {db_name!r}")
    if db_name.lower() in _PROTECTED_DB_NAMES:
        raise RuntimeError(f"Refusing to create protected DB {db_name!r}.")
    if template_name is not None and not _SAFE_DB_NAME_RE.fullmatch(template_name):
        raise RuntimeError(f"Unsafe template database identifier: {template_name!r}")

    conn = await _open_maintenance_connection(maintenance_url=maintenance_url)
    try:
        try:
            if template_name is not None:
                await conn.execute(
                    f'CREATE DATABASE "{db_name}" TEMPLATE "{template_name}"'
                )
            else:
                await conn.execute(f'CREATE DATABASE "{db_name}"')
        except asyncpg.DuplicateDatabaseError as exc:
            raise RuntimeError(
                f"Disposable test database {db_name!r} already exists; refusing to overwrite or drop an existing database."
            ) from exc
    finally:
        await conn.close()


async def drop_disposable_db(*, maintenance_url: URL, db_name: str) -> None:
    """Drop a fixture-created disposable database safely."""
    if not _SAFE_DB_NAME_RE.fullmatch(db_name):
        raise RuntimeError(f"Unsafe database identifier: {db_name!r}")
    lowered = db_name.lower()
    if lowered in _PROTECTED_DB_NAMES or not (
        lowered.endswith("_test") or "_test_" in lowered
    ):
        raise RuntimeError(f"Refusing to drop non-disposable database {db_name!r}.")

    conn = await _open_maintenance_connection(maintenance_url=maintenance_url)
    try:
        await conn.execute(f'DROP DATABASE IF EXISTS "{db_name}" WITH (FORCE)')
    finally:
        await conn.close()


def run_alembic_on_disposable_db(
    *args: str,
    test_db_url: URL | str,
    api_root: str,
    primary_url: URL | str | None = None,
    environment: str = "development",
) -> None:
    """Run an Alembic CLI command strictly against a validated disposable test database."""
    if primary_url is None:
        get_settings.cache_clear()
        primary_url = Settings().DATABASE_URL
    parsed_test = (
        test_db_url
        if isinstance(test_db_url, URL)
        else parse_url_strict(test_db_url, label="Alembic target DATABASE_URL")
    )
    validate_disposable_test_db_url(
        parsed_test,
        primary_url=primary_url,
        environment=environment,
    )

    mig_env = os.environ.copy()
    mig_env["DATABASE_URL"] = url_to_str(parsed_test)
    proc = subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=api_root,
        env=mig_env,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"Alembic {args} failed on disposable test DB: {proc.stderr}")


async def _migrate_and_seed(
    *,
    test_db_url: URL,
    primary_url: URL,
    environment: str,
    api_root: str,
    seed: bool,
    post_seed: Callable[[str], Awaitable[Any]] | None,
) -> None:
    await asyncio.to_thread(
        run_alembic_on_disposable_db,
        "upgrade",
        "head",
        test_db_url=test_db_url,
        primary_url=primary_url,
        environment=environment,
        api_root=api_root,
    )
    test_url_str = url_to_str(test_db_url)
    prev_db_env = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = test_url_str
    get_settings.cache_clear()
    await dispose_engine()
    try:
        if seed:
            session_factory = get_session_factory()
            async with session_factory() as db:
                async with db.begin():
                    await seed_foundation(db)
        if post_seed is not None:
            await post_seed(test_url_str)
    finally:
        await dispose_engine()
        if prev_db_env is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = prev_db_env
        get_settings.cache_clear()


@contextmanager
def managed_disposable_database(
    prefix: str,
    *,
    base_settings: Settings | None = None,
    explicit_test_url: str | None = None,
    api_root: str | None = None,
    seed: bool = True,
    post_seed: Callable[[str], Awaitable[Any]] | None = None,
) -> Iterator[str]:
    """Create, migrate, optionally seed, yield, and reliably drop a disposable PostgreSQL DB."""
    get_settings.cache_clear()
    cfg = base_settings or Settings()
    base_url = parse_url_strict(cfg.DATABASE_URL, label="baseline primary DATABASE_URL")

    if explicit_test_url is not None:
        test_url = parse_url_strict(explicit_test_url, label="explicit TEST_DATABASE_URL")
    else:
        base_prefix = base_url.database or "adx_os"
        test_url = base_url.set(database=f"{base_prefix}_{prefix}_test_{uuid.uuid4().hex[:10]}")

    db_name = validate_disposable_test_db_url(
        test_url,
        primary_url=base_url,
        environment=cfg.ENVIRONMENT,
    )
    maintenance_url = test_url.set(database="postgres")
    resolved_api_root = api_root or str(Path(__file__).resolve().parents[1])

    created_by_fixture = False
    try:
        asyncio.run(create_disposable_db(maintenance_url=maintenance_url, db_name=db_name))
        created_by_fixture = True
        asyncio.run(
            _migrate_and_seed(
                test_db_url=test_url,
                primary_url=base_url,
                environment=cfg.ENVIRONMENT,
                api_root=resolved_api_root,
                seed=seed,
                post_seed=post_seed,
            )
        )
        yield url_to_str(test_url)
    finally:
        asyncio.run(dispose_engine())
        if created_by_fixture:
            asyncio.run(drop_disposable_db(maintenance_url=maintenance_url, db_name=db_name))
        get_settings.cache_clear()


async def open_cloned_disposable_database(
    template_db_url: str,
    *,
    clone_prefix: str,
) -> tuple[str, str, URL]:
    """Create a per-test fast TEMPLATE clone of an already-migrated disposable DB."""
    get_settings.cache_clear()
    cfg = Settings()
    base_url = parse_url_strict(cfg.DATABASE_URL, label="baseline primary DATABASE_URL")
    template_url = parse_url_strict(template_db_url, label="template disposable DATABASE_URL")
    template_db_name = validate_disposable_test_db_url(
        template_url,
        primary_url=base_url,
        environment=cfg.ENVIRONMENT,
    )

    clone_db_name = f"adx_os_{clone_prefix}_test_{uuid.uuid4().hex[:12]}"
    clone_url = template_url.set(database=clone_db_name)
    validate_disposable_test_db_url(
        clone_url,
        primary_url=base_url,
        environment=cfg.ENVIRONMENT,
    )
    maintenance_url = clone_url.set(database="postgres")

    await dispose_engine()
    await create_disposable_db(
        maintenance_url=maintenance_url,
        db_name=clone_db_name,
        template_name=template_db_name,
    )
    return url_to_str(clone_url), clone_db_name, maintenance_url
