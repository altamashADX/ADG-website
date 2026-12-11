"""Phase 8.2 Step 1 tests: structured logging, JSON redaction, and pure ASGI correlation."""

from __future__ import annotations

import asyncio
import json
import logging
import uuid
from collections.abc import AsyncIterator, Iterator
from datetime import datetime, timezone

import pytest
from fastapi import APIRouter
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.exc import OperationalError

from app.core.config import get_settings
from app.core.logging import (
    StructuredJsonFormatter,
    configure_logging,
    get_current_request_id,
)
from app.core.rate_limit import login_rate_limiter
from app.core.security import hash_password
from app.db.session import dispose_engine, get_session_factory
from app.main import create_app
from app.models.audit import AuditLog
from app.models.organisation import Organisation
from app.models.rbac import Permission, Role, RolePermission, UserRole
from app.models.user import OrganisationMembership, User
from tests.disposable_db import managed_disposable_database

_TEST_JWT_SECRET = "phase8-2-step1-jwt-secret-key-at-least-32-chars"
_TEST_PASSWORD = "Phase82!StrongPassword#2026"


@pytest.fixture(scope="module")
def phase82_step1_disposable_db() -> Iterator[str]:
    with managed_disposable_database("phase82_s1", seed=True) as test_db_url:
        yield test_db_url


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
async def step1_env(
    phase82_step1_disposable_db: str,
    monkeypatch: pytest.MonkeyPatch,
) -> AsyncIterator[str]:
    monkeypatch.setenv("DATABASE_URL", phase82_step1_disposable_db)
    monkeypatch.setenv("JWT_SECRET_KEY", _TEST_JWT_SECRET)
    monkeypatch.setenv("LOG_LEVEL", "INFO")
    monkeypatch.setenv("LOG_FORMAT", "json")
    get_settings.cache_clear()
    login_rate_limiter.reset()
    await dispose_engine()
    assert get_current_request_id() is None
    try:
        yield phase82_step1_disposable_db
    finally:
        assert get_current_request_id() is None
        await dispose_engine()
        login_rate_limiter.reset()
        get_settings.cache_clear()


@pytest.mark.anyio
async def test_request_id_generation_validation_and_context_reset(
    step1_env: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    app = create_app()
    probe_router = APIRouter(prefix="/api/v1/_test-telemetry")

    @probe_router.get("/state-check")
    async def state_check() -> dict[str, str | None]:
        req_id = get_current_request_id()
        # Explicit correlation keys in extra={} must never raise LogRecord KeyError
        logging.getLogger("app.security").info(
            "telemetry.explicit_extra_probe",
            extra={"request_id": req_id, "organisation_id": "probe-org"},
        )
        return {"context_request_id": req_id}

    @probe_router.get("/db-failure")
    async def db_failure() -> dict[str, str]:
        raise OperationalError(
            "SELECT * FROM secrets_table WHERE secret='top-secret-sql'",
            {},
            Exception("underlying host details 10.0.0.5"),
        )

    @probe_router.get("/unhandled-failure")
    async def unhandled_failure() -> dict[str, str]:
        raise RuntimeError("unhandled secret internal-host=10.0.0.9")

    app.include_router(probe_router)

    with caplog.at_level(logging.INFO, logger="app"):
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://localhost:3000",
        ) as client:
            # 1. Missing X-Request-ID generates a valid UUIDv4 and resets afterwards
            r_missing = await client.get("/api/v1/_test-telemetry/state-check")
            assert r_missing.status_code == 200
            generated_id = r_missing.headers.get("X-Request-ID")
            assert generated_id is not None
            parsed_gen = uuid.UUID(generated_id)
            assert parsed_gen.version == 4
            assert r_missing.json()["context_request_id"] == generated_id
            assert get_current_request_id() is None

            # 2. Invalid non-UUID X-Request-ID is replaced with a fresh UUIDv4
            r_invalid = await client.get(
                "/api/v1/_test-telemetry/state-check",
                headers={"X-Request-ID": "not-a-valid-uuid-at-all"},
            )
            assert r_invalid.status_code == 200
            replaced_id = r_invalid.headers.get("X-Request-ID")
            assert replaced_id is not None
            assert replaced_id != "not-a-valid-uuid-at-all"
            assert uuid.UUID(replaced_id).version == 4
            assert get_current_request_id() is None

            # 3. Valid client X-Request-ID is preserved intact
            client_uuid = str(uuid.uuid4())
            r_valid = await client.get(
                "/api/v1/health",
                headers={"X-Request-ID": client_uuid},
            )
            assert r_valid.status_code == 200
            assert r_valid.headers.get("X-Request-ID") == client_uuid
            assert r_valid.headers.get("X-Content-Type-Options") == "nosniff"
            assert r_valid.headers.get("X-Frame-Options") == "DENY"
            assert get_current_request_id() is None

            # 4. Simulated SQLAlchemyError returns generic 500 with X-Request-ID & safe telemetry
            r_db_err = await client.get("/api/v1/_test-telemetry/db-failure")
            assert r_db_err.status_code == 500
            assert r_db_err.json() == {"detail": "Internal server error."}
            db_err_req_id = r_db_err.headers.get("X-Request-ID")
            assert db_err_req_id is not None
            uuid.UUID(db_err_req_id)
            assert get_current_request_id() is None

            # 5. Generic unhandled RuntimeError returns generic 500 with X-Request-ID & telemetry
            r_unhandled = await client.get("/api/v1/_test-telemetry/unhandled-failure")
            assert r_unhandled.status_code == 500
            assert r_unhandled.json() == {"detail": "Internal server error."}
            unhandled_req_id = r_unhandled.headers.get("X-Request-ID")
            assert unhandled_req_id is not None
            uuid.UUID(unhandled_req_id)
            assert r_unhandled.headers.get("X-Content-Type-Options") == "nosniff"
            assert r_unhandled.headers.get("X-Frame-Options") == "DENY"
            assert get_current_request_id() is None

    db_fail_logs = [
        rec for rec in caplog.records if rec.message == "db.operation.failed"
    ]
    assert len(db_fail_logs) == 1
    assert db_fail_logs[0].request_id == db_err_req_id
    assert db_fail_logs[0].exception_type == "OperationalError"
    formatted = StructuredJsonFormatter().format(db_fail_logs[0])
    parsed_json = json.loads(formatted)
    assert parsed_json["request_id"] == db_err_req_id
    assert "top-secret-sql" not in formatted
    assert "10.0.0.5" not in formatted

    unhandled_logs = [
        rec for rec in caplog.records if rec.message == "http.request.unhandled_exception"
    ]
    assert len(unhandled_logs) == 1
    assert unhandled_logs[0].request_id == unhandled_req_id
    assert unhandled_logs[0].exception_type == "RuntimeError"
    unhandled_json = StructuredJsonFormatter().format(unhandled_logs[0])
    assert "10.0.0.9" not in unhandled_json

    completed_unhandled = [
        rec
        for rec in caplog.records
        if rec.message == "http.request.completed" and rec.request_id == unhandled_req_id
    ]
    assert len(completed_unhandled) == 1
    assert completed_unhandled[0].status_code == 500


def test_structured_json_formatter_redacts_sensitive_fields() -> None:
    formatter = StructuredJsonFormatter()
    record = logging.LogRecord(
        name="app.security",
        level=logging.WARNING,
        pathname=__file__,
        lineno=1,
        msg="auth.test.event",
        args=(),
        exc_info=None,
    )
    record.request_id = "11111111-1111-4111-8111-111111111111"
    record.authorization = "Bearer top.secret.jwt"
    record.csrf_token = "csrf-raw-value"
    record.x_hyphenated = {"x-api-key": "raw-api-key-123", "private-key": "raw-priv-key"}
    record.headers_list = [{"Authorization": "Bearer list-secret"}, {"safe_key": "ok"}]
    record.nested = {
        "new_password": "MySecret!Password",
        "refresh_token": "session.rawsecret",
        "token_family_id": "22222222-2222-4222-8222-222222222222",
    }
    record.token_version = 3

    rendered = formatter.format(record)
    data = json.loads(rendered)
    assert data["request_id"] == "11111111-1111-4111-8111-111111111111"
    assert data["authorization"] == "[REDACTED]"
    assert data["csrf_token"] == "[REDACTED]"
    assert data["x_hyphenated"]["x-api-key"] == "[REDACTED]"
    assert data["x_hyphenated"]["private-key"] == "[REDACTED]"
    assert data["headers_list"][0]["Authorization"] == "[REDACTED]"
    assert data["headers_list"][1]["safe_key"] == "ok"
    assert data["nested"]["new_password"] == "[REDACTED]"
    assert data["nested"]["refresh_token"] == "[REDACTED]"
    assert data["nested"]["token_family_id"] == "22222222-2222-4222-8222-222222222222"
    assert data["token_version"] == 3
    assert "top.secret.jwt" not in rendered
    assert "MySecret!Password" not in rendered
    assert "csrf-raw-value" not in rendered
    assert "raw-api-key-123" not in rendered
    assert "raw-priv-key" not in rendered
    assert "list-secret" not in rendered


def test_text_log_format_renders_correlated_request_id() -> None:
    configure_logging(level="INFO", log_format="text")
    try:
        app_logger = logging.getLogger("app")
        handler = next(
            h for h in app_logger.handlers if getattr(h, "_adx_structured_handler", False)
        )
        assert handler.formatter is not None
        record = app_logger.makeRecord(
            "app.security",
            logging.INFO,
            __file__,
            1,
            "text.format.probe",
            (),
            None,
        )
        rendered = handler.formatter.format(record)
        assert "[app.security] [req=None] text.format.probe" in rendered
    finally:
        configure_logging(level="INFO", log_format="json")


@pytest.mark.anyio
async def test_concurrent_requests_isolate_correlation_and_tenant_context(
    step1_env: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    suffix = uuid.uuid4().hex[:8]
    now = datetime.now(timezone.utc)
    session_factory = get_session_factory()

    async with session_factory() as db:
        org_a = (
            await db.execute(select(Organisation).where(Organisation.code == "ADG"))
        ).scalar_one()
        org_b = Organisation(
            code=f"P82B{suffix.upper()}",
            name=f"Step1 Conc Org B {suffix}",
            slug=f"p82b-{suffix}",
            is_active=True,
            settings={},
        )
        user_a = User(
            email=f"p82-conca-{suffix}@example.com",
            full_name="Concurrent User A",
            password_hash=hash_password(_TEST_PASSWORD),
            is_active=True,
            is_verified=True,
        )
        user_b = User(
            email=f"p82-concb-{suffix}@example.com",
            full_name="Concurrent User B",
            password_hash=hash_password(_TEST_PASSWORD),
            is_active=True,
            is_verified=True,
        )
        db.add_all([org_b, user_a, user_b])
        await db.flush()

        mem_a = OrganisationMembership(
            organisation_id=org_a.id,
            user_id=user_a.id,
            status="active",
            joined_at=now,
        )
        mem_b = OrganisationMembership(
            organisation_id=org_b.id,
            user_id=user_b.id,
            status="active",
            joined_at=now,
        )
        db.add_all([mem_a, mem_b])
        await db.commit()
        org_a_id, org_b_id = org_a.id, org_b.id
        mem_a_id, mem_b_id = mem_a.id, mem_b.id
        email_a, email_b = user_a.email, user_b.email

    app = create_app()
    req_a = str(uuid.uuid4())
    req_b = str(uuid.uuid4())

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://localhost:3000",
    ) as client:
        login_a = await client.post(
            "/api/v1/auth/login",
            json={"email": email_a, "password": _TEST_PASSWORD},
        )
        client.cookies.clear()
        login_b = await client.post(
            "/api/v1/auth/login",
            json={"email": email_b, "password": _TEST_PASSWORD},
        )
        client.cookies.clear()
        token_a = login_a.json()["access_token"]
        token_b = login_b.json()["access_token"]

        with caplog.at_level(logging.INFO, logger="app"):
            resp_a, resp_b = await asyncio.gather(
                client.get(
                    "/api/v1/auth/permissions",
                    headers={"Authorization": f"Bearer {token_a}", "X-Request-ID": req_a},
                ),
                client.get(
                    "/api/v1/auth/permissions",
                    headers={"Authorization": f"Bearer {token_b}", "X-Request-ID": req_b},
                ),
            )

    assert resp_a.status_code == 200 and resp_b.status_code == 200
    assert resp_a.headers["X-Request-ID"] == req_a
    assert resp_b.headers["X-Request-ID"] == req_b

    comp_a = [
        rec
        for rec in caplog.records
        if rec.message == "http.request.completed" and rec.request_id == req_a
    ]
    comp_b = [
        rec
        for rec in caplog.records
        if rec.message == "http.request.completed" and rec.request_id == req_b
    ]
    assert len(comp_a) == 1 and len(comp_b) == 1
    assert comp_a[0].organisation_id == str(org_a_id)
    assert comp_a[0].actor_membership_id == str(mem_a_id)
    assert comp_b[0].organisation_id == str(org_b_id)
    assert comp_b[0].actor_membership_id == str(mem_b_id)
    assert get_current_request_id() is None


@pytest.mark.anyio
async def test_request_id_propagates_to_audit_logs_and_auth_telemetry_redacts_secrets(
    step1_env: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    suffix = uuid.uuid4().hex[:8]
    email = f"p82-s1-{suffix}@example.com"
    now = datetime.now(timezone.utc)
    session_factory = get_session_factory()

    async with session_factory() as db:
        adg = (
            await db.execute(select(Organisation).where(Organisation.code == "ADG"))
        ).scalar_one()
        perm = (
            await db.execute(
                select(Permission).where(Permission.code == "administration.role.manage")
            )
        ).scalar_one()
        perm_read = (
            await db.execute(
                select(Permission).where(Permission.code == "administration.role.read")
            )
        ).scalar_one()

        user = User(
            email=email,
            full_name="Step1 Telemetry User",
            password_hash=hash_password(_TEST_PASSWORD),
            is_active=True,
            is_verified=True,
        )
        db.add(user)
        await db.flush()

        mem = OrganisationMembership(
            organisation_id=adg.id,
            user_id=user.id,
            status="active",
            joined_at=now,
        )
        role = Role(
            organisation_id=adg.id,
            code=f"P82_MGR_{suffix.upper()}",
            name="Step1 Manager",
            description="Step1 telemetry test role",
            is_system=False,
            is_active=True,
        )
        db.add_all([mem, role])
        await db.flush()

        db.add_all(
            [
                RolePermission(organisation_id=adg.id, role_id=role.id, permission_id=perm.id),
                RolePermission(organisation_id=adg.id, role_id=role.id, permission_id=perm_read.id),
                UserRole(organisation_id=adg.id, membership_id=mem.id, role_id=role.id),
            ]
        )
        await db.commit()
        adg_id = adg.id
        mem_id = mem.id

    app = create_app()
    bogus_token = "totally.invalid.secret-bearer-token-value"

    with caplog.at_level(logging.INFO, logger="app"):
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://localhost:3000",
        ) as client:
            # Invalid Bearer token emits auth failure telemetry without token disclosure
            r_bad_auth = await client.get(
                "/api/v1/auth/me",
                headers={"Authorization": f"Bearer {bogus_token}"},
            )
            assert r_bad_auth.status_code == 401
            assert r_bad_auth.headers.get("Cache-Control") == "no-store"
            bad_auth_req_id = r_bad_auth.headers.get("X-Request-ID")
            assert bad_auth_req_id is not None

            # Login cleanly
            r_login = await client.post(
                "/api/v1/auth/login",
                json={"email": email, "password": _TEST_PASSWORD},
            )
            assert r_login.status_code == 200
            bearer = {"Authorization": f"Bearer {r_login.json()['access_token']}"}
            client.cookies.clear()

            # 1. Governance mutation WITHOUT X-Request-ID still records generated UUID in audit_logs
            r_create = await client.post(
                "/api/v1/admin/roles",
                headers=bearer,
                json={
                    "code": f"P82_AUD_{suffix.upper()}",
                    "name": "Step1 Audited Role",
                    "permission_codes": ["administration.role.read"],
                },
            )
            assert r_create.status_code == 201
            gov_req_id = uuid.UUID(r_create.headers["X-Request-ID"])

            # 2. 403 RBAC denial WITHOUT X-Request-ID records generated UUID in audit_logs
            r_denied = await client.get("/api/v1/admin/memberships", headers=bearer)
            assert r_denied.status_code == 403
            denied_req_id = uuid.UUID(r_denied.headers["X-Request-ID"])

    async with session_factory() as db:
        gov_audit = (
            await db.execute(
                select(AuditLog).where(
                    AuditLog.organisation_id == adg_id,
                    AuditLog.action == "rbac.role.created",
                    AuditLog.request_id == gov_req_id,
                )
            )
        ).scalar_one_or_none()
        assert gov_audit is not None

        denied_audit = (
            await db.execute(
                select(AuditLog).where(
                    AuditLog.organisation_id == adg_id,
                    AuditLog.actor_membership_id == mem_id,
                    AuditLog.action == "rbac.permission.denied",
                    AuditLog.request_id == denied_req_id,
                )
            )
        ).scalar_one_or_none()
        assert denied_audit is not None

    # Confirm telemetry logs correlated IDs and never leaked credentials/tokens
    completed_denied = [
        rec
        for rec in caplog.records
        if rec.message == "http.request.completed" and rec.request_id == str(denied_req_id)
    ]
    assert len(completed_denied) == 1
    assert completed_denied[0].organisation_id == str(adg_id)
    assert completed_denied[0].actor_membership_id == str(mem_id)
    assert completed_denied[0].status_code == 403

    rejected_auth_logs = [
        rec
        for rec in caplog.records
        if rec.message == "auth.token.rejected" and rec.request_id == bad_auth_req_id
    ]
    assert len(rejected_auth_logs) == 1

    all_serialized = "\n".join(
        StructuredJsonFormatter().format(rec) for rec in caplog.records
    )
    assert bogus_token not in all_serialized
    assert _TEST_PASSWORD not in all_serialized
    assert get_current_request_id() is None
