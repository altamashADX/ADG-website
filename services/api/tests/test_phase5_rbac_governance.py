"""Phase 5 PostgreSQL-backed integration & concurrency tests for RBAC governance."""

from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, or_, select, text

from app.core.config import get_settings
from app.core.rate_limit import login_rate_limiter
from app.core.security import hash_password
from app.db.session import dispose_engine, get_session_factory
from app.main import create_app
from app.models.audit import AuditLog
from app.models.organisation import Department, Organisation
from app.models.rbac import Permission, Role, RolePermission, UserRole
from app.models.session import UserSession
from app.models.user import OrganisationMembership, User

_TEST_JWT_SECRET = "phase5-test-jwt-secret-key-at-least-32-chars-long"
_TEST_PASSWORD = "Phase5!StrongPassword#2026"


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
async def phase5_env(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("JWT_SECRET_KEY", _TEST_JWT_SECRET)
    get_settings.cache_clear()
    login_rate_limiter.reset()
    await dispose_engine()
    try:
        yield
    finally:
        await dispose_engine()
        login_rate_limiter.reset()
        get_settings.cache_clear()


async def _cleanup_entities(
    *,
    user_ids: list[uuid.UUID],
    membership_ids: list[uuid.UUID],
    role_ids: list[uuid.UUID],
    department_ids: list[uuid.UUID],
    organisation_ids: list[uuid.UUID],
) -> None:
    session_factory = get_session_factory()
    async with session_factory() as db:
        audit_filters = []
        if organisation_ids:
            audit_filters.append(AuditLog.organisation_id.in_(organisation_ids))
        if membership_ids:
            audit_filters.append(AuditLog.actor_membership_id.in_(membership_ids))
        if audit_filters:
            await db.execute(delete(AuditLog).where(or_(*audit_filters)))

        if user_ids:
            await db.execute(delete(UserSession).where(UserSession.user_id.in_(user_ids)))

        ur_filters = []
        if membership_ids:
            ur_filters.append(UserRole.membership_id.in_(membership_ids))
        if role_ids:
            ur_filters.append(UserRole.role_id.in_(role_ids))
        if organisation_ids:
            ur_filters.append(UserRole.organisation_id.in_(organisation_ids))
        if ur_filters:
            await db.execute(delete(UserRole).where(or_(*ur_filters)))

        rp_filters = []
        if role_ids:
            rp_filters.append(RolePermission.role_id.in_(role_ids))
        if organisation_ids:
            rp_filters.append(RolePermission.organisation_id.in_(organisation_ids))
        if rp_filters:
            await db.execute(delete(RolePermission).where(or_(*rp_filters)))

        if membership_ids:
            await db.execute(
                delete(OrganisationMembership).where(
                    OrganisationMembership.id.in_(membership_ids)
                )
            )
        if organisation_ids:
            await db.execute(
                delete(OrganisationMembership).where(
                    OrganisationMembership.organisation_id.in_(organisation_ids)
                )
            )
        if role_ids or organisation_ids:
            r_filters = []
            if role_ids:
                r_filters.append(Role.id.in_(role_ids))
            if organisation_ids:
                r_filters.append(Role.organisation_id.in_(organisation_ids))
            await db.execute(delete(Role).where(or_(*r_filters)))
        if department_ids:
            await db.execute(delete(Department).where(Department.id.in_(department_ids)))
        if organisation_ids:
            await db.execute(
                delete(Organisation).where(Organisation.id.in_(organisation_ids))
            )
        if user_ids:
            await db.execute(delete(User).where(User.id.in_(user_ids)))

        await db.commit()


async def _wait_for_ungranted_row_lock() -> None:
    """Wait deterministically until a backend query is genuinely blocked on a row lock."""
    session_factory = get_session_factory()
    for _ in range(50):
        async with session_factory() as check_db:
            waiting = (
                await check_db.execute(
                    text(
                        "SELECT count(*) FROM pg_locks "
                        "WHERE NOT granted AND locktype IN ('tuple', 'transactionid')"
                    )
                )
            ).scalar_one()
            if waiting and int(waiting) > 0:
                return
        await asyncio.sleep(0.02)
    raise AssertionError("Expected concurrent HTTP request to block on PostgreSQL row lock.")


@pytest.mark.anyio
async def test_admin_permissions_csrf_roles_and_atomic_sync(phase5_env) -> None:
    suffix = uuid.uuid4().hex[:8]
    now = datetime.now(timezone.utc)
    user_ids: list[uuid.UUID] = []
    membership_ids: list[uuid.UUID] = []
    role_ids: list[uuid.UUID] = []
    organisation_ids: list[uuid.UUID] = []

    session_factory = get_session_factory()
    try:
        async with session_factory() as db:
            all_perms = {
                p.code: p for p in (await db.execute(select(Permission))).scalars().all()
            }
            org_a = Organisation(
                code=f"P5A{suffix.upper()}",
                name=f"Phase 5 Org A {suffix}",
                slug=f"p5a-{suffix}",
                is_active=True,
                settings={},
            )
            org_b = Organisation(
                code=f"P5B{suffix.upper()}",
                name=f"Phase 5 Org B {suffix}",
                slug=f"p5b-{suffix}",
                is_active=True,
                settings={},
            )
            db.add_all([org_a, org_b])
            await db.flush()
            organisation_ids.extend([org_a.id, org_b.id])

            owner = User(
                email=f"p5-owner-{suffix}@example.com",
                full_name="Org A Owner",
                password_hash=hash_password(_TEST_PASSWORD),
                auth_provider="local",
                is_verified=True,
                is_active=True,
            )
            viewer = User(
                email=f"p5-viewer-{suffix}@example.com",
                full_name="Read Only Viewer",
                password_hash=hash_password(_TEST_PASSWORD),
                auth_provider="local",
                is_verified=True,
                is_active=True,
            )
            db.add_all([owner, viewer])
            await db.flush()
            user_ids.extend([owner.id, viewer.id])

            m_owner_a = OrganisationMembership(
                organisation_id=org_a.id,
                user_id=owner.id,
                status="active",
                joined_at=now,
            )
            m_viewer_a = OrganisationMembership(
                organisation_id=org_a.id,
                user_id=viewer.id,
                status="active",
                joined_at=now,
            )
            m_owner_b = OrganisationMembership(
                organisation_id=org_b.id,
                user_id=owner.id,
                status="active",
                joined_at=now,
            )
            db.add_all([m_owner_a, m_viewer_a, m_owner_b])
            await db.flush()
            membership_ids.extend([m_owner_a.id, m_viewer_a.id, m_owner_b.id])

            owner_role_a = Role(
                organisation_id=org_a.id,
                code="OWNER_DIRECTOR",
                name="Owner / Director",
                is_system=True,
                is_active=True,
            )
            viewer_role_a = Role(
                organisation_id=org_a.id,
                code="ROLE_VIEWER",
                name="Role Viewer",
                is_system=False,
                is_active=True,
            )
            foreign_role_b = Role(
                organisation_id=org_b.id,
                code="FOREIGN_ROLE",
                name="Foreign Role",
                is_system=False,
                is_active=True,
            )
            db.add_all([owner_role_a, viewer_role_a, foreign_role_b])
            await db.flush()
            role_ids.extend([owner_role_a.id, viewer_role_a.id, foreign_role_b.id])

            for perm in all_perms.values():
                db.add(
                    RolePermission(
                        organisation_id=org_a.id,
                        role_id=owner_role_a.id,
                        permission_id=perm.id,
                    )
                )
            db.add(
                RolePermission(
                    organisation_id=org_a.id,
                    role_id=viewer_role_a.id,
                    permission_id=all_perms["administration.role.read"].id,
                )
            )
            db.add_all(
                [
                    UserRole(
                        organisation_id=org_a.id,
                        membership_id=m_owner_a.id,
                        role_id=owner_role_a.id,
                    ),
                    UserRole(
                        organisation_id=org_a.id,
                        membership_id=m_viewer_a.id,
                        role_id=viewer_role_a.id,
                    ),
                ]
            )
            await db.commit()

            org_a_id = org_a.id
            org_b_id = org_b.id
            foreign_role_b_id = foreign_role_b.id
            m_owner_b_id = m_owner_b.id
            owner_email = owner.email
            viewer_email = viewer.email

        app = create_app()
        transport = ASGITransport(app=app)
        async with (
            AsyncClient(transport=transport, base_url="http://localhost:3000") as owner_client,
            AsyncClient(transport=transport, base_url="http://localhost:3000") as viewer_client,
        ):
            # Unauthenticated fails 401
            assert (await owner_client.get("/api/v1/admin/permissions")).status_code == 401

            owner_login = await owner_client.post(
                "/api/v1/auth/login",
                json={"email": owner_email, "password": _TEST_PASSWORD},
            )
            assert owner_login.status_code == 200
            owner_tokens = owner_login.json()
            owner_hdr = {
                "Authorization": f"Bearer {owner_tokens['access_token']}",
                "X-Organisation-ID": str(org_a_id),
            }

            viewer_login = await viewer_client.post(
                "/api/v1/auth/login",
                json={"email": viewer_email, "password": _TEST_PASSWORD},
            )
            assert viewer_login.status_code == 200
            viewer_hdr = {
                "Authorization": f"Bearer {viewer_login.json()['access_token']}",
                "X-Organisation-ID": str(org_a_id),
            }

            # Viewer can read permissions & roles, denied on memberships read & role manage
            perms_resp = await viewer_client.get("/api/v1/admin/permissions", headers=viewer_hdr)
            assert perms_resp.status_code == 200
            assert len(perms_resp.json()) == len(all_perms)

            roles_resp = await viewer_client.get("/api/v1/admin/roles", headers=viewer_hdr)
            assert roles_resp.status_code == 200
            assert all(item["organisation_id"] == str(org_a_id) for item in roles_resp.json())

            assert (
                await viewer_client.get("/api/v1/admin/memberships", headers=viewer_hdr)
            ).status_code == 403
            assert (
                await viewer_client.post(
                    "/api/v1/admin/roles",
                    json={"code": "BLOCKED", "name": "Blocked"},
                    headers=viewer_hdr,
                )
            ).status_code == 403

            # Cookie-authenticated POST /admin/roles enforces CSRF
            csrf_header = get_settings().CSRF_HEADER_NAME
            assert (
                await owner_client.post(
                    "/api/v1/admin/roles",
                    json={"code": "NO_CSRF", "name": "No CSRF"},
                    headers={"Origin": "http://localhost:3000", "X-Organisation-ID": str(org_a_id)},
                )
            ).status_code == 403

            create_cookie = await owner_client.post(
                "/api/v1/admin/roles",
                json={
                    "code": "estimator_plus",
                    "name": "Estimator Plus",
                    "description": "Custom estimation role",
                    "permission_codes": ["crm.client.read", "commercial.quotation.create"],
                },
                headers={
                    "Origin": "http://localhost:3000",
                    csrf_header: owner_tokens["csrf_token"],
                    "X-Organisation-ID": str(org_a_id),
                },
            )
            assert create_cookie.status_code == 201
            created_role = create_cookie.json()
            assert created_role["code"] == "ESTIMATOR_PLUS"
            assert created_role["is_system"] is False
            assert created_role["organisation_id"] == str(org_a_id)
            assert created_role["permissions"] == [
                "commercial.quotation.create",
                "crm.client.read",
            ]
            created_role_id = uuid.UUID(created_role["id"])

            # Reject extra fields (code/is_system/organisation_id) & duplicate code/name & unknown perm
            assert (
                await owner_client.post(
                    "/api/v1/admin/roles",
                    json={"code": "ESTIMATOR_PLUS", "name": "Other Name"},
                    headers=owner_hdr,
                )
            ).status_code == 409
            assert (
                await owner_client.post(
                    "/api/v1/admin/roles",
                    json={
                        "code": "SYS_SPOOF",
                        "name": "Sys Spoof",
                        "is_system": True,
                    },
                    headers=owner_hdr,
                )
            ).status_code == 422
            assert (
                await owner_client.post(
                    "/api/v1/admin/roles",
                    json={
                        "code": "BAD_PERM",
                        "name": "Bad Perm",
                        "permission_codes": ["does.not.exist"],
                    },
                    headers=owner_hdr,
                )
            ).status_code == 400

            # System role code immutability & extra field rejection on PATCH
            assert (
                await owner_client.patch(
                    f"/api/v1/admin/roles/{owner_role_a.id}",
                    json={"code": "RENAMED_OWNER"},
                    headers=owner_hdr,
                )
            ).status_code == 422

            patch_custom = await owner_client.patch(
                f"/api/v1/admin/roles/{created_role_id}",
                json={"name": "Estimator Lead", "description": None},
                headers=owner_hdr,
            )
            assert patch_custom.status_code == 200
            assert patch_custom.json()["name"] == "Estimator Lead"
            assert patch_custom.json()["description"] is None

            # Record ID of unchanged crm.client.read RolePermission before atomic replacement
            async with session_factory() as db:
                rp_crm_id_before = (
                    await db.execute(
                        select(RolePermission.id).where(
                            RolePermission.role_id == created_role_id,
                            RolePermission.permission_id == all_perms["crm.client.read"].id,
                        )
                    )
                ).scalar_one()

            # Atomic sync keeps crm.client.read, removes commercial.quotation.create, adds projects.job.read
            sync_resp = await owner_client.put(
                f"/api/v1/admin/roles/{created_role_id}/permissions",
                json={"permission_codes": ["crm.client.read", "projects.job.read"]},
                headers=owner_hdr,
            )
            assert sync_resp.status_code == 200
            assert sync_resp.json()["permissions"] == ["crm.client.read", "projects.job.read"]

            async with session_factory() as db:
                rp_crm_id_after = (
                    await db.execute(
                        select(RolePermission.id).where(
                            RolePermission.role_id == created_role_id,
                            RolePermission.permission_id == all_perms["crm.client.read"].id,
                        )
                    )
                ).scalar_one()
                assert rp_crm_id_after == rp_crm_id_before

                sync_audits = (
                    await db.execute(
                        select(AuditLog).where(
                            AuditLog.organisation_id == org_a_id,
                            AuditLog.entity_id == str(created_role_id),
                            AuditLog.action == "rbac.role.permissions_updated",
                        )
                    )
                ).scalars().all()
                assert len(sync_audits) == 1
                assert sync_audits[0].event_metadata["added_permissions"] == ["projects.job.read"]
                assert sync_audits[0].event_metadata["removed_permissions"] == [
                    "commercial.quotation.create"
                ]

            # Cross-organisation isolation: Org A admin receives 404 for Org B role / membership
            assert (
                await owner_client.patch(
                    f"/api/v1/admin/roles/{foreign_role_b_id}",
                    json={"name": "Tamper Foreign"},
                    headers=owner_hdr,
                )
            ).status_code == 404
            assert (
                await owner_client.put(
                    f"/api/v1/admin/roles/{foreign_role_b_id}/permissions",
                    json={"permission_codes": ["crm.client.read"]},
                    headers=owner_hdr,
                )
            ).status_code == 404
            assert (
                await owner_client.patch(
                    f"/api/v1/admin/memberships/{m_owner_b_id}/status",
                    json={"status": "suspended"},
                    headers=owner_hdr,
                )
            ).status_code == 404

            # Org B owner listing should not expose Org A's roles
            list_b = await owner_client.get(
                "/api/v1/admin/roles",
                headers={
                    "Authorization": f"Bearer {owner_tokens['access_token']}",
                    "X-Organisation-ID": str(org_b_id),
                },
            )
            # owner has no permissions in Org B -> 403
            assert list_b.status_code == 403
    finally:
        await _cleanup_entities(
            user_ids=user_ids,
            membership_ids=membership_ids,
            role_ids=role_ids,
            department_ids=[],
            organisation_ids=organisation_ids,
        )


@pytest.mark.anyio
async def test_membership_lifecycle_role_assignments_and_escalation_guards(phase5_env) -> None:
    suffix = uuid.uuid4().hex[:8]
    now = datetime.now(timezone.utc)
    user_ids: list[uuid.UUID] = []
    membership_ids: list[uuid.UUID] = []
    role_ids: list[uuid.UUID] = []
    organisation_ids: list[uuid.UUID] = []

    session_factory = get_session_factory()
    try:
        async with session_factory() as db:
            all_perms = {
                p.code: p for p in (await db.execute(select(Permission))).scalars().all()
            }
            org = Organisation(
                code=f"P5E{suffix.upper()}",
                name=f"Phase 5 Escalation Org {suffix}",
                slug=f"p5e-{suffix}",
                is_active=True,
                settings={},
            )
            db.add(org)
            await db.flush()
            organisation_ids.append(org.id)

            owner = User(
                email=f"p5-own-{suffix}@example.com",
                full_name="Owner User",
                password_hash=hash_password(_TEST_PASSWORD),
                auth_provider="local",
                is_verified=True,
                is_active=True,
            )
            delegated = User(
                email=f"p5-del-{suffix}@example.com",
                full_name="Delegated Admin",
                password_hash=hash_password(_TEST_PASSWORD),
                auth_provider="local",
                is_verified=True,
                is_active=True,
            )
            member_user = User(
                email=f"p5-mem-{suffix}@example.com",
                full_name="Target Member",
                password_hash=hash_password(_TEST_PASSWORD),
                auth_provider="local",
                is_verified=True,
                is_active=True,
            )
            db.add_all([owner, delegated, member_user])
            await db.flush()
            user_ids.extend([owner.id, delegated.id, member_user.id])

            m_owner = OrganisationMembership(
                organisation_id=org.id,
                user_id=owner.id,
                status="active",
                joined_at=now,
            )
            m_delegated = OrganisationMembership(
                organisation_id=org.id,
                user_id=delegated.id,
                status="active",
                joined_at=now,
            )
            m_target = OrganisationMembership(
                organisation_id=org.id,
                user_id=member_user.id,
                status="invited",
                invited_at=now,
            )
            db.add_all([m_owner, m_delegated, m_target])
            await db.flush()
            membership_ids.extend([m_owner.id, m_delegated.id, m_target.id])

            owner_role = Role(
                organisation_id=org.id,
                code="OWNER_DIRECTOR",
                name="Owner / Director",
                is_system=True,
                is_active=True,
            )
            delegated_role = Role(
                organisation_id=org.id,
                code="DELEGATED_ADMIN",
                name="Delegated Admin",
                is_system=False,
                is_active=True,
            )
            crm_role = Role(
                organisation_id=org.id,
                code="CRM_STAFF",
                name="CRM Staff",
                is_system=False,
                is_active=True,
            )
            finance_role = Role(
                organisation_id=org.id,
                code="FINANCE_APPROVER",
                name="Finance Approver",
                is_system=False,
                is_active=True,
            )
            inactive_role = Role(
                organisation_id=org.id,
                code="INACTIVE_ROLE",
                name="Inactive Role",
                is_system=False,
                is_active=False,
            )
            db.add_all([owner_role, delegated_role, crm_role, finance_role, inactive_role])
            await db.flush()
            role_ids.extend(
                [owner_role.id, delegated_role.id, crm_role.id, finance_role.id, inactive_role.id]
            )

            for perm in all_perms.values():
                db.add(
                    RolePermission(
                        organisation_id=org.id,
                        role_id=owner_role.id,
                        permission_id=perm.id,
                    )
                )
            for code in (
                "administration.role.read",
                "administration.role.manage",
                "administration.membership.read",
                "administration.membership.manage",
                "crm.client.read",
            ):
                db.add(
                    RolePermission(
                        organisation_id=org.id,
                        role_id=delegated_role.id,
                        permission_id=all_perms[code].id,
                    )
                )
            db.add(
                RolePermission(
                    organisation_id=org.id,
                    role_id=crm_role.id,
                    permission_id=all_perms["crm.client.read"].id,
                )
            )
            db.add(
                RolePermission(
                    organisation_id=org.id,
                    role_id=finance_role.id,
                    permission_id=all_perms["finance.invoice.issue"].id,
                )
            )
            db.add(
                RolePermission(
                    organisation_id=org.id,
                    role_id=inactive_role.id,
                    permission_id=all_perms["crm.client.read"].id,
                )
            )
            db.add_all(
                [
                    UserRole(
                        organisation_id=org.id,
                        membership_id=m_owner.id,
                        role_id=owner_role.id,
                    ),
                    UserRole(
                        organisation_id=org.id,
                        membership_id=m_delegated.id,
                        role_id=delegated_role.id,
                    ),
                ]
            )
            await db.commit()

            m_owner_id = m_owner.id
            m_delegated_id = m_delegated.id
            m_target_id = m_target.id
            owner_role_id = owner_role.id
            crm_role_id = crm_role.id
            finance_role_id = finance_role.id
            inactive_role_id = inactive_role.id
            owner_email = owner.email
            delegated_email = delegated.email
            target_email = member_user.email

        app = create_app()
        transport = ASGITransport(app=app)
        async with (
            AsyncClient(transport=transport, base_url="http://localhost:3000") as owner_client,
            AsyncClient(transport=transport, base_url="http://localhost:3000") as del_client,
            AsyncClient(transport=transport, base_url="http://localhost:3000") as target_client,
        ):
            own_tok = (
                await owner_client.post(
                    "/api/v1/auth/login",
                    json={"email": owner_email, "password": _TEST_PASSWORD},
                )
            ).json()["access_token"]
            del_tok = (
                await del_client.post(
                    "/api/v1/auth/login",
                    json={"email": delegated_email, "password": _TEST_PASSWORD},
                )
            ).json()["access_token"]
            tgt_tok = (
                await target_client.post(
                    "/api/v1/auth/login",
                    json={"email": target_email, "password": _TEST_PASSWORD},
                )
            ).json()["access_token"]

            own_hdr = {"Authorization": f"Bearer {own_tok}"}
            del_hdr = {"Authorization": f"Bearer {del_tok}"}
            tgt_hdr = {"Authorization": f"Bearer {tgt_tok}"}

            # 1. Privilege escalation checks for delegated admin (lacks finance.invoice.issue)
            assert (
                await del_client.post(
                    "/api/v1/admin/roles",
                    json={
                        "code": "ESC_ROLE",
                        "name": "Escalation",
                        "permission_codes": ["finance.invoice.issue"],
                    },
                    headers=del_hdr,
                )
            ).status_code == 403
            assert (
                await del_client.patch(
                    f"/api/v1/admin/roles/{finance_role_id}",
                    json={"is_active": False},
                    headers=del_hdr,
                )
            ).status_code == 403
            assert (
                await del_client.put(
                    f"/api/v1/admin/roles/{finance_role_id}/permissions",
                    json={"permission_codes": ["crm.client.read"]},
                    headers=del_hdr,
                )
            ).status_code == 403
            assert (
                await del_client.post(
                    f"/api/v1/admin/memberships/{m_target_id}/roles",
                    json={"role_id": str(finance_role_id)},
                    headers=del_hdr,
                )
            ).status_code == 403
            assert (
                await del_client.post(
                    f"/api/v1/admin/memberships/{m_target_id}/roles",
                    json={"role_id": str(owner_role_id)},
                    headers=del_hdr,
                )
            ).status_code == 403
            assert (
                await del_client.delete(
                    f"/api/v1/admin/memberships/{m_owner_id}/roles/{owner_role_id}",
                    headers=del_hdr,
                )
            ).status_code == 403
            assert (
                await del_client.patch(
                    f"/api/v1/admin/memberships/{m_owner_id}/status",
                    json={"status": "suspended"},
                    headers=del_hdr,
                )
            ).status_code == 403

            # Verify failed escalation wrote ZERO governance audit events
            async with session_factory() as db:
                bad_audits = (
                    await db.execute(
                        select(AuditLog).where(
                            AuditLog.organisation_id == org.id,
                            AuditLog.actor_membership_id == m_delegated_id,
                            AuditLog.action.in_(
                                [
                                    "rbac.role.created",
                                    "rbac.role.updated",
                                    "rbac.role.permissions_updated",
                                    "rbac.user_role.assigned",
                                    "rbac.user_role.revoked",
                                    "membership.status.updated",
                                ]
                            ),
                        )
                    )
                ).scalars().all()
                assert bad_audits == []

            # 2. Invited membership role preassignment & activation lifecycle
            assert (
                await del_client.post(
                    f"/api/v1/admin/memberships/{m_target_id}/roles",
                    json={"role_id": str(inactive_role_id)},
                    headers=del_hdr,
                )
            ).status_code == 409

            preassign = await del_client.post(
                f"/api/v1/admin/memberships/{m_target_id}/roles",
                json={"role_id": str(crm_role_id)},
                headers=del_hdr,
            )
            assert preassign.status_code == 201
            assert preassign.json()["assigned_by_membership_id"] == str(m_delegated_id)

            # Duplicate assignment returns 409
            assert (
                await del_client.post(
                    f"/api/v1/admin/memberships/{m_target_id}/roles",
                    json={"role_id": str(crm_role_id)},
                    headers=del_hdr,
                )
            ).status_code == 409

            # Still invited -> cannot access org context or permissions yet
            assert (await target_client.get("/api/v1/auth/permissions", headers=tgt_hdr)).status_code == 403

            # Invalid invited -> suspended rejected (409)
            assert (
                await del_client.patch(
                    f"/api/v1/admin/memberships/{m_target_id}/status",
                    json={"status": "suspended"},
                    headers=del_hdr,
                )
            ).status_code == 409

            # Activate invited -> active; immediately resolves preassigned crm.client.read
            act_resp = await del_client.patch(
                f"/api/v1/admin/memberships/{m_target_id}/status",
                json={"status": "active", "reason": "Onboarding verified"},
                headers=del_hdr,
            )
            assert act_resp.status_code == 200
            assert act_resp.json()["status"] == "active"
            assert act_resp.json()["joined_at"] is not None

            perm_tgt = await target_client.get("/api/v1/auth/permissions", headers=tgt_hdr)
            assert perm_tgt.status_code == 200
            assert perm_tgt.json()["permissions"] == ["crm.client.read"]

            # 3. Suspend membership -> rejects new POST role assignments (409), keeps existing UserRole intact
            susp_resp = await del_client.patch(
                f"/api/v1/admin/memberships/{m_target_id}/status",
                json={"status": "suspended", "reason": "Temporary hold"},
                headers=del_hdr,
            )
            assert susp_resp.status_code == 200
            assert susp_resp.json()["status"] == "suspended"
            assert susp_resp.json()["suspended_at"] is not None
            assert [r["code"] for r in susp_resp.json()["roles"]] == ["CRM_STAFF"]

            # Create another allowed role to test POST rejection while suspended
            crm2 = (
                await owner_client.post(
                    "/api/v1/admin/roles",
                    json={"code": "CRM_EXTRA", "name": "CRM Extra"},
                    headers=own_hdr,
                )
            ).json()
            assert (
                await owner_client.post(
                    f"/api/v1/admin/memberships/{m_target_id}/roles",
                    json={"role_id": crm2["id"]},
                    headers=own_hdr,
                )
            ).status_code == 409

            # Reinstate suspended -> active preserves original CRM_STAFF role and joined_at
            reinstate = await del_client.patch(
                f"/api/v1/admin/memberships/{m_target_id}/status",
                json={"status": "active"},
                headers=del_hdr,
            )
            assert reinstate.status_code == 200
            assert reinstate.json()["status"] == "active"
            assert reinstate.json()["suspended_at"] is None
            assert [r["code"] for r in reinstate.json()["roles"]] == ["CRM_STAFF"]

            # Revoke membership -> terminal; preserves existing UserRole, rejects both POST & DELETE (409)
            rev_resp = await del_client.patch(
                f"/api/v1/admin/memberships/{m_target_id}/status",
                json={"status": "revoked", "reason": "Offboarded"},
                headers=del_hdr,
            )
            assert rev_resp.status_code == 200
            assert rev_resp.json()["status"] == "revoked"
            assert [r["code"] for r in rev_resp.json()["roles"]] == ["CRM_STAFF"]

            assert (
                await owner_client.post(
                    f"/api/v1/admin/memberships/{m_target_id}/roles",
                    json={"role_id": crm2["id"]},
                    headers=own_hdr,
                )
            ).status_code == 409
            assert (
                await owner_client.delete(
                    f"/api/v1/admin/memberships/{m_target_id}/roles/{crm_role_id}",
                    headers=own_hdr,
                )
            ).status_code == 409
            assert (
                await owner_client.patch(
                    f"/api/v1/admin/memberships/{m_target_id}/status",
                    json={"status": "active"},
                    headers=own_hdr,
                )
            ).status_code == 409

            # Self-suspension / self-revocation blocked even with other governance holders present
            assert (
                await del_client.patch(
                    f"/api/v1/admin/memberships/{m_delegated_id}/status",
                    json={"status": "suspended"},
                    headers=del_hdr,
                )
            ).status_code == 409
            assert (
                await owner_client.patch(
                    f"/api/v1/admin/memberships/{m_owner_id}/status",
                    json={"status": "revoked"},
                    headers=own_hdr,
                )
            ).status_code == 409

            # List memberships returns users, roles, and statuses cleanly
            members_list = await del_client.get("/api/v1/admin/memberships", headers=del_hdr)
            assert members_list.status_code == 200
            assert len(members_list.json()) == 3
    finally:
        await _cleanup_entities(
            user_ids=user_ids,
            membership_ids=membership_ids,
            role_ids=role_ids,
            department_ids=[],
            organisation_ids=organisation_ids,
        )


@pytest.mark.anyio
async def test_split_role_last_holder_and_unverified_backup_exclusion(phase5_env) -> None:
    suffix = uuid.uuid4().hex[:8]
    now = datetime.now(timezone.utc)
    user_ids: list[uuid.UUID] = []
    membership_ids: list[uuid.UUID] = []
    role_ids: list[uuid.UUID] = []
    organisation_ids: list[uuid.UUID] = []

    session_factory = get_session_factory()
    try:
        async with session_factory() as db:
            perms = {
                p.code: p
                for p in (
                    await db.execute(
                        select(Permission).where(
                            Permission.code.in_(
                                [
                                    "administration.role.manage",
                                    "administration.membership.manage",
                                ]
                            )
                        )
                    )
                )
                .scalars()
                .all()
            }
            org = Organisation(
                code=f"P5S{suffix.upper()}",
                name=f"Split Gov Org {suffix}",
                slug=f"p5s-{suffix}",
                is_active=True,
                settings={},
            )
            db.add(org)
            await db.flush()
            organisation_ids.append(org.id)

            admin = User(
                email=f"p5-split-{suffix}@example.com",
                full_name="Split Admin",
                password_hash=hash_password(_TEST_PASSWORD),
                auth_provider="local",
                is_verified=True,
                is_active=True,
            )
            unverified_backup = User(
                email=f"p5-unver-{suffix}@example.com",
                full_name="Unverified Backup",
                password_hash=hash_password(_TEST_PASSWORD),
                auth_provider="local",
                is_verified=False,
                is_active=True,
            )
            db.add_all([admin, unverified_backup])
            await db.flush()
            user_ids.extend([admin.id, unverified_backup.id])

            m_admin = OrganisationMembership(
                organisation_id=org.id,
                user_id=admin.id,
                status="active",
                joined_at=now,
            )
            m_unver = OrganisationMembership(
                organisation_id=org.id,
                user_id=unverified_backup.id,
                status="active",
                joined_at=now,
            )
            db.add_all([m_admin, m_unver])
            await db.flush()
            membership_ids.extend([m_admin.id, m_unver.id])

            # Split governance across Role A (role.manage) and Role B (membership.manage)
            role_a = Role(
                organisation_id=org.id,
                code="GOV_ROLE_MGR",
                name="Role Manager",
                is_system=False,
                is_active=True,
            )
            role_b = Role(
                organisation_id=org.id,
                code="GOV_MEMBER_MGR",
                name="Member Manager",
                is_system=False,
                is_active=True,
            )
            db.add_all([role_a, role_b])
            await db.flush()
            role_ids.extend([role_a.id, role_b.id])

            db.add_all(
                [
                    RolePermission(
                        organisation_id=org.id,
                        role_id=role_a.id,
                        permission_id=perms["administration.role.manage"].id,
                    ),
                    RolePermission(
                        organisation_id=org.id,
                        role_id=role_b.id,
                        permission_id=perms["administration.membership.manage"].id,
                    ),
                    UserRole(
                        organisation_id=org.id,
                        membership_id=m_admin.id,
                        role_id=role_a.id,
                    ),
                    UserRole(
                        organisation_id=org.id,
                        membership_id=m_admin.id,
                        role_id=role_b.id,
                    ),
                    # Unverified backup also holds both roles, must NOT satisfy active governance!
                    UserRole(
                        organisation_id=org.id,
                        membership_id=m_unver.id,
                        role_id=role_a.id,
                    ),
                    UserRole(
                        organisation_id=org.id,
                        membership_id=m_unver.id,
                        role_id=role_b.id,
                    ),
                ]
            )
            await db.commit()

            m_admin_id = m_admin.id
            m_unver_id = m_unver.id
            role_a_id = role_a.id
            role_b_id = role_b.id
            admin_email = admin.email

        app = create_app()
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://localhost:3000") as client:
            tok = (
                await client.post(
                    "/api/v1/auth/login",
                    json={"email": admin_email, "password": _TEST_PASSWORD},
                )
            ).json()["access_token"]
            hdr = {"Authorization": f"Bearer {tok}"}

            # Because unverified_backup is ineligible, m_admin is the ONLY valid governance holder:
            # 1) Deactivating Role A -> 409
            assert (
                await client.patch(
                    f"/api/v1/admin/roles/{role_a_id}",
                    json={"is_active": False},
                    headers=hdr,
                )
            ).status_code == 409
            # 2) Stripping role.manage from Role A -> 409
            assert (
                await client.put(
                    f"/api/v1/admin/roles/{role_a_id}/permissions",
                    json={"permission_codes": []},
                    headers=hdr,
                )
            ).status_code == 409
            # 3) Removing Role B from m_admin -> 409
            assert (
                await client.delete(
                    f"/api/v1/admin/memberships/{m_admin_id}/roles/{role_b_id}",
                    headers=hdr,
                )
            ).status_code == 409

            # Verify m_unver's account becomes eligible once verified -> now 2 valid holders exist!
            async with session_factory() as db:
                u = (
                    await db.execute(select(User).where(User.email == f"p5-unver-{suffix}@example.com"))
                ).scalar_one()
                u.is_verified = True
                await db.commit()

            # Now m_admin CAN remove Role B from m_admin (m_unver remains valid holder)
            ok_del = await client.delete(
                f"/api/v1/admin/memberships/{m_admin_id}/roles/{role_b_id}",
                headers=hdr,
            )
            assert ok_del.status_code == 200

            # And now m_unver is the sole holder -> Role A deactivation is blocked again (409)!
            assert (
                await client.patch(
                    f"/api/v1/admin/roles/{role_a_id}",
                    json={"is_active": False},
                    headers=hdr,
                )
            ).status_code == 409

            # m_unver attempting to strip role_a or self-suspend is also blocked (409)
            unver_tok = (
                await client.post(
                    "/api/v1/auth/login",
                    json={"email": f"p5-unver-{suffix}@example.com", "password": _TEST_PASSWORD},
                )
            ).json()["access_token"]
            unver_hdr = {"Authorization": f"Bearer {unver_tok}"}
            assert (
                await client.put(
                    f"/api/v1/admin/roles/{role_a_id}/permissions",
                    json={"permission_codes": []},
                    headers=unver_hdr,
                )
            ).status_code == 409
            assert (
                await client.patch(
                    f"/api/v1/admin/memberships/{m_unver_id}/status",
                    json={"status": "suspended"},
                    headers=unver_hdr,
                )
            ).status_code == 409
    finally:
        await _cleanup_entities(
            user_ids=user_ids,
            membership_ids=membership_ids,
            role_ids=role_ids,
            department_ids=[],
            organisation_ids=organisation_ids,
        )


@pytest.mark.anyio
async def test_post_lock_revalidation_when_permission_revoked_or_suspended(phase5_env) -> None:
    suffix = uuid.uuid4().hex[:8]
    now = datetime.now(timezone.utc)
    user_ids: list[uuid.UUID] = []
    membership_ids: list[uuid.UUID] = []
    role_ids: list[uuid.UUID] = []
    organisation_ids: list[uuid.UUID] = []

    session_factory = get_session_factory()
    try:
        async with session_factory() as db:
            perms = {
                p.code: p
                for p in (
                    await db.execute(
                        select(Permission).where(
                            Permission.code.in_(
                                [
                                    "administration.role.manage",
                                    "administration.membership.manage",
                                    "crm.client.read",
                                ]
                            )
                        )
                    )
                )
                .scalars()
                .all()
            }
            org = Organisation(
                code=f"P5L{suffix.upper()}",
                name=f"Lock Race Org {suffix}",
                slug=f"p5l-{suffix}",
                is_active=True,
                settings={},
            )
            db.add(org)
            await db.flush()
            organisation_ids.append(org.id)

            actor_a = User(
                email=f"p5-locka-{suffix}@example.com",
                full_name="Actor A",
                password_hash=hash_password(_TEST_PASSWORD),
                auth_provider="local",
                is_verified=True,
                is_active=True,
            )
            actor_b = User(
                email=f"p5-lockb-{suffix}@example.com",
                full_name="Actor B",
                password_hash=hash_password(_TEST_PASSWORD),
                auth_provider="local",
                is_verified=True,
                is_active=True,
            )
            db.add_all([actor_a, actor_b])
            await db.flush()
            user_ids.extend([actor_a.id, actor_b.id])

            m_a = OrganisationMembership(
                organisation_id=org.id,
                user_id=actor_a.id,
                status="active",
                joined_at=now,
            )
            m_b = OrganisationMembership(
                organisation_id=org.id,
                user_id=actor_b.id,
                status="active",
                joined_at=now,
            )
            db.add_all([m_a, m_b])
            await db.flush()
            membership_ids.extend([m_a.id, m_b.id])

            role_a = Role(
                organisation_id=org.id,
                code="LOCK_ROLE_A",
                name="Lock Role A",
                is_system=False,
                is_active=True,
            )
            role_b = Role(
                organisation_id=org.id,
                code="LOCK_ROLE_B",
                name="Lock Role B",
                is_system=False,
                is_active=True,
            )
            db.add_all([role_a, role_b])
            await db.flush()
            role_ids.extend([role_a.id, role_b.id])

            for r in (role_a, role_b):
                for p_code in (
                    "administration.role.manage",
                    "administration.membership.manage",
                    "crm.client.read",
                ):
                    db.add(
                        RolePermission(
                            organisation_id=org.id,
                            role_id=r.id,
                            permission_id=perms[p_code].id,
                        )
                    )
            db.add_all(
                [
                    UserRole(
                        organisation_id=org.id,
                        membership_id=m_a.id,
                        role_id=role_a.id,
                    ),
                    UserRole(
                        organisation_id=org.id,
                        membership_id=m_b.id,
                        role_id=role_b.id,
                    ),
                ]
            )
            await db.commit()

            org_id = org.id
            m_a_id = m_a.id
            m_b_id = m_b.id
            role_a_id = role_a.id
            role_b_id = role_b.id
            actor_a_email = actor_a.email
            actor_b_email = actor_b.email

        app = create_app()
        transport = ASGITransport(app=app)
        async with (
            AsyncClient(transport=transport, base_url="http://localhost:3000") as client_a,
            AsyncClient(transport=transport, base_url="http://localhost:3000") as client_b,
        ):
            tok_a = (
                await client_a.post(
                    "/api/v1/auth/login",
                    json={"email": actor_a_email, "password": _TEST_PASSWORD},
                )
            ).json()["access_token"]
            tok_b = (
                await client_b.post(
                    "/api/v1/auth/login",
                    json={"email": actor_b_email, "password": _TEST_PASSWORD},
                )
            ).json()["access_token"]
            hdr_a = {"Authorization": f"Bearer {tok_a}"}
            hdr_b = {"Authorization": f"Bearer {tok_b}"}

            # Case 1: Request A passes require_permissions(), then blocks on org FOR UPDATE lock.
            # While A waits, locker revokes A's administration.role.manage permission and commits.
            async with session_factory() as blocker_db:
                await blocker_db.execute(
                    select(Organisation).where(Organisation.id == org_id).with_for_update()
                )
                task_a = asyncio.create_task(
                    client_a.post(
                        "/api/v1/admin/roles",
                        json={"code": "SHOULD_NOT_EXIST", "name": "Should Not Exist"},
                        headers=hdr_a,
                    )
                )
                await _wait_for_ungranted_row_lock()

                # Revoke administration.role.manage from role_a while Request A is blocked on lock
                await blocker_db.execute(
                    delete(RolePermission).where(
                        RolePermission.organisation_id == org_id,
                        RolePermission.role_id == role_a_id,
                        RolePermission.permission_id == perms["administration.role.manage"].id,
                    )
                )
                await blocker_db.commit()

                resp_a = await task_a
                assert resp_a.status_code == 403
                assert resp_a.json() == {"detail": "Insufficient permissions."}

            async with session_factory() as db:
                ghost_role = (
                    await db.execute(
                        select(Role).where(
                            Role.organisation_id == org_id,
                            Role.code == "SHOULD_NOT_EXIST",
                        )
                    )
                ).scalar_one_or_none()
                assert ghost_role is None

                denial_audits = (
                    await db.execute(
                        select(AuditLog).where(
                            AuditLog.organisation_id == org_id,
                            AuditLog.actor_membership_id == m_a_id,
                            AuditLog.action == "rbac.permission.denied",
                        )
                    )
                ).scalars().all()
                assert len(denial_audits) == 1

            # Case 2: Request B passes require_permissions(), then blocks on org FOR UPDATE lock.
            # While B waits, locker suspends Actor B's membership and commits.
            async with session_factory() as blocker_db:
                await blocker_db.execute(
                    select(Organisation).where(Organisation.id == org_id).with_for_update()
                )
                task_b = asyncio.create_task(
                    client_b.post(
                        "/api/v1/admin/roles",
                        json={"code": "SHOULD_NOT_EXIST_2", "name": "Should Not Exist 2"},
                        headers=hdr_b,
                    )
                )
                await _wait_for_ungranted_row_lock()

                m_b_row = (
                    await blocker_db.execute(
                        select(OrganisationMembership).where(OrganisationMembership.id == m_b_id)
                    )
                ).scalar_one()
                m_b_row.status = "suspended"
                m_b_row.suspended_at = datetime.now(timezone.utc)
                await blocker_db.commit()

                resp_b = await task_b
                assert resp_b.status_code == 403

            async with session_factory() as db:
                ghost_role_2 = (
                    await db.execute(
                        select(Role).where(
                            Role.organisation_id == org_id,
                            Role.code == "SHOULD_NOT_EXIST_2",
                        )
                    )
                ).scalar_one_or_none()
                assert ghost_role_2 is None
    finally:
        await _cleanup_entities(
            user_ids=user_ids,
            membership_ids=membership_ids,
            role_ids=role_ids,
            department_ids=[],
            organisation_ids=organisation_ids,
        )


@pytest.mark.anyio
async def test_concurrent_governance_serialization_prevents_last_holder_loss(phase5_env) -> None:
    suffix = uuid.uuid4().hex[:8]
    now = datetime.now(timezone.utc)
    user_ids: list[uuid.UUID] = []
    membership_ids: list[uuid.UUID] = []
    role_ids: list[uuid.UUID] = []
    organisation_ids: list[uuid.UUID] = []

    session_factory = get_session_factory()
    try:
        async with session_factory() as db:
            perms = {
                p.code: p
                for p in (
                    await db.execute(
                        select(Permission).where(
                            Permission.code.in_(
                                [
                                    "administration.role.manage",
                                    "administration.membership.manage",
                                ]
                            )
                        )
                    )
                )
                .scalars()
                .all()
            }
            org = Organisation(
                code=f"P5C{suffix.upper()}",
                name=f"Concurrent Gov Org {suffix}",
                slug=f"p5c-{suffix}",
                is_active=True,
                settings={},
            )
            db.add(org)
            await db.flush()
            organisation_ids.append(org.id)

            u1 = User(
                email=f"p5-c1-{suffix}@example.com",
                full_name="Concurrent Admin 1",
                password_hash=hash_password(_TEST_PASSWORD),
                auth_provider="local",
                is_verified=True,
                is_active=True,
            )
            u2 = User(
                email=f"p5-c2-{suffix}@example.com",
                full_name="Concurrent Admin 2",
                password_hash=hash_password(_TEST_PASSWORD),
                auth_provider="local",
                is_verified=True,
                is_active=True,
            )
            db.add_all([u1, u2])
            await db.flush()
            user_ids.extend([u1.id, u2.id])

            m1 = OrganisationMembership(
                organisation_id=org.id,
                user_id=u1.id,
                status="active",
                joined_at=now,
            )
            m2 = OrganisationMembership(
                organisation_id=org.id,
                user_id=u2.id,
                status="active",
                joined_at=now,
            )
            db.add_all([m1, m2])
            await db.flush()
            membership_ids.extend([m1.id, m2.id])

            r1 = Role(
                organisation_id=org.id,
                code="CONC_GOV_1",
                name="Concurrent Gov 1",
                is_system=False,
                is_active=True,
            )
            r2 = Role(
                organisation_id=org.id,
                code="CONC_GOV_2",
                name="Concurrent Gov 2",
                is_system=False,
                is_active=True,
            )
            db.add_all([r1, r2])
            await db.flush()
            role_ids.extend([r1.id, r2.id])

            for r in (r1, r2):
                for code in ("administration.role.manage", "administration.membership.manage"):
                    db.add(
                        RolePermission(
                            organisation_id=org.id,
                            role_id=r.id,
                            permission_id=perms[code].id,
                        )
                    )
            db.add_all(
                [
                    UserRole(organisation_id=org.id, membership_id=m1.id, role_id=r1.id),
                    UserRole(organisation_id=org.id, membership_id=m2.id, role_id=r2.id),
                ]
            )
            await db.commit()

            org_id = org.id
            m1_id = m1.id
            m2_id = m2.id
            r1_id = r1.id
            r2_id = r2.id
            u1_email = u1.email
            u2_email = u2.email

        app = create_app()
        transport = ASGITransport(app=app)
        async with (
            AsyncClient(transport=transport, base_url="http://localhost:3000") as c1,
            AsyncClient(transport=transport, base_url="http://localhost:3000") as c2,
        ):
            tok1 = (
                await c1.post(
                    "/api/v1/auth/login",
                    json={"email": u1_email, "password": _TEST_PASSWORD},
                )
            ).json()["access_token"]
            tok2 = (
                await c2.post(
                    "/api/v1/auth/login",
                    json={"email": u2_email, "password": _TEST_PASSWORD},
                )
            ).json()["access_token"]
            hdr1 = {"Authorization": f"Bearer {tok1}"}
            hdr2 = {"Authorization": f"Bearer {tok2}"}

            # Cross-type concurrency race:
            # Request 1 strips governance perms from r1 via PUT /roles/{r1_id}/permissions
            # Request 2 removes r2 from m2 via DELETE /memberships/{m2_id}/roles/{r2_id}
            # Both serialize on the organisation row lock: exactly ONE succeeds (200) and ONE fails (409)!
            resp1, resp2 = await asyncio.gather(
                c1.put(
                    f"/api/v1/admin/roles/{r1_id}/permissions",
                    json={"permission_codes": []},
                    headers=hdr1,
                ),
                c2.delete(
                    f"/api/v1/admin/memberships/{m2_id}/roles/{r2_id}",
                    headers=hdr2,
                ),
            )
            statuses = sorted([resp1.status_code, resp2.status_code])
            assert statuses == [200, 409]

            async with session_factory() as db:
                from app.repositories.rbac import RbacRepository

                remaining = await RbacRepository.count_active_governance_holders(
                    db,
                    organisation_id=org_id,
                    required_codes=(
                        "administration.role.manage",
                        "administration.membership.manage",
                    ),
                )
                assert remaining == 1

                # Verify that the rolled-back failed mutation left ZERO audit entry for the loser,
                # and the winning mutation persisted exactly 1 audit entry.
                gov_audits = (
                    await db.execute(
                        select(AuditLog).where(
                            AuditLog.organisation_id == org_id,
                            AuditLog.action.in_(
                                ["rbac.role.permissions_updated", "rbac.user_role.revoked"]
                            ),
                        )
                    )
                ).scalars().all()
                assert len(gov_audits) == 1
    finally:
        await _cleanup_entities(
            user_ids=user_ids,
            membership_ids=membership_ids,
            role_ids=role_ids,
            department_ids=[],
            organisation_ids=organisation_ids,
        )


@pytest.mark.anyio
async def test_session_expires_while_waiting_on_organisation_lock(phase5_env) -> None:
    suffix = uuid.uuid4().hex[:8]
    now = datetime.now(timezone.utc)
    user_ids: list[uuid.UUID] = []
    membership_ids: list[uuid.UUID] = []
    role_ids: list[uuid.UUID] = []
    organisation_ids: list[uuid.UUID] = []

    session_factory = get_session_factory()
    try:
        async with session_factory() as db:
            perm = (
                await db.execute(
                    select(Permission).where(Permission.code == "administration.role.manage")
                )
            ).scalar_one()
            org = Organisation(
                code=f"P5X{suffix.upper()}",
                name=f"Expiry Lock Org {suffix}",
                slug=f"p5x-{suffix}",
                is_active=True,
                settings={},
            )
            db.add(org)
            await db.flush()
            organisation_ids.append(org.id)

            user = User(
                email=f"p5-exp-{suffix}@example.com",
                full_name="Expiring Lock Actor",
                password_hash=hash_password(_TEST_PASSWORD),
                auth_provider="local",
                is_verified=True,
                is_active=True,
            )
            db.add(user)
            await db.flush()
            user_ids.append(user.id)

            membership = OrganisationMembership(
                organisation_id=org.id,
                user_id=user.id,
                status="active",
                joined_at=now,
            )
            db.add(membership)
            await db.flush()
            membership_ids.append(membership.id)

            role = Role(
                organisation_id=org.id,
                code="EXP_LOCK_ADMIN",
                name="Expiry Lock Admin",
                is_system=False,
                is_active=True,
            )
            db.add(role)
            await db.flush()
            role_ids.append(role.id)

            db.add(
                RolePermission(
                    organisation_id=org.id,
                    role_id=role.id,
                    permission_id=perm.id,
                )
            )
            db.add(
                UserRole(
                    organisation_id=org.id,
                    membership_id=membership.id,
                    role_id=role.id,
                )
            )
            await db.commit()

            org_id = org.id
            actor_email = user.email

        app = create_app()
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://localhost:3000") as client:
            login_data = (
                await client.post(
                    "/api/v1/auth/login",
                    json={"email": actor_email, "password": _TEST_PASSWORD},
                )
            ).json()
            session_id = uuid.UUID(login_data["session_id"])
            hdr = {"Authorization": f"Bearer {login_data['access_token']}"}

            # Configure session to expire shortly after passing initial auth dependencies
            async with session_factory() as db:
                sess = (
                    await db.execute(select(UserSession).where(UserSession.id == session_id))
                ).scalar_one()
                expires_at = datetime.now(timezone.utc) + timedelta(seconds=1.2)
                sess.expires_at = expires_at
                await db.commit()

            async with session_factory() as blocker_db:
                await blocker_db.execute(
                    select(Organisation).where(Organisation.id == org_id).with_for_update()
                )
                task = asyncio.create_task(
                    client.post(
                        "/api/v1/admin/roles",
                        json={"code": "EXPIRED_LOCK_ROLE", "name": "Expired Lock Role"},
                        headers=hdr,
                    )
                )
                await _wait_for_ungranted_row_lock()

                # Wait while request is blocked on FOR UPDATE until real session expiry passes
                remaining_wait = (expires_at - datetime.now(timezone.utc)).total_seconds() + 0.15
                if remaining_wait > 0:
                    await asyncio.sleep(remaining_wait)

                await blocker_db.rollback()
                resp = await task
                assert resp.status_code == 401
                assert resp.json() == {"detail": "Invalid or expired session."}

            async with session_factory() as db:
                ghost_role = (
                    await db.execute(
                        select(Role).where(
                            Role.organisation_id == org_id,
                            Role.code == "EXPIRED_LOCK_ROLE",
                        )
                    )
                ).scalar_one_or_none()
                assert ghost_role is None

                created_audits = (
                    await db.execute(
                        select(AuditLog).where(
                            AuditLog.organisation_id == org_id,
                            AuditLog.action == "rbac.role.created",
                        )
                    )
                ).scalars().all()
                assert created_audits == []
    finally:
        await _cleanup_entities(
            user_ids=user_ids,
            membership_ids=membership_ids,
            role_ids=role_ids,
            department_ids=[],
            organisation_ids=organisation_ids,
        )
