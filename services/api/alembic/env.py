"""Alembic asynchronous migration environment for ADX OS."""

import asyncio
import json
import os
import ssl
import stat
import sys
from logging.config import fileConfig
from pathlib import Path

from alembic import context
from sqlalchemy import URL, pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config, create_async_engine

# Ensure services/api is importable when Alembic runs from any directory
API_ROOT = Path(__file__).resolve().parents[1]
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

import app.models  # noqa: F401
from app.core.config import get_settings  # noqa: E402
from app.db.base import Base  # noqa: E402

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _resolve_database_url() -> str:
    """Resolve DATABASE_URL from pydantic-settings or Alembic config."""
    settings = get_settings()
    if settings.DATABASE_URL:
        config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)
        return settings.DATABASE_URL

    configured_url = config.get_main_option("sqlalchemy.url")
    if configured_url:
        return configured_url

    raise RuntimeError(
        "DATABASE_URL is not configured. Set DATABASE_URL in the environment or .env before running Alembic migrations."
    )


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = _resolve_database_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        compare_type=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    """Execute migrations synchronously over an async connection."""
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


_CREDENTIAL_FILE_ENV = "ADX_ALEMBIC_CREDENTIAL_FILE"


def _build_engine_from_credential_file(raw_path: str):
    """Build an async SQLAlchemy engine from a restricted ephemeral credential file."""
    cred_path = Path(raw_path)
    if not cred_path.is_file():
        raise RuntimeError("Configured ADX_ALEMBIC_CREDENTIAL_FILE does not exist.")
    if os.name == "posix":
        mode = stat.S_IMODE(cred_path.stat().st_mode)
        if mode & 0o077:
            raise RuntimeError("ADX_ALEMBIC_CREDENTIAL_FILE must have owner-only permissions (0600).")

    payload = json.loads(cred_path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise RuntimeError("ADX_ALEMBIC_CREDENTIAL_FILE must contain a JSON object.")

    sa_url = URL.create(
        drivername=str(payload["drivername"]),
        username=str(payload["username"]),
        password=str(payload["password"]),
        host=str(payload["host"]),
        port=int(payload["port"]),
        database=str(payload["database"]),
    )

    connect_args: dict[str, object] = {}
    ssl_mode = payload.get("ssl_mode")
    ssl_root_cert = payload.get("ssl_root_cert")
    if ssl_mode == "disable":
        connect_args["ssl"] = False
    elif ssl_mode in {"require", "verify-ca", "verify-full"}:
        if ssl_mode in {"verify-ca", "verify-full"}:
            ctx = ssl.create_default_context(
                cafile=str(ssl_root_cert) if ssl_root_cert else None
            )
            ctx.check_hostname = ssl_mode == "verify-full"
        else:
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
        connect_args["ssl"] = ctx

    return create_async_engine(sa_url, poolclass=pool.NullPool, connect_args=connect_args)


async def run_async_migrations() -> None:
    """Create an async engine and run migrations."""
    cred_file_path = os.environ.get(_CREDENTIAL_FILE_ENV)
    if cred_file_path:
        connectable = _build_engine_from_credential_file(cred_file_path)
    else:
        _resolve_database_url()
        connectable = async_engine_from_config(
            config.get_section(config.config_ini_section, {}),
            prefix="sqlalchemy.",
            poolclass=pool.NullPool,
        )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
