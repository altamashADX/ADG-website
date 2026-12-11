"""Phase 8.2 Step 3 tests: read-only Audit Log API, redaction, and non-recursive access audit."""

from __future__ import annotations

import asyncio
import json
import logging
import uuid
from collections.abc import AsyncIterator, Iterator
from datetime import datetime, timedelta, timezone

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, select, text
from sqlalchemy.exc import DBAPIError

from app.core.config import get_settings
from app.core.rate_limit import login_rate_limiter, refresh_rate_limiter
from app.core.security import hash_password
from app.db.session import dispose_engine, get_session_factory
from app.main import create_app
from app.models.audit import AuditLog
from app.models.organisation import Organisation
from app.models.rbac import Permission, Role, RolePermission, UserRole
from app.models.session import UserSession
from app.models.user import OrganisationMembership, User
from app.repositories.audit_log import AuditLogRepository
from app.services import audit_log as audit_log_service_module
from app.services.audit_log import (
    AUDIT_LOG_ACCESSED_ACTION,
    AuditLogService,
)
from app.services.membership import CurrentPrincipal
from app.services.rbac import AuthorizedPrincipal
from app.services.rbac_governance import AuditRequestContext
from tests.disposable_db import managed_disposable_database

_TEST_JWT_SECRET = "phase8-2-step3-jwt-secret-key-at-least-32-chars"
_TEST_PASSWORD = "Phase82S3!StrongPassword#2026"


@pytest.fixture(scope="module")
def phase82_step3_disposable_db() -> Iterator[str]:
    with managed_disposable_database("phase82_s3", seed=True) as test_db_url:
        yield test_db_url


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
async def step3_env(
    phase82_step3_disposable_db: str,
    monkeypatch: pytest.MonkeyPatch,
) -> AsyncIterator[str]:
    monkeypatch.setenv("DATABASE_URL", phase82_step3_disposable_db)
    monkeypatch.setenv("JWT_SECRET_KEY", _TEST_JWT_SECRET)
    monkeypatch.setenv("AUDIT_LOG_DEFAULT_LIMIT", "50")
    monkeypatch.setenv("AUDIT_LOG_MAX_LIMIT", "100")
    get_settings.cache_clear()
    login_rate_limiter.reset()
    refresh_rate_limiter.reset()
    await dispose_engine()
    try:
        yield phase82_step3_disposable_db
    finally:
        await dispose_engine()
        login_rate_limiter.reset()
        refresh_rate_limiter.reset()
        get_settings.cache_clear()


@pytest.mark.anyio
async def test_audit_api_permissions_owner_no_bypass_and_cross_org_isolation(
    step3_env: str,
) -> None:
    suffix = uuid.uuid4().hex[:8]
    now = datetime.now(timezone.utc)
    session_factory = get_session_factory()

    async with session_factory() as db:
        perms = {
            p.code: p for p in (await db.execute(select(Permission))).scalars().all()
        }
        org_a = (
            await db.execute(select(Organisation).where(Organisation.code == "ADG"))
        ).scalar_one()
        org_a_owner_role = (
            await db.execute(
                select(Role).where(
                    Role.organisation_id == org_a.id,
                    Role.code == "OWNER_DIRECTOR",
                )
            )
        ).scalar_one()

        org_b = Organisation(
            code=f"P82OB{suffix.upper()}",
            name=f"Audit Isolation Org B {suffix}",
            slug=f"p82ob-{suffix}",
            is_active=True,
            settings={},
        )
        db.add(org_b)
        await db.flush()

        # User 1: OWNER_DIRECTOR in Org B WITHOUT administration.audit_log.read!
        org_b_owner_role = Role(
            organisation_id=org_b.id,
            code="OWNER_DIRECTOR",
            name="Owner / Director",
            description="System owner role stripped of audit_log.read",
            is_system=True,
            is_active=True,
        )
        org_b_audit_role = Role(
            organisation_id=org_b.id,
            code="AUDIT_READER",
            name="Audit Reader",
            description="Custom audit reader role",
            is_system=False,
            is_active=True,
        )
        u_owner_no_audit = User(
            email=f"p82-own-noaud-{suffix}@example.com",
            full_name="Owner Without Audit Read",
            password_hash=hash_password(_TEST_PASSWORD),
            is_active=True,
            is_verified=True,
        )
        u_custom_auditor = User(
            email=f"p82-auditor-{suffix}@example.com",
            full_name="Custom Auditor",
            password_hash=hash_password(_TEST_PASSWORD),
            is_active=True,
            is_verified=True,
        )
        u_adg_owner = User(
            email=f"p82-adg-own-{suffix}@example.com",
            full_name="ADG Owner Auditor",
            password_hash=hash_password(_TEST_PASSWORD),
            is_active=True,
            is_verified=True,
        )
        db.add_all(
            [
                org_b_owner_role,
                org_b_audit_role,
                u_owner_no_audit,
                u_custom_auditor,
                u_adg_owner,
            ]
        )
        await db.flush()

        # Grant every permission EXCEPT administration.audit_log.read to org_b_owner_role
        for code, perm in perms.items():
            if code != "administration.audit_log.read":
                db.add(
                    RolePermission(
                        organisation_id=org_b.id,
                        role_id=org_b_owner_role.id,
                        permission_id=perm.id,
                    )
                )
        db.add(
            RolePermission(
                organisation_id=org_b.id,
                role_id=org_b_audit_role.id,
                permission_id=perms["administration.audit_log.read"].id,
            )
        )

        m_owner_no_audit = OrganisationMembership(
            organisation_id=org_b.id,
            user_id=u_owner_no_audit.id,
            status="active",
            joined_at=now,
        )
        m_custom_auditor = OrganisationMembership(
            organisation_id=org_b.id,
            user_id=u_custom_auditor.id,
            status="active",
            joined_at=now,
        )
        m_adg_owner = OrganisationMembership(
            organisation_id=org_a.id,
            user_id=u_adg_owner.id,
            status="active",
            joined_at=now,
        )
        db.add_all([m_owner_no_audit, m_custom_auditor, m_adg_owner])
        await db.flush()

        db.add_all(
            [
                UserRole(
                    organisation_id=org_b.id,
                    membership_id=m_owner_no_audit.id,
                    role_id=org_b_owner_role.id,
                ),
                UserRole(
                    organisation_id=org_b.id,
                    membership_id=m_custom_auditor.id,
                    role_id=org_b_audit_role.id,
                ),
                UserRole(
                    organisation_id=org_a.id,
                    membership_id=m_adg_owner.id,
                    role_id=org_a_owner_role.id,
                ),
            ]
        )

        # Create one audit row in Org A and one in Org B
        org_a_entry = await AuditLogRepository.record_event(
            db,
            organisation_id=org_a.id,
            actor_type="user",
            actor_membership_id=m_adg_owner.id,
            action="org_a.secret.action",
            entity_type="organisation",
            entity_id=str(org_a.id),
            metadata={"note": "org-a-only"},
        )
        org_b_entry = await AuditLogRepository.record_event(
            db,
            organisation_id=org_b.id,
            actor_type="user",
            actor_membership_id=m_custom_auditor.id,
            action="org_b.visible.action",
            entity_type="role",
            entity_id=str(org_b_audit_role.id),
            metadata={"note": "org-b-only"},
        )
        await db.commit()
        org_a_id = org_a.id
        org_b_id = org_b.id
        org_a_audit_id = org_a_entry.id
        org_b_audit_id = org_b_entry.id

    app = create_app()
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://localhost:3000",
    ) as client:
        async def _login(mail: str) -> dict[str, str]:
            r = await client.post(
                "/api/v1/auth/login",
                json={"email": mail, "password": _TEST_PASSWORD},
            )
            assert r.status_code == 200
            client.cookies.clear()
            return {"Authorization": f"Bearer {r.json()['access_token']}"}

        h_owner_no_audit = await _login(u_owner_no_audit.email)
        h_custom_auditor = await _login(u_custom_auditor.email)
        h_adg_owner = await _login(u_adg_owner.email)

        # 1. OWNER_DIRECTOR missing administration.audit_log.read gets 403 on list & detail!
        assert (
            await client.get("/api/v1/admin/audit-logs", headers=h_owner_no_audit)
        ).status_code == 403
        assert (
            await client.get(
                f"/api/v1/admin/audit-logs/{org_b_audit_id}",
                headers=h_owner_no_audit,
            )
        ).status_code == 403

        # 2. Custom role with administration.audit_log.read can list Org B ONLY (never Org A)
        r_list_b = await client.get("/api/v1/admin/audit-logs", headers=h_custom_auditor)
        assert r_list_b.status_code == 200
        ids_b = {item["id"] for item in r_list_b.json()["items"]}
        assert str(org_b_audit_id) in ids_b
        assert str(org_a_audit_id) not in ids_b
        assert all(
            item["organisation_id"] == str(org_b_id)
            for item in r_list_b.json()["items"]
        )

        # 3. Cross-organisation detail lookup returns 404 & generates zero access audit rows
        r_cross_detail = await client.get(
            f"/api/v1/admin/audit-logs/{org_a_audit_id}",
            headers=h_custom_auditor,
        )
        assert r_cross_detail.status_code == 404
        assert r_cross_detail.json()["detail"] == "Audit log entry not found."

        # 4. Org A owner cannot inspect Org B entry (404), cannot escalate via X-Organisation-ID (403)
        assert (
            await client.get(
                f"/api/v1/admin/audit-logs/{org_b_audit_id}",
                headers=h_adg_owner,
            )
        ).status_code == 404
        assert (
            await client.get(
                "/api/v1/admin/audit-logs",
                headers={**h_adg_owner, "X-Organisation-ID": str(org_b_id)},
            )
        ).status_code == 403

        # 5. Read-only enforcement: mutation methods rejected with 405
        assert (
            await client.post("/api/v1/admin/audit-logs", headers=h_adg_owner, json={})
        ).status_code == 405
        assert (
            await client.delete(
                f"/api/v1/admin/audit-logs/{org_a_audit_id}",
                headers=h_adg_owner,
            )
        ).status_code == 405


@pytest.mark.anyio
async def test_filters_pagination_redaction_actor_privacy_and_non_recursive_access(
    step3_env: str,
) -> None:
    suffix = uuid.uuid4().hex[:8]
    base_time = datetime.now(timezone.utc) - timedelta(hours=2)
    session_factory = get_session_factory()

    async with session_factory() as db:
        perm_aud = (
            await db.execute(
                select(Permission).where(Permission.code == "administration.audit_log.read")
            )
        ).scalar_one()
        org = Organisation(
            code=f"P82F{suffix.upper()}",
            name=f"Audit Filter Org {suffix}",
            slug=f"p82f-{suffix}",
            is_active=True,
            settings={},
        )
        u_admin = User(
            email=f"p82-fadmin-{suffix}@example.com",
            full_name="Filter Admin User",
            password_hash=hash_password(_TEST_PASSWORD),
            is_active=True,
            is_verified=True,
        )
        u_staff = User(
            email=f"p82-fstaff-{suffix}@example.com",
            full_name="Filter Staff User",
            password_hash=hash_password(_TEST_PASSWORD),
            is_active=True,
            is_verified=True,
        )
        db.add_all([org, u_admin, u_staff])
        await db.flush()

        m_admin = OrganisationMembership(
            organisation_id=org.id,
            user_id=u_admin.id,
            status="active",
            joined_at=base_time,
        )
        m_staff = OrganisationMembership(
            organisation_id=org.id,
            user_id=u_staff.id,
            status="suspended",
            joined_at=base_time,
            suspended_at=base_time,
        )
        role_aud = Role(
            organisation_id=org.id,
            code="AUDITOR",
            name="Auditor",
            description="Read-only audit access",
            is_system=False,
            is_active=True,
        )
        db.add_all([m_admin, m_staff, role_aud])
        await db.flush()

        db.add_all(
            [
                RolePermission(
                    organisation_id=org.id,
                    role_id=role_aud.id,
                    permission_id=perm_aud.id,
                ),
                UserRole(
                    organisation_id=org.id,
                    membership_id=m_admin.id,
                    role_id=role_aud.id,
                ),
            ]
        )

        # Insert a raw pre-existing-style AuditLog bypassing record_event() to prove READ sanitization!
        req_id_1 = uuid.uuid4()
        req_id_2 = uuid.uuid4()
        tie_ts = base_time + timedelta(minutes=30)

        raw_sensitive_row = AuditLog(
            id=uuid.UUID("00000000-0000-4000-8000-000000000010"),
            organisation_id=org.id,
            actor_membership_id=m_staff.id,
            actor_type="user",
            action="legacy.sensitive.event",
            entity_type="session",
            entity_id="sess-entity-1",
            request_id=req_id_1,
            ip_address="198.51.100.44",
            user_agent="LegacyClient/1.0",
            event_metadata={
                "password_hash": "$argon2id$legacy-secret-hash",
                "x-csrf-token": "legacy-csrf-secret",
                "nested": {
                    "api_key": "legacy-api-key",
                    "token_family_id": "11111111-1111-4111-8111-111111111111",
                },
                "items": [{"bearer_token": "raw-bearer-abc"}, {"safe_label": "kept"}],
                "untagged_note": "$argon2id$embedded-hash-value",
            },
            created_at=tie_ts,
        )
        tie_row_higher_id = AuditLog(
            id=uuid.UUID("ffffffff-ffff-4fff-8fff-ffffffffffff"),
            organisation_id=org.id,
            actor_membership_id=None,
            actor_type="system",
            action="system.tie.event",
            entity_type="organisation",
            entity_id=str(org.id),
            request_id=req_id_2,
            event_metadata={"phase": "tie-break-test"},
            created_at=tie_ts,
        )
        older_row = AuditLog(
            organisation_id=org.id,
            actor_membership_id=m_admin.id,
            actor_type="user",
            action="admin.early.event",
            entity_type="role",
            entity_id="role-early-1",
            request_id=req_id_2,
            event_metadata={"step": "older"},
            created_at=base_time + timedelta(minutes=5),
        )
        db.add_all([raw_sensitive_row, tie_row_higher_id, older_row])
        await db.commit()
        org_id = org.id
        m_staff_id = m_staff.id
        sensitive_audit_id = raw_sensitive_row.id
        tie_higher_uuid = tie_row_higher_id.id
        older_audit_id = older_row.id

    app = create_app()
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://localhost:3000",
    ) as client:
        r_login = await client.post(
            "/api/v1/auth/login",
            json={"email": u_admin.email, "password": _TEST_PASSWORD},
        )
        assert r_login.status_code == 200
        bearer = {"Authorization": f"Bearer {r_login.json()['access_token']}"}
        client.cookies.clear()

        # 1. Ordinary list + repeated polling produces ZERO access audit events
        for _ in range(3):
            r_poll = await client.get(
                "/api/v1/admin/audit-logs",
                headers=bearer,
                params={"limit": 2, "offset": 0},
            )
            assert r_poll.status_code == 200

        async with session_factory() as db:
            access_cnt = len(
                (
                    await db.execute(
                        select(AuditLog).where(
                            AuditLog.organisation_id == org_id,
                            AuditLog.action == AUDIT_LOG_ACCESSED_ACTION,
                        )
                    )
                ).scalars().all()
            )
            assert access_cnt == 0

        # 2. Deterministic ordering (created_at DESC, id DESC) across paginated pages
        p1 = await client.get(
            "/api/v1/admin/audit-logs",
            headers=bearer,
            params={"limit": 2, "offset": 0},
        )
        p2 = await client.get(
            "/api/v1/admin/audit-logs",
            headers=bearer,
            params={"limit": 2, "offset": 2},
        )
        assert p1.status_code == 200 and p2.status_code == 200
        assert p1.json()["total"] == 3
        assert [row["id"] for row in p1.json()["items"]] == [
            str(tie_higher_uuid),
            str(sensitive_audit_id),
        ]
        assert [row["id"] for row in p2.json()["items"]] == [str(older_audit_id)]

        # 3. Verify read-boundary redaction & safe actor privacy on list item
        sens_item = p1.json()["items"][1]
        assert sens_item["metadata"]["password_hash"] == "[REDACTED]"
        assert sens_item["metadata"]["x-csrf-token"] == "[REDACTED]"
        assert sens_item["metadata"]["nested"]["api_key"] == "[REDACTED]"
        assert sens_item["metadata"]["nested"]["token_family_id"] == "11111111-1111-4111-8111-111111111111"
        assert sens_item["metadata"]["items"][0]["bearer_token"] == "[REDACTED]"
        assert sens_item["metadata"]["items"][1]["safe_label"] == "kept"
        assert sens_item["metadata"]["untagged_note"] == "[REDACTED]"
        serialized_item = json.dumps(sens_item)
        assert "legacy-secret-hash" not in serialized_item
        assert "legacy-csrf-secret" not in serialized_item
        assert "legacy-api-key" not in serialized_item
        assert "raw-bearer-abc" not in serialized_item
        assert "embedded-hash-value" not in serialized_item
        assert "password_hash" not in sens_item["actor"]
        assert "token_version" not in sens_item["actor"]
        assert sens_item["actor"]["email"] == u_staff.email
        assert sens_item["actor"]["status"] == "suspended"

        # 4. All query filters + validation checks
        assert (
            await client.get(
                "/api/v1/admin/audit-logs",
                headers=bearer,
                params={"actor_membership_id": str(m_staff_id)},
            )
        ).json()["total"] == 1
        assert (
            await client.get(
                "/api/v1/admin/audit-logs",
                headers=bearer,
                params={"actor_type": "system"},
            )
        ).json()["total"] == 1
        assert (
            await client.get(
                "/api/v1/admin/audit-logs",
                headers=bearer,
                params={"action": "admin.early.event"},
            )
        ).json()["total"] == 1
        assert (
            await client.get(
                "/api/v1/admin/audit-logs",
                headers=bearer,
                params={"entity_type": "session", "entity_id": "sess-entity-1"},
            )
        ).json()["total"] == 1
        assert (
            await client.get(
                "/api/v1/admin/audit-logs",
                headers=bearer,
                params={"request_id": str(req_id_2)},
            )
        ).json()["total"] == 2
        assert (
            await client.get(
                "/api/v1/admin/audit-logs",
                headers=bearer,
                params={
                    "date_from": (tie_ts - timedelta(seconds=1)).isoformat(),
                    "date_to": (tie_ts + timedelta(seconds=1)).isoformat(),
                },
            )
        ).json()["total"] == 2

        # Validation errors: inverted dates and excessive limit -> 400
        assert (
            await client.get(
                "/api/v1/admin/audit-logs",
                headers=bearer,
                params={
                    "date_from": (tie_ts + timedelta(minutes=1)).isoformat(),
                    "date_to": tie_ts.isoformat(),
                },
            )
        ).status_code == 400
        assert (
            await client.get(
                "/api/v1/admin/audit-logs",
                headers=bearer,
                params={"limit": 101},
            )
        ).status_code == 400

        # 5. Explicit individual inspection creates ONE administration.audit_log.accessed row
        detail_req_uuid = str(uuid.uuid4())
        r_detail = await client.get(
            f"/api/v1/admin/audit-logs/{sensitive_audit_id}",
            headers={**bearer, "X-Request-ID": detail_req_uuid},
        )
        assert r_detail.status_code == 200
        assert r_detail.json()["metadata"]["nested"]["api_key"] == "[REDACTED]"

        async with session_factory() as db:
            access_rows = (
                await db.execute(
                    select(AuditLog).where(
                        AuditLog.organisation_id == org_id,
                        AuditLog.action == AUDIT_LOG_ACCESSED_ACTION,
                    )
                )
            ).scalars().all()
            assert len(access_rows) == 1
            access_audit_id = access_rows[0].id
            assert access_rows[0].entity_type == "audit_log"
            assert access_rows[0].entity_id == str(sensitive_audit_id)
            assert str(access_rows[0].request_id) == detail_req_uuid

        # 6. Inspecting that access-audit record does NOT recurse into creating another!
        r_no_recurse = await client.get(
            f"/api/v1/admin/audit-logs/{access_audit_id}",
            headers=bearer,
        )
        assert r_no_recurse.status_code == 200
        assert r_no_recurse.json()["action"] == AUDIT_LOG_ACCESSED_ACTION

        async with session_factory() as db:
            access_rows_after = (
                await db.execute(
                    select(AuditLog).where(
                        AuditLog.organisation_id == org_id,
                        AuditLog.action == AUDIT_LOG_ACCESSED_ACTION,
                    )
                )
            ).scalars().all()
            assert len(access_rows_after) == 1

            # 7. Migration 004 DB-layer immutability remains intact
            sp = await db.begin_nested()
            with pytest.raises(DBAPIError) as exc_info:
                await db.execute(
                    text("DELETE FROM audit_logs WHERE id = :id"),
                    {"id": sensitive_audit_id},
                )
            assert "append-only" in str(exc_info.value).lower()
            await sp.rollback()


@pytest.mark.anyio
async def test_audit_detail_access_transaction_failure_and_cancellation(
    step3_env: str,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    suffix = uuid.uuid4().hex[:8]
    now = datetime.now(timezone.utc)
    session_factory = get_session_factory()

    async with session_factory() as db:
        perm_aud = (
            await db.execute(
                select(Permission).where(Permission.code == "administration.audit_log.read")
            )
        ).scalar_one()
        org = Organisation(
            code=f"P82FAIL{suffix.upper()}",
            name=f"Audit Fail-Closed Org {suffix}",
            slug=f"p82fail-{suffix}",
            is_active=True,
            settings={},
        )
        user = User(
            email=f"p82-fail-{suffix}@example.com",
            full_name="Audit Fail Closed User",
            password_hash=hash_password(_TEST_PASSWORD),
            is_active=True,
            is_verified=True,
        )
        db.add_all([org, user])
        await db.flush()

        membership = OrganisationMembership(
            organisation_id=org.id,
            user_id=user.id,
            status="active",
            joined_at=now,
        )
        role = Role(
            organisation_id=org.id,
            code="AUDITOR_FAIL",
            name="Auditor",
            description="Audit reader",
            is_system=False,
            is_active=True,
        )
        db.add_all([membership, role])
        await db.flush()

        db.add_all(
            [
                RolePermission(
                    organisation_id=org.id,
                    role_id=role.id,
                    permission_id=perm_aud.id,
                ),
                UserRole(
                    organisation_id=org.id,
                    membership_id=membership.id,
                    role_id=role.id,
                ),
            ]
        )
        target_entry = await AuditLogRepository.record_event(
            db,
            organisation_id=org.id,
            actor_type="user",
            actor_membership_id=membership.id,
            action="role.created",
            entity_type="role",
            entity_id=str(role.id),
            metadata={"note": "fail-closed-target"},
        )
        await db.commit()
        org_id = org.id
        target_id = target_entry.id

    app = create_app()
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://localhost:3000",
    ) as client:
        r_login = await client.post(
            "/api/v1/auth/login",
            json={"email": user.email, "password": _TEST_PASSWORD},
        )
        assert r_login.status_code == 200
        bearer = {"Authorization": f"Bearer {r_login.json()['access_token']}"}
        sess_id = uuid.UUID(r_login.json()["session_id"])
        client.cookies.clear()

        # 1. Isolated audit commit failure -> generic HTTP 500, isolated rollback, error log, zero access rows
        real_factory = get_session_factory()
        rollback_calls = 0

        class _FailingCommitSessionProxy:
            def __init__(self, inner) -> None:
                self._inner = inner

            async def __aenter__(self):
                await self._inner.__aenter__()
                return self

            async def __aexit__(self, exc_type, exc, tb):
                return await self._inner.__aexit__(exc_type, exc, tb)

            def add(self, obj) -> None:
                self._inner.add(obj)

            async def flush(self) -> None:
                await self._inner.flush()

            async def commit(self) -> None:
                raise RuntimeError("simulated-dsn-secret-commit-failure")

            async def rollback(self) -> None:
                nonlocal rollback_calls
                rollback_calls += 1
                await self._inner.rollback()

            def __getattr__(self, item: str):
                return getattr(self._inner, item)

        def _failing_commit_factory():
            return _FailingCommitSessionProxy(real_factory())

        with monkeypatch.context() as m:
            m.setattr(audit_log_service_module, "get_session_factory", lambda: _failing_commit_factory)
            with caplog.at_level(logging.ERROR, logger="app"):
                r_commit_fail = await client.get(
                    f"/api/v1/admin/audit-logs/{target_id}",
                    headers=bearer,
                )

        assert r_commit_fail.status_code == 500
        assert r_commit_fail.json()["detail"] == "Internal server error."
        assert "simulated-dsn-secret-commit-failure" not in r_commit_fail.text
        assert "fail-closed-target" not in r_commit_fail.text
        assert rollback_calls == 1
        assert any(
            rec.message == "administration.audit_log_access_audit_failed"
            for rec in caplog.records
        )

        # 2. get_session_factory() failure before opening isolated session -> generic HTTP 500
        caplog.clear()

        def _boom_factory():
            raise RuntimeError("pool-secret-unavailable")

        with monkeypatch.context() as m:
            m.setattr(audit_log_service_module, "get_session_factory", _boom_factory)
            with caplog.at_level(logging.ERROR, logger="app"):
                r_factory_fail = await client.get(
                    f"/api/v1/admin/audit-logs/{target_id}",
                    headers=bearer,
                )

        assert r_factory_fail.status_code == 500
        assert r_factory_fail.json()["detail"] == "Internal server error."
        assert "pool-secret-unavailable" not in r_factory_fail.text
        assert any(
            rec.message == "administration.audit_log_access_audit_failed"
            for rec in caplog.records
        )

    # Confirm zero access audit rows persisted & target record untouched
    async with session_factory() as db:
        access_rows = (
            await db.execute(
                select(AuditLog).where(
                    AuditLog.organisation_id == org_id,
                    AuditLog.action == AUDIT_LOG_ACCESSED_ACTION,
                )
            )
        ).scalars().all()
        assert access_rows == []
        original_row = (
            await db.execute(select(AuditLog).where(AuditLog.id == target_id))
        ).scalar_one()
        assert original_row.event_metadata == {"note": "fail-closed-target"}

        # 3. asyncio.CancelledError propagates directly (never swallowed into HTTP 500)
        db_user = (await db.execute(select(User).where(User.id == user.id))).scalar_one()
        db_sess = (
            await db.execute(select(UserSession).where(UserSession.id == sess_id))
        ).scalar_one()
        db_org = (
            await db.execute(select(Organisation).where(Organisation.id == org_id))
        ).scalar_one()
        db_mem = (
            await db.execute(
                select(OrganisationMembership).where(OrganisationMembership.id == membership.id)
            )
        ).scalar_one()
        authorized = AuthorizedPrincipal(
            principal=CurrentPrincipal(
                user=db_user,
                session=db_sess,
                organisation=db_org,
                membership=db_mem,
                department=None,
            ),
            roles=("AUDITOR_FAIL",),
            permissions=frozenset({"administration.audit_log.read"}),
        )

        async def _cancel_record(*args, **kwargs):
            raise asyncio.CancelledError()

        with monkeypatch.context() as m:
            m.setattr(AuditLogRepository, "record_event", _cancel_record)
            with pytest.raises(asyncio.CancelledError):
                await AuditLogService.get_audit_log_detail(
                    db,
                    authorized=authorized,
                    audit_id=target_id,
                    audit_ctx=AuditRequestContext(
                        method="GET",
                        path=f"/api/v1/admin/audit-logs/{target_id}",
                        request_id=uuid.uuid4(),
                        ip_address="127.0.0.1",
                        user_agent="pytest-cancel",
                    ),
                )

    async with session_factory() as db:
        access_rows_after_cancel = (
            await db.execute(
                select(AuditLog).where(
                    AuditLog.organisation_id == org_id,
                    AuditLog.action == AUDIT_LOG_ACCESSED_ACTION,
                )
            )
        ).scalars().all()
        assert access_rows_after_cancel == []


@pytest.mark.anyio
async def test_audit_api_immediate_permission_removal_and_role_deactivation(
    step3_env: str,
) -> None:
    suffix = uuid.uuid4().hex[:8]
    now = datetime.now(timezone.utc)
    session_factory = get_session_factory()

    async with session_factory() as db:
        perm_aud = (
            await db.execute(
                select(Permission).where(Permission.code == "administration.audit_log.read")
            )
        ).scalar_one()
        org = Organisation(
            code=f"P82REV{suffix.upper()}",
            name=f"Audit Revoke Org {suffix}",
            slug=f"p82rev-{suffix}",
            is_active=True,
            settings={},
        )
        user = User(
            email=f"p82-rev-{suffix}@example.com",
            full_name="Audit Revoke User",
            password_hash=hash_password(_TEST_PASSWORD),
            is_active=True,
            is_verified=True,
        )
        db.add_all([org, user])
        await db.flush()

        membership = OrganisationMembership(
            organisation_id=org.id,
            user_id=user.id,
            status="active",
            joined_at=now,
        )
        role = Role(
            organisation_id=org.id,
            code="AUDITOR_TEMP",
            name="Temporary Auditor",
            description="Dynamic revocation test role",
            is_system=False,
            is_active=True,
        )
        db.add_all([membership, role])
        await db.flush()

        db.add_all(
            [
                RolePermission(
                    organisation_id=org.id,
                    role_id=role.id,
                    permission_id=perm_aud.id,
                ),
                UserRole(
                    organisation_id=org.id,
                    membership_id=membership.id,
                    role_id=role.id,
                ),
            ]
        )
        entry = await AuditLogRepository.record_event(
            db,
            organisation_id=org.id,
            actor_type="user",
            actor_membership_id=membership.id,
            action="role.created",
            entity_type="role",
            entity_id=str(role.id),
            metadata={"step": "initial"},
        )
        await db.commit()
        org_id = org.id
        role_id = role.id
        perm_aud_id = perm_aud.id
        entry_id = entry.id

    app = create_app()
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://localhost:3000",
    ) as client:
        r_login = await client.post(
            "/api/v1/auth/login",
            json={"email": user.email, "password": _TEST_PASSWORD},
        )
        assert r_login.status_code == 200
        bearer = {"Authorization": f"Bearer {r_login.json()['access_token']}"}
        client.cookies.clear()

        # Baseline 200 on both list and detail
        assert (await client.get("/api/v1/admin/audit-logs", headers=bearer)).status_code == 200
        assert (
            await client.get(f"/api/v1/admin/audit-logs/{entry_id}", headers=bearer)
        ).status_code == 200

        # Remove permission in DB -> immediate 403 on BOTH endpoints with existing token
        async with session_factory() as db:
            await db.execute(
                delete(RolePermission).where(
                    RolePermission.organisation_id == org_id,
                    RolePermission.role_id == role_id,
                    RolePermission.permission_id == perm_aud_id,
                )
            )
            await db.commit()

        assert (await client.get("/api/v1/admin/audit-logs", headers=bearer)).status_code == 403
        assert (
            await client.get(f"/api/v1/admin/audit-logs/{entry_id}", headers=bearer)
        ).status_code == 403

        # Restore permission -> 200 again, then deactivate role -> immediate 403 on BOTH endpoints
        async with session_factory() as db:
            db.add(
                RolePermission(
                    organisation_id=org_id,
                    role_id=role_id,
                    permission_id=perm_aud_id,
                )
            )
            await db.commit()

        assert (await client.get("/api/v1/admin/audit-logs", headers=bearer)).status_code == 200

        async with session_factory() as db:
            role_obj = (
                await db.execute(select(Role).where(Role.id == role_id))
            ).scalar_one()
            role_obj.is_active = False
            await db.commit()

        assert (await client.get("/api/v1/admin/audit-logs", headers=bearer)).status_code == 403
        assert (
            await client.get(f"/api/v1/admin/audit-logs/{entry_id}", headers=bearer)
        ).status_code == 403


@pytest.mark.anyio
async def test_audit_api_timezone_aware_filtering_and_extended_metadata_sanitization(
    step3_env: str,
) -> None:
    suffix = uuid.uuid4().hex[:8]
    tz_plus_530 = timezone(timedelta(hours=5, minutes=30))
    tz_minus_4 = timezone(timedelta(hours=-4))
    ts_early = datetime(2026, 12, 10, 12, 0, 0, tzinfo=timezone.utc)
    ts_late = datetime(2026, 12, 10, 14, 0, 0, tzinfo=timezone.utc)
    session_factory = get_session_factory()

    async with session_factory() as db:
        perm_aud = (
            await db.execute(
                select(Permission).where(Permission.code == "administration.audit_log.read")
            )
        ).scalar_one()
        org = Organisation(
            code=f"P82TZ{suffix.upper()}",
            name=f"Audit TZ & Sanitize Org {suffix}",
            slug=f"p82tz-{suffix}",
            is_active=True,
            settings={},
        )
        user = User(
            email=f"p82-tz-{suffix}@example.com",
            full_name="Audit TZ User",
            password_hash=hash_password(_TEST_PASSWORD),
            is_active=True,
            is_verified=True,
        )
        db.add_all([org, user])
        await db.flush()

        membership = OrganisationMembership(
            organisation_id=org.id,
            user_id=user.id,
            status="active",
            joined_at=ts_early,
        )
        role = Role(
            organisation_id=org.id,
            code="AUDITOR_TZ",
            name="TZ Auditor",
            description="Timezone and metadata sanitization auditor",
            is_system=False,
            is_active=True,
        )
        db.add_all([membership, role])
        await db.flush()

        db.add_all(
            [
                RolePermission(
                    organisation_id=org.id,
                    role_id=role.id,
                    permission_id=perm_aud.id,
                ),
                UserRole(
                    organisation_id=org.id,
                    membership_id=membership.id,
                    role_id=role.id,
                ),
            ]
        )

        # Raw legacy row with camelCase, dotted keys, and embedded secrets
        legacy_row = AuditLog(
            organisation_id=org.id,
            actor_membership_id=membership.id,
            actor_type="user",
            action="legacy.camel.dotted.event",
            entity_type="integration",
            entity_id="int-1",
            event_metadata={
                "apiKey": "raw-camel-api-key-1",
                "privateKey": "raw-camel-private-key-2",
                "signingKey": "raw-camel-signing-key-3",
                "encryptionKey": "raw-camel-encryption-key-4",
                "api.key": "raw-dotted-api-key-5",
                "service.private.key": "raw-dotted-private-key-6",
                "embedded_bearer": "Authorization header: Bearer embedded-jwt-secret-777",
                "embedded_argon": "verify failed for hash=$argon2id$v=19$m=65536$salt$embedded-secret-888 ok",
                "embedded_bcrypt": "legacy $2b$12$abcdefghijklmnopqrstuvwx999",
                "token_family_id": "22222222-2222-4222-8222-222222222222",
                "jwt_issuer": "adx-os-api",
                "jwt_algorithm": "HS256",
                "safe_prose": "the bearer of good news",
            },
            created_at=ts_early,
        )
        db.add(legacy_row)

        # Write-boundary sanitized row via AuditLogRepository.record_event()
        written_row = await AuditLogRepository.record_event(
            db,
            organisation_id=org.id,
            actor_type="user",
            actor_membership_id=membership.id,
            action="write.camel.dotted.event",
            entity_type="integration",
            entity_id="int-2",
            metadata={
                "apiKey": "write-secret-api-key",
                "api.key": "write-secret-dotted-key",
                "note": "prefix Bearer write-embedded-secret-111",
                "safe_label": "preserved-write-label",
            },
        )
        await db.commit()
        legacy_id = legacy_row.id
        written_id = written_row.id

    # Verify write-boundary persistence actually stored redacted strings in DB
    async with session_factory() as db:
        persisted = (
            await db.execute(select(AuditLog).where(AuditLog.id == written_id))
        ).scalar_one()
        assert persisted.event_metadata == {
            "apiKey": "[REDACTED]",
            "api.key": "[REDACTED]",
            "note": "[REDACTED]",
            "safe_label": "preserved-write-label",
        }

    app = create_app()
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://localhost:3000",
    ) as client:
        r_login = await client.post(
            "/api/v1/auth/login",
            json={"email": user.email, "password": _TEST_PASSWORD},
        )
        assert r_login.status_code == 200
        bearer = {"Authorization": f"Bearer {r_login.json()['access_token']}"}
        client.cookies.clear()

        # Timezone-aware window around ts_early (12:00 UTC = 17:30+05:30 = 08:00-04:00)
        r_tz = await client.get(
            "/api/v1/admin/audit-logs",
            headers=bearer,
            params={
                "date_from": datetime(2026, 12, 10, 17, 15, 0, tzinfo=tz_plus_530).isoformat(),
                "date_to": datetime(2026, 12, 10, 8, 15, 0, tzinfo=tz_minus_4).isoformat(),
            },
        )
        assert r_tz.status_code == 200
        tz_payload = r_tz.json()
        assert tz_payload["total"] == 1
        assert [item["id"] for item in tz_payload["items"]] == [str(legacy_id)]

        # Verify read-boundary redaction of camelCase, dotted keys, and embedded secrets
        meta = tz_payload["items"][0]["metadata"]
        for key in (
            "apiKey",
            "privateKey",
            "signingKey",
            "encryptionKey",
            "api.key",
            "service.private.key",
            "embedded_bearer",
            "embedded_argon",
            "embedded_bcrypt",
        ):
            assert meta[key] == "[REDACTED]"

        assert meta["token_family_id"] == "22222222-2222-4222-8222-222222222222"
        assert meta["jwt_issuer"] == "adx-os-api"
        assert meta["jwt_algorithm"] == "HS256"
        assert meta["safe_prose"] == "the bearer of good news"

        serialized = json.dumps(tz_payload)
        for leak in (
            "raw-camel-",
            "raw-dotted-",
            "embedded-jwt-secret-777",
            "embedded-secret-888",
            "abcdefghijklmnopqrstuvwx999",
        ):
            assert leak not in serialized

        # Cross-timezone inverted range (10:00-04:00 = 14:00Z > 18:00+05:30 = 12:30Z) -> 400
        r_inv = await client.get(
            "/api/v1/admin/audit-logs",
            headers=bearer,
            params={
                "date_from": datetime(2026, 12, 10, 10, 0, 0, tzinfo=tz_minus_4).isoformat(),
                "date_to": datetime(2026, 12, 10, 18, 0, 0, tzinfo=tz_plus_530).isoformat(),
            },
        )
        assert r_inv.status_code == 400

        # offset >= total returns empty items with accurate total
        r_empty = await client.get(
            "/api/v1/admin/audit-logs",
            headers=bearer,
            params={"limit": 10, "offset": 10},
        )
        assert r_empty.status_code == 200
        assert r_empty.json()["total"] == 2
        assert r_empty.json()["items"] == []
