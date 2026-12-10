"""Phase 6 PostgreSQL-backed integration, concurrency, and CLI tests for Owner Bootstrap.

Runs against an isolated, disposable PostgreSQL test database (never the development or
production database) and tracks/cleans up only exact test-created record IDs.
"""

from __future__ import annotations

import asyncio
import getpass
import io
import logging
import os
import re
import subprocess
import sys
import uuid
import warnings
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, or_, select, text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import DBAPIError, ProgrammingError
from sqlalchemy.ext.asyncio import create_async_engine

from app.cli import bootstrap_owner as bootstrap_cli
from app.core.config import Settings, get_settings
from app.core.rate_limit import login_rate_limiter
from app.core.security import hash_password, verify_password
from app.db.seed.catalog import GLOBAL_PERMISSIONS
from app.db.seed.foundation import seed_foundation
from app.db.session import dispose_engine, get_session_factory
from app.main import create_app
from app.models.audit import AuditLog
from app.models.organisation import Organisation
from app.models.rbac import Permission, Role, RolePermission, UserRole
from app.models.session import UserSession
from app.models.user import OrganisationMembership, User
from app.repositories.audit_log import AuditLogRepository
from app.services.owner_bootstrap import (
    BootstrapAlreadyCompletedError,
    BootstrapConflictError,
    BootstrapDisabledError,
    BootstrapPrerequisiteError,
    BootstrapReport,
    BootstrapValidationError,
    OwnerBootstrapService,
)

_TEST_JWT_SECRET = "phase6-test-jwt-secret-key-at-least-32-chars-long"
_TEST_PASSWORD = "Phase6!OwnerStrongPassword#2026"
_SAFE_DB_NAME_RE = re.compile(r"^[A-Za-z0-9_]+$")
_PROTECTED_DB_NAMES: frozenset[str] = frozenset({"adx_os", "postgres", "template0", "template1"})


def _validate_disposable_test_db_url(
    candidate_url: URL,
    *,
    primary_url: URL,
    environment: str,
) -> str:
    """Enforce safeguards preventing tests from targeting dev, prod, or foreign servers."""
    if environment == "production":
        raise RuntimeError("Phase 6 bootstrap tests must never run under ENVIRONMENT=production.")

    if candidate_url.drivername != primary_url.drivername:
        raise RuntimeError(
            f"Test database driver {candidate_url.drivername!r} does not match configured driver {primary_url.drivername!r}."
        )
    if (candidate_url.host or "").lower() != (primary_url.host or "").lower():
        raise RuntimeError(
            "Test database host does not match the configured primary database server; refusing to proceed."
        )
    if candidate_url.port != primary_url.port:
        raise RuntimeError(
            "Test database port does not match the configured primary database server; refusing to proceed."
        )

    db_name = candidate_url.database or ""
    if not _SAFE_DB_NAME_RE.fullmatch(db_name):
        raise RuntimeError(f"Unsafe test database identifier: {db_name!r}")

    lowered = db_name.lower()
    if lowered in _PROTECTED_DB_NAMES:
        raise RuntimeError(
            f"Refusing to run destructive Phase 6 tests against protected DB {db_name!r}."
        )
    if primary_url.database and lowered == primary_url.database.lower():
        raise RuntimeError(
            f"Test database {db_name!r} matches configured primary database; refusing to proceed."
        )
    if not (lowered.endswith("_test") or "_test_" in lowered):
        raise RuntimeError(
            f"Disposable test database name {db_name!r} must include '_test_' or end with '_test'."
        )
    return db_name


async def _database_exists(*, maintenance_url: URL, db_name: str) -> bool:
    admin_engine = create_async_engine(
        maintenance_url.render_as_string(hide_password=False),
        isolation_level="AUTOCOMMIT",
    )
    try:
        async with admin_engine.connect() as conn:
            found = (
                await conn.execute(
                    text("SELECT 1 FROM pg_database WHERE datname = :name"),
                    {"name": db_name},
                )
            ).scalar_one_or_none()
            return found is not None
    finally:
        await admin_engine.dispose()


async def _create_disposable_db_only(*, maintenance_url: URL, db_name: str) -> None:
    """Create a fresh disposable database without dropping any pre-existing database."""
    admin_engine = create_async_engine(
        maintenance_url.render_as_string(hide_password=False),
        isolation_level="AUTOCOMMIT",
    )
    try:
        async with admin_engine.connect() as conn:
            try:
                await conn.execute(text(f'CREATE DATABASE "{db_name}"'))
            except (ProgrammingError, DBAPIError) as exc:
                orig_name = type(getattr(exc, "orig", exc)).__name__
                if "DuplicateDatabase" in orig_name or "already exists" in str(exc).lower():
                    raise RuntimeError(
                        f"Disposable test database {db_name!r} already exists; refusing to overwrite or drop an existing database."
                    ) from exc
                raise
    finally:
        await admin_engine.dispose()


async def _migrate_and_seed_disposable_db(
    *,
    test_db_url: URL,
    api_root: str,
) -> None:
    test_url_str = _url_to_str(test_db_url)
    mig_env = os.environ.copy()
    mig_env["DATABASE_URL"] = test_url_str
    proc = await asyncio.to_thread(
        subprocess.run,
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=api_root,
        env=mig_env,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"Alembic upgrade failed on disposable test DB: {proc.stderr}")

    prev_db_env = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = test_url_str
    get_settings.cache_clear()
    await dispose_engine()
    try:
        session_factory = get_session_factory()
        async with session_factory() as db:
            async with db.begin():
                await seed_foundation(db)
    finally:
        await dispose_engine()
        if prev_db_env is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = prev_db_env
        get_settings.cache_clear()


async def _drop_disposable_db(*, maintenance_url: URL, db_name: str) -> None:
    admin_engine = create_async_engine(
        maintenance_url.render_as_string(hide_password=False),
        isolation_level="AUTOCOMMIT",
    )
    try:
        async with admin_engine.connect() as conn:
            await conn.execute(text(f'DROP DATABASE IF EXISTS "{db_name}" WITH (FORCE)'))
    finally:
        await admin_engine.dispose()


def _url_to_str(url: URL) -> str:
    return url.render_as_string(hide_password=False)


@contextmanager
def _managed_disposable_database(
    *,
    base_settings: Settings,
    explicit_test_url: str | None = None,
    api_root: str | None = None,
) -> Iterator[str]:
    """Create, migrate, seed, yield, and reliably drop only a fixture-created test database."""
    if not base_settings.DATABASE_URL:
        raise RuntimeError("DATABASE_URL must be configured to derive a disposable test database.")

    base_url = make_url(base_settings.DATABASE_URL)
    if explicit_test_url:
        test_url = make_url(explicit_test_url)
    else:
        base_prefix = base_url.database or "adx_os"
        test_url = base_url.set(database=f"{base_prefix}_phase6_test_{uuid.uuid4().hex[:12]}")

    db_name = _validate_disposable_test_db_url(
        test_url,
        primary_url=base_url,
        environment=base_settings.ENVIRONMENT,
    )
    maintenance_url = test_url.set(database="postgres")
    resolved_api_root = api_root or str(Path(__file__).resolve().parents[1])

    created_by_fixture = False
    try:
        asyncio.run(_create_disposable_db_only(maintenance_url=maintenance_url, db_name=db_name))
        created_by_fixture = True
        asyncio.run(
            _migrate_and_seed_disposable_db(
                test_db_url=test_url,
                api_root=resolved_api_root,
            )
        )
        yield _url_to_str(test_url)
    finally:
        asyncio.run(dispose_engine())
        if created_by_fixture:
            asyncio.run(_drop_disposable_db(maintenance_url=maintenance_url, db_name=db_name))
        get_settings.cache_clear()


@pytest.fixture(scope="module")
def phase6_disposable_db() -> Iterator[str]:
    """Provide an isolated disposable PostgreSQL test database for Phase 6."""
    get_settings.cache_clear()
    base_settings = Settings()
    with _managed_disposable_database(
        base_settings=base_settings,
        explicit_test_url=os.environ.get("TEST_DATABASE_URL"),
    ) as test_db_url:
        yield test_db_url


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
async def phase6_env(
    phase6_disposable_db: str,
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setenv("DATABASE_URL", phase6_disposable_db)
    monkeypatch.setenv("JWT_SECRET_KEY", _TEST_JWT_SECRET)
    monkeypatch.delenv("OWNER_BOOTSTRAP_ENABLED", raising=False)
    get_settings.cache_clear()
    login_rate_limiter.reset()
    await dispose_engine()
    try:
        yield phase6_disposable_db
    finally:
        await dispose_engine()
        login_rate_limiter.reset()
        get_settings.cache_clear()


async def _cleanup_adg_bootstrap_artifacts(
    *,
    user_ids: list[uuid.UUID] | None = None,
    membership_ids: list[uuid.UUID] | None = None,
    user_role_ids: list[uuid.UUID] | None = None,
    session_ids: list[uuid.UUID] | None = None,
    audit_log_ids: list[uuid.UUID] | None = None,
    restore_permission_code: str | None = None,
) -> None:
    """Surgically delete ONLY exact tracked test-created records, preserving pre-existing data."""
    tracked_users = list(dict.fromkeys(user_ids or []))
    tracked_memberships = list(dict.fromkeys(membership_ids or []))
    tracked_user_roles = list(dict.fromkeys(user_role_ids or []))
    tracked_sessions = list(dict.fromkeys(session_ids or []))
    tracked_audits = list(dict.fromkeys(audit_log_ids or []))

    session_factory = get_session_factory()
    async with session_factory() as db:
        audit_predicates = []
        if tracked_audits:
            audit_predicates.append(AuditLog.id.in_(tracked_audits))
        if tracked_memberships:
            audit_predicates.append(AuditLog.actor_membership_id.in_(tracked_memberships))
        if audit_predicates:
            await db.execute(delete(AuditLog).where(or_(*audit_predicates)))

        session_predicates = []
        if tracked_sessions:
            session_predicates.append(UserSession.id.in_(tracked_sessions))
        if tracked_users:
            session_predicates.append(UserSession.user_id.in_(tracked_users))
        if session_predicates:
            await db.execute(delete(UserSession).where(or_(*session_predicates)))

        ur_predicates = []
        if tracked_user_roles:
            ur_predicates.append(UserRole.id.in_(tracked_user_roles))
        if tracked_memberships:
            ur_predicates.append(UserRole.membership_id.in_(tracked_memberships))
        if ur_predicates:
            await db.execute(delete(UserRole).where(or_(*ur_predicates)))

        if tracked_memberships:
            await db.execute(
                delete(OrganisationMembership).where(
                    OrganisationMembership.id.in_(tracked_memberships)
                )
            )

        if tracked_users:
            await db.execute(delete(User).where(User.id.in_(tracked_users)))

        if restore_permission_code is not None:
            adg = (
                await db.execute(select(Organisation).where(Organisation.code == "ADG"))
            ).scalar_one()
            owner_role = (
                await db.execute(
                    select(Role).where(
                        Role.organisation_id == adg.id,
                        Role.code == "OWNER_DIRECTOR",
                    )
                )
            ).scalar_one()
            perm = (
                await db.execute(
                    select(Permission).where(Permission.code == restore_permission_code)
                )
            ).scalar_one()
            existing_rp = (
                await db.execute(
                    select(RolePermission.id).where(
                        RolePermission.organisation_id == adg.id,
                        RolePermission.role_id == owner_role.id,
                        RolePermission.permission_id == perm.id,
                    )
                )
            ).scalar_one_or_none()
            if existing_rp is None:
                db.add(
                    RolePermission(
                        organisation_id=adg.id,
                        role_id=owner_role.id,
                        permission_id=perm.id,
                    )
                )

        await db.commit()


def test_test_database_safeguard_rejects_dev_prod_and_foreign_servers() -> None:
    primary = make_url("postgresql+asyncpg://u:p@127.0.0.1:5432/adx_os")
    with pytest.raises(RuntimeError, match="production"):
        _validate_disposable_test_db_url(
            make_url("postgresql+asyncpg://u:p@127.0.0.1:5432/adx_os_test"),
            primary_url=primary,
            environment="production",
        )
    with pytest.raises(RuntimeError, match="host"):
        _validate_disposable_test_db_url(
            make_url("postgresql+asyncpg://u:p@remote-prod.example.com:5432/adx_os_test"),
            primary_url=primary,
            environment="development",
        )
    with pytest.raises(RuntimeError, match="port"):
        _validate_disposable_test_db_url(
            make_url("postgresql+asyncpg://u:p@127.0.0.1:5433/adx_os_test"),
            primary_url=primary,
            environment="development",
        )
    with pytest.raises(RuntimeError, match="protected DB"):
        _validate_disposable_test_db_url(
            make_url("postgresql+asyncpg://u:p@127.0.0.1:5432/adx_os"),
            primary_url=make_url("postgresql+asyncpg://u:p@127.0.0.1:5432/other_db"),
            environment="development",
        )
    with pytest.raises(RuntimeError, match="matches configured primary database"):
        _validate_disposable_test_db_url(
            make_url("postgresql+asyncpg://u:p@127.0.0.1:5432/my_custom_test"),
            primary_url=make_url("postgresql+asyncpg://u:p@127.0.0.1:5432/my_custom_test"),
            environment="development",
        )
    with pytest.raises(RuntimeError, match="_test"):
        _validate_disposable_test_db_url(
            make_url("postgresql+asyncpg://u:p@127.0.0.1:5432/adx_os_staging"),
            primary_url=primary,
            environment="development",
        )


def test_existing_database_collision_fails_and_never_drops_unrelated_db() -> None:
    get_settings.cache_clear()
    base_settings = Settings()
    assert base_settings.DATABASE_URL
    base_url = make_url(base_settings.DATABASE_URL)
    maintenance_url = base_url.set(database="postgres")

    unrelated_db_name = f"adx_os_unrelated_keep_test_{uuid.uuid4().hex[:8]}"
    unrelated_url = base_url.set(database=unrelated_db_name)

    asyncio.run(_create_disposable_db_only(maintenance_url=maintenance_url, db_name=unrelated_db_name))
    try:
        assert asyncio.run(
            _database_exists(maintenance_url=maintenance_url, db_name=unrelated_db_name)
        )

        with pytest.raises(RuntimeError, match="already exists"):
            with _managed_disposable_database(
                base_settings=base_settings,
                explicit_test_url=_url_to_str(unrelated_url),
            ):
                pass

        # Existing unrelated database MUST remain completely untouched and never dropped
        assert asyncio.run(
            _database_exists(maintenance_url=maintenance_url, db_name=unrelated_db_name)
        )
    finally:
        asyncio.run(_drop_disposable_db(maintenance_url=maintenance_url, db_name=unrelated_db_name))


def test_migration_failure_cleans_up_created_disposable_database(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    get_settings.cache_clear()
    base_settings = Settings()
    assert base_settings.DATABASE_URL
    base_url = make_url(base_settings.DATABASE_URL)
    maintenance_url = base_url.set(database="postgres")

    failing_db_name = f"adx_os_migfail_test_{uuid.uuid4().hex[:8]}"
    failing_url = base_url.set(database=failing_db_name)

    def _failing_alembic_run(*args, **kwargs):
        return subprocess.CompletedProcess(
            args=args[0],
            returncode=1,
            stdout="",
            stderr="simulated alembic migration failure",
        )

    monkeypatch.setattr(subprocess, "run", _failing_alembic_run)

    with pytest.raises(RuntimeError, match="simulated alembic migration failure"):
        with _managed_disposable_database(
            base_settings=base_settings,
            explicit_test_url=_url_to_str(failing_url),
        ):
            pass

    # Disposable database created before migration failure MUST be dropped cleanly
    assert not asyncio.run(
        _database_exists(maintenance_url=maintenance_url, db_name=failing_db_name)
    )


@pytest.mark.anyio
async def test_cleanup_preserves_preexisting_adg_records(phase6_env) -> None:
    """Verify cleanup removes ONLY tracked test IDs and leaves pre-existing ADG data untouched."""
    now = datetime.now(timezone.utc)
    session_factory = get_session_factory()

    pre_user_id: uuid.UUID | None = None
    pre_mem_id: uuid.UUID | None = None
    pre_ur_id: uuid.UUID | None = None
    pre_session_id: uuid.UUID | None = None
    pre_audit_ids: list[uuid.UUID] = []

    test_user_id: uuid.UUID | None = None
    test_mem_id: uuid.UUID | None = None
    test_ur_id: uuid.UUID | None = None
    test_session_id: uuid.UUID | None = None
    test_audit_id: uuid.UUID | None = None

    try:
        async with session_factory() as db:
            adg = (
                await db.execute(select(Organisation).where(Organisation.code == "ADG"))
            ).scalar_one()
            sales_role = (
                await db.execute(
                    select(Role).where(
                        Role.organisation_id == adg.id,
                        Role.code == "SALES_EXECUTIVE",
                    )
                )
            ).scalar_one()

            # Insert pre-existing ADG records (including bootstrap & permission-denial actions)
            pre_user = User(
                email=f"preexisting-{uuid.uuid4().hex[:8]}@example.com",
                full_name="Legitimate ADG User",
                password_hash=hash_password(_TEST_PASSWORD),
                is_verified=True,
                is_active=True,
            )
            test_user = User(
                email=f"testonly-{uuid.uuid4().hex[:8]}@example.com",
                full_name="Test Only User",
                password_hash=hash_password(_TEST_PASSWORD),
                is_verified=True,
                is_active=True,
            )
            db.add_all([pre_user, test_user])
            await db.flush()
            pre_user_id = pre_user.id
            test_user_id = test_user.id

            pre_mem = OrganisationMembership(
                organisation_id=adg.id,
                user_id=pre_user.id,
                status="active",
                joined_at=now,
            )
            test_mem = OrganisationMembership(
                organisation_id=adg.id,
                user_id=test_user.id,
                status="active",
                joined_at=now,
            )
            db.add_all([pre_mem, test_mem])
            await db.flush()
            pre_mem_id = pre_mem.id
            test_mem_id = test_mem.id

            pre_ur = UserRole(
                organisation_id=adg.id,
                membership_id=pre_mem.id,
                role_id=sales_role.id,
            )
            test_ur = UserRole(
                organisation_id=adg.id,
                membership_id=test_mem.id,
                role_id=sales_role.id,
            )
            db.add_all([pre_ur, test_ur])
            await db.flush()
            pre_ur_id = pre_ur.id
            test_ur_id = test_ur.id

            pre_sess = UserSession(
                user_id=pre_user.id,
                token_family_id=uuid.uuid4(),
                refresh_token_hash="a" * 64,
                token_version_snapshot=1,
                expires_at=now,
            )
            test_sess = UserSession(
                user_id=test_user.id,
                token_family_id=uuid.uuid4(),
                refresh_token_hash="b" * 64,
                token_version_snapshot=1,
                expires_at=now,
            )
            db.add_all([pre_sess, test_sess])
            await db.flush()
            pre_session_id = pre_sess.id
            test_session_id = test_sess.id

            pre_audit_sys = await AuditLogRepository.record_event(
                db,
                organisation_id=adg.id,
                actor_type="system",
                actor_membership_id=None,
                action="bootstrap.owner.provisioned",
                entity_type="organisation_membership",
                entity_id=str(pre_mem.id),
                metadata={"note": "preexisting-seal"},
            )
            pre_audit_denial = await AuditLogRepository.record_event(
                db,
                organisation_id=adg.id,
                actor_type="user",
                actor_membership_id=pre_mem.id,
                action="rbac.permission.denied",
                entity_type="endpoint",
                entity_id="/api/v1/admin/roles",
                metadata={"note": "preexisting-denial"},
            )
            test_audit = await AuditLogRepository.record_event(
                db,
                organisation_id=adg.id,
                actor_type="system",
                actor_membership_id=None,
                action="bootstrap.owner.provisioned",
                entity_type="organisation_membership",
                entity_id=str(test_mem.id),
                metadata={"note": "test-only"},
            )
            pre_audit_ids.extend([pre_audit_sys.id, pre_audit_denial.id])
            test_audit_id = test_audit.id
            await db.commit()

        # Run cleanup ONLY for tracked test IDs
        await _cleanup_adg_bootstrap_artifacts(
            user_ids=[test_user_id],
            membership_ids=[test_mem_id],
            user_role_ids=[test_ur_id],
            session_ids=[test_session_id],
            audit_log_ids=[test_audit_id],
        )

        async with session_factory() as db:
            # Test records must be deleted
            assert (await db.execute(select(User).where(User.id == test_user_id))).scalar_one_or_none() is None
            assert (
                await db.execute(
                    select(OrganisationMembership).where(OrganisationMembership.id == test_mem_id)
                )
            ).scalar_one_or_none() is None
            assert (
                await db.execute(select(UserRole).where(UserRole.id == test_ur_id))
            ).scalar_one_or_none() is None
            assert (
                await db.execute(select(UserSession).where(UserSession.id == test_session_id))
            ).scalar_one_or_none() is None
            assert (
                await db.execute(select(AuditLog).where(AuditLog.id == test_audit_id))
            ).scalar_one_or_none() is None

            # Pre-existing ADG records must remain completely untouched
            assert (await db.execute(select(User).where(User.id == pre_user_id))).scalar_one_or_none() is not None
            assert (
                await db.execute(
                    select(OrganisationMembership).where(OrganisationMembership.id == pre_mem_id)
                )
            ).scalar_one_or_none() is not None
            assert (
                await db.execute(select(UserRole).where(UserRole.id == pre_ur_id))
            ).scalar_one_or_none() is not None
            assert (
                await db.execute(select(UserSession).where(UserSession.id == pre_session_id))
            ).scalar_one_or_none() is not None
            remaining_pre_audits = (
                await db.execute(select(AuditLog).where(AuditLog.id.in_(pre_audit_ids)))
            ).scalars().all()
            assert len(remaining_pre_audits) == 2
    finally:
        # Clean up synthetic pre-existing fixture records by their exact IDs so ADG stays clean
        await _cleanup_adg_bootstrap_artifacts(
            user_ids=[pre_user_id] if pre_user_id else [],
            membership_ids=[pre_mem_id] if pre_mem_id else [],
            user_role_ids=[pre_ur_id] if pre_ur_id else [],
            session_ids=[pre_session_id] if pre_session_id else [],
            audit_log_ids=pre_audit_ids,
        )


@pytest.mark.anyio
async def test_bootstrap_disabled_by_default_and_cli_gate(
    phase6_env,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert get_settings().OWNER_BOOTSTRAP_ENABLED is False

    session_factory = get_session_factory()
    async with session_factory() as db:
        with pytest.raises(BootstrapDisabledError):
            await OwnerBootstrapService.bootstrap_owner(
                db,
                email="disabled-owner@example.com",
                full_name="Disabled Owner",
                password=_TEST_PASSWORD,
            )

    monkeypatch.setattr("sys.stdin", io.StringIO(_TEST_PASSWORD + "\n"))
    exit_code = bootstrap_cli.main(
        ["--email", "disabled-owner@example.com", "--full-name", "Disabled Owner", "--password-stdin"]
    )
    assert exit_code == 1
    captured = capsys.readouterr()
    assert "OWNER_BOOTSTRAP_FAILED" in captured.err
    assert _TEST_PASSWORD not in captured.out
    assert _TEST_PASSWORD not in captured.err


@pytest.mark.anyio
async def test_owner_bootstrap_happy_path_auth_rbac_and_repeat_rejection(
    phase6_env,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    suffix = uuid.uuid4().hex[:8]
    email = f"owner-{suffix}@example.com"
    monkeypatch.setenv("OWNER_BOOTSTRAP_ENABLED", "true")
    get_settings.cache_clear()
    settings = get_settings()

    user_ids: list[uuid.UUID] = []
    membership_ids: list[uuid.UUID] = []
    audit_log_ids: list[uuid.UUID] = []
    session_factory = get_session_factory()
    caplog.set_level(logging.INFO, logger="app.services.owner_bootstrap")

    try:
        async with session_factory() as db:
            report = await OwnerBootstrapService.bootstrap_owner(
                db,
                email=f"  {email.upper()}  ",
                full_name="Initial ADG Owner",
                password=_TEST_PASSWORD,
                settings=settings,
            )
            user_ids.append(report.user_id)
            membership_ids.append(report.membership_id)
            audit_log_ids.append(report.audit_log_id)

            assert report.organisation_code == "ADG"
            assert report.role_code == "OWNER_DIRECTOR"

            user = (
                await db.execute(select(User).where(User.id == report.user_id))
            ).scalar_one()
            assert user.email == email
            assert user.full_name == "Initial ADG Owner"
            assert user.is_verified is True
            assert user.is_active is True
            assert user.password_hash is not None
            assert verify_password(_TEST_PASSWORD, user.password_hash)

            membership = (
                await db.execute(
                    select(OrganisationMembership).where(
                        OrganisationMembership.id == report.membership_id
                    )
                )
            ).scalar_one()
            assert membership.organisation_id == report.organisation_id
            assert membership.department_id is None
            assert membership.status == "active"
            assert membership.joined_at is not None

            assignment = (
                await db.execute(
                    select(UserRole).where(
                        UserRole.organisation_id == report.organisation_id,
                        UserRole.membership_id == report.membership_id,
                    )
                )
            ).scalar_one()
            assert assignment.assigned_by_membership_id is None

            audit_row = (
                await db.execute(select(AuditLog).where(AuditLog.id == report.audit_log_id))
            ).scalar_one()
            assert audit_row.organisation_id == report.organisation_id
            assert audit_row.actor_type == "system"
            assert audit_row.actor_membership_id is None
            assert audit_row.action == "bootstrap.owner.provisioned"
            assert audit_row.entity_type == "organisation_membership"
            assert audit_row.entity_id == str(report.membership_id)
            assert _TEST_PASSWORD not in str(audit_row.event_metadata)
            assert user.password_hash not in str(audit_row.event_metadata)

        for rec in caplog.records:
            assert _TEST_PASSWORD not in rec.getMessage()

        app = create_app()
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://localhost:3000") as client:
            login_resp = await client.post(
                "/api/v1/auth/login",
                json={"email": email, "password": _TEST_PASSWORD},
            )
            assert login_resp.status_code == 200
            bearer = {"Authorization": f"Bearer {login_resp.json()['access_token']}"}

            ctx_resp = await client.get("/api/v1/auth/context", headers=bearer)
            assert ctx_resp.status_code == 200
            assert ctx_resp.json()["organisation"]["code"] == "ADG"
            assert ctx_resp.json()["department"] is None

            perm_resp = await client.get("/api/v1/auth/permissions", headers=bearer)
            assert perm_resp.status_code == 200
            assert perm_resp.json()["roles"] == ["OWNER_DIRECTOR"]
            assert len(perm_resp.json()["permissions"]) == len(GLOBAL_PERMISSIONS)

            assert (await client.get("/api/v1/admin/roles", headers=bearer)).status_code == 200
            assert (
                await client.get("/api/v1/admin/memberships", headers=bearer)
            ).status_code == 200

        async with session_factory() as db:
            with pytest.raises(BootstrapAlreadyCompletedError):
                await OwnerBootstrapService.bootstrap_owner(
                    db,
                    email=f"second-{suffix}@example.com",
                    full_name="Second Owner",
                    password=_TEST_PASSWORD,
                    settings=settings,
                )
    finally:
        await _cleanup_adg_bootstrap_artifacts(
            user_ids=user_ids,
            membership_ids=membership_ids,
            audit_log_ids=audit_log_ids,
        )


@pytest.mark.anyio
async def test_audit_seal_blocks_bootstrap_even_when_no_owner_or_after_revocation(
    phase6_env,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    suffix = uuid.uuid4().hex[:8]
    monkeypatch.setenv("OWNER_BOOTSTRAP_ENABLED", "true")
    get_settings.cache_clear()
    settings = get_settings()

    user_ids: list[uuid.UUID] = []
    membership_ids: list[uuid.UUID] = []
    audit_log_ids: list[uuid.UUID] = []
    session_factory = get_session_factory()

    try:
        # Case 1: Pre-existing bootstrap audit event in ADG with 0 users/memberships/assignments
        async with session_factory() as db:
            adg = (
                await db.execute(select(Organisation).where(Organisation.code == "ADG"))
            ).scalar_one()
            seal_audit = await AuditLogRepository.record_event(
                db,
                organisation_id=adg.id,
                actor_type="system",
                actor_membership_id=None,
                action="bootstrap.owner.provisioned",
                entity_type="organisation_membership",
                entity_id=str(uuid.uuid4()),
                metadata={"organisation_code": "ADG", "role_code": "OWNER_DIRECTOR"},
            )
            audit_log_ids.append(seal_audit.id)
            await db.commit()

        async with session_factory() as db:
            with pytest.raises(BootstrapAlreadyCompletedError):
                await OwnerBootstrapService.bootstrap_owner(
                    db,
                    email=f"blocked-seal-{suffix}@example.com",
                    full_name="Blocked By Seal",
                    password=_TEST_PASSWORD,
                    settings=settings,
                )
            assert (await db.execute(select(User))).scalars().all() == []
            assert (await db.execute(select(OrganisationMembership))).scalars().all() == []

        await _cleanup_adg_bootstrap_artifacts(audit_log_ids=audit_log_ids)
        audit_log_ids.clear()

        # Case 2: Valid bootstrap -> Owner membership revoked & UserRole deleted -> still blocked
        async with session_factory() as db:
            report = await OwnerBootstrapService.bootstrap_owner(
                db,
                email=f"revoked-own-{suffix}@example.com",
                full_name="Revoked Owner",
                password=_TEST_PASSWORD,
                settings=settings,
            )
            user_ids.append(report.user_id)
            membership_ids.append(report.membership_id)
            audit_log_ids.append(report.audit_log_id)

            await db.execute(
                delete(UserRole).where(
                    UserRole.organisation_id == report.organisation_id,
                    UserRole.membership_id == report.membership_id,
                )
            )
            m_row = (
                await db.execute(
                    select(OrganisationMembership).where(
                        OrganisationMembership.id == report.membership_id
                    )
                )
            ).scalar_one()
            m_row.status = "revoked"
            m_row.revoked_at = datetime.now(timezone.utc)
            await db.commit()

        async with session_factory() as db:
            with pytest.raises(BootstrapAlreadyCompletedError):
                await OwnerBootstrapService.bootstrap_owner(
                    db,
                    email=f"replacement-{suffix}@example.com",
                    full_name="Unauthorized Replacement",
                    password=_TEST_PASSWORD,
                    settings=settings,
                )
            users_count = len((await db.execute(select(User))).scalars().all())
            assert users_count == 1
    finally:
        await _cleanup_adg_bootstrap_artifacts(
            user_ids=user_ids,
            membership_ids=membership_ids,
            audit_log_ids=audit_log_ids,
        )


@pytest.mark.anyio
async def test_incomplete_owner_director_missing_one_permission_fails_safely(
    phase6_env,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    suffix = uuid.uuid4().hex[:8]
    monkeypatch.setenv("OWNER_BOOTSTRAP_ENABLED", "true")
    get_settings.cache_clear()
    settings = get_settings()

    missing_code = "settings.workspace.update"
    user_ids: list[uuid.UUID] = []
    membership_ids: list[uuid.UUID] = []
    audit_log_ids: list[uuid.UUID] = []
    session_factory = get_session_factory()

    try:
        async with session_factory() as db:
            adg = (
                await db.execute(select(Organisation).where(Organisation.code == "ADG"))
            ).scalar_one()
            owner_role = (
                await db.execute(
                    select(Role).where(
                        Role.organisation_id == adg.id,
                        Role.code == "OWNER_DIRECTOR",
                    )
                )
            ).scalar_one()
            perm = (
                await db.execute(
                    select(Permission).where(Permission.code == missing_code)
                )
            ).scalar_one()
            await db.execute(
                delete(RolePermission).where(
                    RolePermission.organisation_id == adg.id,
                    RolePermission.role_id == owner_role.id,
                    RolePermission.permission_id == perm.id,
                )
            )
            await db.commit()

        async with session_factory() as db:
            with pytest.raises(BootstrapPrerequisiteError):
                await OwnerBootstrapService.bootstrap_owner(
                    db,
                    email=f"incomplete-{suffix}@example.com",
                    full_name="Incomplete Role Check",
                    password=_TEST_PASSWORD,
                    settings=settings,
                )
            assert (await db.execute(select(User))).scalars().all() == []
            assert (await db.execute(select(OrganisationMembership))).scalars().all() == []
            assert (await db.execute(select(UserRole))).scalars().all() == []
            assert (
                await db.execute(
                    select(AuditLog).where(
                        AuditLog.action == "bootstrap.owner.provisioned"
                    )
                )
            ).scalars().all() == []

        async with session_factory() as db:
            db.add(
                RolePermission(
                    organisation_id=adg.id,
                    role_id=owner_role.id,
                    permission_id=perm.id,
                )
            )
            await db.commit()

        async with session_factory() as db:
            report = await OwnerBootstrapService.bootstrap_owner(
                db,
                email=f"restored-{suffix}@example.com",
                full_name="Restored Role Owner",
                password=_TEST_PASSWORD,
                settings=settings,
            )
            user_ids.append(report.user_id)
            membership_ids.append(report.membership_id)
            audit_log_ids.append(report.audit_log_id)
            assert report.role_code == "OWNER_DIRECTOR"
    finally:
        await _cleanup_adg_bootstrap_artifacts(
            user_ids=user_ids,
            membership_ids=membership_ids,
            audit_log_ids=audit_log_ids,
            restore_permission_code=missing_code,
        )


@pytest.mark.anyio
async def test_concurrent_owner_bootstrap_serializes_under_adg_lock(
    phase6_env,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    suffix = uuid.uuid4().hex[:8]
    monkeypatch.setenv("OWNER_BOOTSTRAP_ENABLED", "true")
    get_settings.cache_clear()
    settings = get_settings()

    user_ids: list[uuid.UUID] = []
    membership_ids: list[uuid.UUID] = []
    audit_log_ids: list[uuid.UUID] = []
    session_factory = get_session_factory()

    async def _attempt(idx: int) -> BootstrapReport:
        async with session_factory() as db:
            return await OwnerBootstrapService.bootstrap_owner(
                db,
                email=f"conc-{idx}-{suffix}@example.com",
                full_name=f"Concurrent Owner {idx}",
                password=_TEST_PASSWORD,
                settings=settings,
            )

    try:
        results = await asyncio.gather(_attempt(1), _attempt(2), return_exceptions=True)
        successes = [res for res in results if isinstance(res, BootstrapReport)]
        failures = [res for res in results if isinstance(res, BootstrapAlreadyCompletedError)]

        assert len(successes) == 1
        assert len(failures) == 1
        user_ids.append(successes[0].user_id)
        membership_ids.append(successes[0].membership_id)
        audit_log_ids.append(successes[0].audit_log_id)

        async with session_factory() as db:
            users = (await db.execute(select(User))).scalars().all()
            memberships = (await db.execute(select(OrganisationMembership))).scalars().all()
            audits = (
                await db.execute(
                    select(AuditLog).where(AuditLog.action == "bootstrap.owner.provisioned")
                )
            ).scalars().all()
            assert len(users) == 1
            assert len(memberships) == 1
            assert len(audits) == 1
    finally:
        await _cleanup_adg_bootstrap_artifacts(
            user_ids=user_ids,
            membership_ids=membership_ids,
            audit_log_ids=audit_log_ids,
        )


@pytest.mark.anyio
async def test_email_conflict_audit_rollback_recovery_and_cli_security(
    phase6_env,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    suffix = uuid.uuid4().hex[:8]
    email = f"recover-{suffix}@example.com"
    monkeypatch.setenv("OWNER_BOOTSTRAP_ENABLED", "true")
    get_settings.cache_clear()
    settings = get_settings()

    user_ids: list[uuid.UUID] = []
    membership_ids: list[uuid.UUID] = []
    audit_log_ids: list[uuid.UUID] = []
    session_factory = get_session_factory()

    try:
        # 1. Weak password rejected cleanly without DB writes
        async with session_factory() as db:
            with pytest.raises(BootstrapValidationError):
                await OwnerBootstrapService.bootstrap_owner(
                    db,
                    email=email,
                    full_name="Weak Password User",
                    password="weak",
                    settings=settings,
                )

        # 2. Existing global user email collision fails cleanly without modifying existing user
        async with session_factory() as db:
            existing_user = User(
                email=email,
                full_name="Existing Global Identity",
                password_hash=hash_password("Other!StrongPassword#2026"),
                auth_provider="local",
                is_verified=True,
                is_active=True,
            )
            db.add(existing_user)
            await db.flush()
            user_ids.append(existing_user.id)
            original_hash = existing_user.password_hash
            await db.commit()

        async with session_factory() as db:
            with pytest.raises(BootstrapConflictError):
                await OwnerBootstrapService.bootstrap_owner(
                    db,
                    email=email,
                    full_name="Collision Attempt",
                    password=_TEST_PASSWORD,
                    settings=settings,
                )
            reloaded = (
                await db.execute(select(User).where(User.email == email))
            ).scalar_one()
            assert reloaded.password_hash == original_hash
            assert (await db.execute(select(OrganisationMembership))).scalars().all() == []

        await _cleanup_adg_bootstrap_artifacts(user_ids=user_ids)
        user_ids.clear()

        # 3. Simulated audit persistence failure rolls back entire transaction cleanly; retry succeeds
        original_record_event = AuditLogRepository.record_event

        async def _failing_record_event(*args, **kwargs):
            raise RuntimeError("simulated-audit-failure")

        monkeypatch.setattr(AuditLogRepository, "record_event", _failing_record_event)
        async with session_factory() as db:
            with pytest.raises(RuntimeError, match="simulated-audit-failure"):
                await OwnerBootstrapService.bootstrap_owner(
                    db,
                    email=email,
                    full_name="Rollback Recovery Owner",
                    password=_TEST_PASSWORD,
                    settings=settings,
                )

        async with session_factory() as db:
            assert (await db.execute(select(User))).scalars().all() == []
            assert (await db.execute(select(OrganisationMembership))).scalars().all() == []
            assert (await db.execute(select(UserRole))).scalars().all() == []

        monkeypatch.setattr(AuditLogRepository, "record_event", original_record_event)

        # 4. CLI rejects --password flag and executes securely via --password-stdin in disposable DB
        parser = bootstrap_cli.build_parser()
        with pytest.raises(SystemExit):
            parser.parse_args(
                ["--email", email, "--full-name", "CLI Owner", "--password", _TEST_PASSWORD]
            )

        await dispose_engine()
        cli_env = os.environ.copy()
        cli_env["DATABASE_URL"] = phase6_env
        cli_env["OWNER_BOOTSTRAP_ENABLED"] = "true"
        cli_env["JWT_SECRET_KEY"] = _TEST_JWT_SECRET
        service_root = str(Path(__file__).resolve().parents[1])

        proc = await asyncio.to_thread(
            subprocess.run,
            [
                sys.executable,
                "-m",
                "app.cli.bootstrap_owner",
                "--email",
                email,
                "--full-name",
                "CLI Owner",
                "--password-stdin",
            ],
            input=_TEST_PASSWORD + "\n",
            text=True,
            capture_output=True,
            cwd=service_root,
            env=cli_env,
            check=False,
        )
        assert proc.returncode == 0, proc.stderr
        assert "OWNER_BOOTSTRAP_OK" in proc.stdout
        assert "ORGANISATION: ADG" in proc.stdout
        assert "ROLE: OWNER_DIRECTOR" in proc.stdout
        assert _TEST_PASSWORD not in proc.stdout
        assert _TEST_PASSWORD not in proc.stderr

        output_values = dict(
            line.split(": ", 1)
            for line in proc.stdout.splitlines()
            if ": " in line
        )
        user_ids.append(uuid.UUID(output_values["USER_ID"]))
        membership_ids.append(uuid.UUID(output_values["MEMBERSHIP_ID"]))
        audit_log_ids.append(uuid.UUID(output_values["AUDIT_LOG_ID"]))
    finally:
        await _cleanup_adg_bootstrap_artifacts(
            user_ids=user_ids,
            membership_ids=membership_ids,
            audit_log_ids=audit_log_ids,
        )


def test_cli_getpass_warning_aborts_without_visible_fallback(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("OWNER_BOOTSTRAP_ENABLED", "true")
    get_settings.cache_clear()

    def _forbid_db_access():
        raise AssertionError("Database session factory must not be called when getpass fails.")

    monkeypatch.setattr(bootstrap_cli, "get_session_factory", _forbid_db_access)

    # 1. Real getpass fallback via non-console StringIO triggers GetPassWarning and aborts
    #    before fallback_getpass can read the visible passwords from stdin.
    monkeypatch.setattr(
        "sys.stdin",
        io.StringIO(f"{_TEST_PASSWORD}\n{_TEST_PASSWORD}\n"),
    )
    exit_code = bootstrap_cli.main(
        ["--email", "fallback-block@example.com", "--full-name", "Fallback Blocked"]
    )
    assert exit_code == 1
    captured = capsys.readouterr()
    assert "OWNER_BOOTSTRAP_FAILED" in captured.err
    assert "--password-stdin" in captured.err
    assert _TEST_PASSWORD not in captured.out
    assert _TEST_PASSWORD not in captured.err

    # 2. Explicit GetPassWarning raised/warned by getpass.getpass aborts safely as well.
    def _warn_getpass(prompt: str = "", stream=None) -> str:
        warnings.warn("Can not control echo on the terminal.", getpass.GetPassWarning, stacklevel=2)
        return _TEST_PASSWORD

    monkeypatch.setattr(getpass, "getpass", _warn_getpass)
    exit_code_warn = bootstrap_cli.main(
        ["--email", "warn-block@example.com", "--full-name", "Warning Blocked"]
    )
    assert exit_code_warn == 1
    captured_warn = capsys.readouterr()
    assert "OWNER_BOOTSTRAP_FAILED" in captured_warn.err
    assert "--password-stdin" in captured_warn.err
    assert _TEST_PASSWORD not in captured_warn.out
    assert _TEST_PASSWORD not in captured_warn.err
    get_settings.cache_clear()


def test_cli_password_confirmation_mismatch_aborts_without_db_access(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("OWNER_BOOTSTRAP_ENABLED", "true")
    get_settings.cache_clear()

    prompts = iter([_TEST_PASSWORD, "Different!Password#2026"])
    monkeypatch.setattr(getpass, "getpass", lambda prompt="": next(prompts))

    def _forbid_db_access():
        raise AssertionError("Database session factory must not be called on password mismatch.")

    monkeypatch.setattr(bootstrap_cli, "get_session_factory", _forbid_db_access)

    exit_code = bootstrap_cli.main(
        ["--email", "mismatch@example.com", "--full-name", "Mismatch User"]
    )
    assert exit_code == 1
    captured = capsys.readouterr()
    assert "Password confirmation did not match." in captured.err
    assert _TEST_PASSWORD not in captured.out
    assert _TEST_PASSWORD not in captured.err
    assert "Different!Password#2026" not in captured.out
    assert "Different!Password#2026" not in captured.err
    get_settings.cache_clear()
