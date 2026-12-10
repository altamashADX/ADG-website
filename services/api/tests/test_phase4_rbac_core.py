"""Phase 4 PostgreSQL-backed integration tests for RBAC core authorization."""

from __future__ import annotations

import dataclasses
import logging
import uuid
from datetime import datetime, timezone
from typing import Annotated

import pytest
from fastapi import APIRouter, Depends, FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db_session, require_permissions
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
from app.repositories.audit_log import AuditLogRepository
from app.services import rbac as rbac_service_module
from app.services.rbac import AuthorizedPrincipal

_TEST_JWT_SECRET = "phase4-test-jwt-secret-key-at-least-32-chars-long"
_TEST_PASSWORD = "Phase4!StrongPassword#2026"


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
async def phase4_env(monkeypatch: pytest.MonkeyPatch):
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


def _create_test_rbac_app() -> FastAPI:
    """Create a test-scoped FastAPI app mounting RBAC probe routes strictly for tests."""
    application = create_app()
    test_router = APIRouter(prefix="/api/v1/_test-rbac", tags=["_test-rbac"])

    @test_router.get("/client-read")
    async def read_client(
        authorized: Annotated[
            AuthorizedPrincipal,
            Depends(require_permissions("crm.client.read")),
        ],
    ) -> dict[str, object]:
        return {
            "organisation_id": str(authorized.principal.organisation.id),
            "membership_id": str(authorized.principal.membership.id),
            "roles": list(authorized.roles),
            "permissions": sorted(authorized.permissions),
            "frozen_check": dataclasses.is_dataclass(authorized),
        }

    @test_router.get("/multi-all")
    async def require_all(
        authorized: Annotated[
            AuthorizedPrincipal,
            Depends(
                require_permissions(
                    "crm.client.read",
                    "commercial.quotation.create",
                    match_all=True,
                )
            ),
        ],
    ) -> dict[str, object]:
        return {"roles": list(authorized.roles)}

    @test_router.get("/multi-any")
    async def require_any(
        authorized: Annotated[
            AuthorizedPrincipal,
            Depends(
                require_permissions(
                    "crm.client.read",
                    "finance.invoice.issue",
                    match_all=False,
                )
            ),
        ],
    ) -> dict[str, object]:
        return {"roles": list(authorized.roles)}

    @test_router.get("/finance-approve")
    async def approve_finance(
        authorized: Annotated[
            AuthorizedPrincipal,
            Depends(require_permissions("finance.invoice.issue")),
        ],
    ) -> dict[str, object]:
        return {"organisation_id": str(authorized.principal.organisation.id)}

    async def stage_unrelated_request_change(
        db: Annotated[AsyncSession, Depends(get_db_session)],
    ) -> None:
        # Stage a temporary Department row on the request-scoped AsyncSession WITHOUT committing.
        # On 403 denial, isolated audit writing must NOT commit this staged request change.
        adg_id = (
            await db.execute(select(Organisation.id).where(Organisation.code == "ADG"))
        ).scalar_one()
        db.add(
            Department(
                organisation_id=adg_id,
                code="UNCOMMITTED_PROBE",
                name="Should Never Commit",
                is_active=True,
            )
        )
        await db.flush()

    @test_router.post(
        "/staged-tx-probe",
        dependencies=[Depends(stage_unrelated_request_change)],
    )
    async def staged_tx_probe(
        authorized: Annotated[
            AuthorizedPrincipal,
            Depends(require_permissions("finance.invoice.issue")),
        ],
    ) -> dict[str, object]:
        return {"ok": True}

    application.include_router(test_router)
    return application


async def _cleanup_entities(
    *,
    user_ids: list[uuid.UUID],
    membership_ids: list[uuid.UUID],
    role_ids: list[uuid.UUID],
    role_permission_ids: list[uuid.UUID],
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

        user_role_filters = []
        if membership_ids:
            user_role_filters.append(UserRole.membership_id.in_(membership_ids))
        if role_ids:
            user_role_filters.append(UserRole.role_id.in_(role_ids))
        if user_role_filters:
            await db.execute(delete(UserRole).where(or_(*user_role_filters)))

        if role_permission_ids:
            await db.execute(
                delete(RolePermission).where(RolePermission.id.in_(role_permission_ids))
            )
        if role_ids:
            await db.execute(delete(RolePermission).where(RolePermission.role_id.in_(role_ids)))

        if membership_ids:
            await db.execute(
                delete(OrganisationMembership).where(
                    OrganisationMembership.id.in_(membership_ids)
                )
            )
        if role_ids:
            await db.execute(delete(Role).where(Role.id.in_(role_ids)))
        if department_ids:
            await db.execute(delete(Department).where(Department.id.in_(department_ids)))
        if organisation_ids:
            await db.execute(
                delete(Organisation).where(Organisation.id.in_(organisation_ids))
            )
        if user_ids:
            await db.execute(delete(User).where(User.id.in_(user_ids)))

        await db.commit()


def test_require_permissions_validates_configuration() -> None:
    with pytest.raises(ValueError):
        require_permissions()
    with pytest.raises(ValueError):
        require_permissions("")
    with pytest.raises(ValueError):
        require_permissions("CRM.CLIENT.READ")
    with pytest.raises(ValueError):
        require_permissions(" crm.client.read ")


@pytest.mark.anyio
async def test_live_permissions_aggregation_revocation_and_inactive_roles(phase4_env) -> None:
    suffix = uuid.uuid4().hex[:8]
    email = f"p4-live-{suffix}@example.com"
    now = datetime.now(timezone.utc)
    user_ids: list[uuid.UUID] = []
    membership_ids: list[uuid.UUID] = []
    role_ids: list[uuid.UUID] = []
    role_permission_ids: list[uuid.UUID] = []

    session_factory = get_session_factory()
    try:
        async with session_factory() as db:
            adg_org = (
                await db.execute(select(Organisation).where(Organisation.code == "ADG"))
            ).scalar_one()
            perms = {
                p.code: p
                for p in (
                    await db.execute(
                        select(Permission).where(
                            Permission.code.in_(
                                [
                                    "crm.client.read",
                                    "commercial.quotation.create",
                                    "finance.invoice.issue",
                                ]
                            )
                        )
                    )
                )
                .scalars()
                .all()
            }
            assert len(perms) == 3

            user = User(
                email=email,
                full_name="Phase 4 Multi Role User",
                password_hash=hash_password(_TEST_PASSWORD),
                auth_provider="local",
                is_verified=True,
                is_active=True,
            )
            db.add(user)
            await db.flush()
            user_ids.append(user.id)

            membership = OrganisationMembership(
                organisation_id=adg_org.id,
                user_id=user.id,
                status="active",
                joined_at=now,
            )
            db.add(membership)
            await db.flush()
            membership_ids.append(membership.id)

            role_sales = Role(
                organisation_id=adg_org.id,
                code=f"P4_SALES_{suffix.upper()}",
                name=f"P4 Sales {suffix}",
                is_system=False,
                is_active=True,
            )
            role_est = Role(
                organisation_id=adg_org.id,
                code=f"P4_EST_{suffix.upper()}",
                name=f"P4 Est {suffix}",
                is_system=False,
                is_active=True,
            )
            db.add_all([role_sales, role_est])
            await db.flush()
            role_ids.extend([role_sales.id, role_est.id])

            rp_sales = RolePermission(
                organisation_id=adg_org.id,
                role_id=role_sales.id,
                permission_id=perms["crm.client.read"].id,
            )
            rp_est = RolePermission(
                organisation_id=adg_org.id,
                role_id=role_est.id,
                permission_id=perms["commercial.quotation.create"].id,
            )
            db.add_all([rp_sales, rp_est])
            await db.flush()
            role_permission_ids.extend([rp_sales.id, rp_est.id])

            # Start with only role_sales assigned
            ur_sales = UserRole(
                organisation_id=adg_org.id,
                membership_id=membership.id,
                role_id=role_sales.id,
            )
            db.add(ur_sales)
            await db.commit()

            adg_id = adg_org.id
            membership_id = membership.id
            role_sales_id = role_sales.id
            role_est_id = role_est.id
            rp_est_id = rp_est.id
            role_sales_code = role_sales.code
            role_est_code = role_est.code

        app = _create_test_rbac_app()
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://localhost:3000") as client:
            login_resp = await client.post(
                "/api/v1/auth/login",
                json={"email": email, "password": _TEST_PASSWORD},
            )
            assert login_resp.status_code == 200
            bearer = {"Authorization": f"Bearer {login_resp.json()['access_token']}"}

            # 1. Single-role introspection & authorized access
            perm_resp = await client.get("/api/v1/auth/permissions", headers=bearer)
            assert perm_resp.status_code == 200
            assert perm_resp.json() == {
                "organisation_id": str(adg_id),
                "membership_id": str(membership_id),
                "roles": [role_sales_code],
                "permissions": ["crm.client.read"],
            }

            client_read = await client.get("/api/v1/_test-rbac/client-read", headers=bearer)
            assert client_read.status_code == 200
            assert client_read.json()["frozen_check"] is True

            # Fails match_all when second permission is missing; passes match_any
            assert (await client.get("/api/v1/_test-rbac/multi-all", headers=bearer)).status_code == 403
            assert (await client.get("/api/v1/_test-rbac/multi-any", headers=bearer)).status_code == 200

            # Verify AuthorizedPrincipal immutability
            async with session_factory() as db:
                from app.services.rbac import AuthorizedPrincipal
                from app.services.membership import CurrentPrincipal
                # Construct check via resolve_authorized_principal
                m_row = (
                    await db.execute(
                        select(OrganisationMembership).where(
                            OrganisationMembership.id == membership_id
                        )
                    )
                ).scalar_one()
                u_row = (
                    await db.execute(select(User).where(User.id == m_row.user_id))
                ).scalar_one()
                o_row = (
                    await db.execute(select(Organisation).where(Organisation.id == adg_id))
                ).scalar_one()
                s_row = (
                    await db.execute(select(UserSession).where(UserSession.user_id == u_row.id))
                ).scalar_one()
                ap = AuthorizedPrincipal(
                    principal=CurrentPrincipal(
                        user=u_row,
                        session=s_row,
                        organisation=o_row,
                        membership=m_row,
                        department=None,
                    ),
                    roles=(role_sales_code,),
                    permissions=frozenset({"crm.client.read"}),
                )
                with pytest.raises(dataclasses.FrozenInstanceError):
                    ap.roles = ()  # type: ignore[misc]

            # 2. Assign second role -> live multi-role aggregation takes effect immediately (same JWT!)
            async with session_factory() as db:
                db.add(
                    UserRole(
                        organisation_id=adg_id,
                        membership_id=membership_id,
                        role_id=role_est_id,
                    )
                )
                await db.commit()

            perm_resp_multi = await client.get("/api/v1/auth/permissions", headers=bearer)
            assert perm_resp_multi.status_code == 200
            assert perm_resp_multi.json()["roles"] == sorted([role_sales_code, role_est_code])
            assert perm_resp_multi.json()["permissions"] == [
                "commercial.quotation.create",
                "crm.client.read",
            ]
            assert (await client.get("/api/v1/_test-rbac/multi-all", headers=bearer)).status_code == 200

            # 3. Deactivate role_est -> immediately drops commercial.quotation.create (no stale cache)
            async with session_factory() as db:
                est_row = (await db.execute(select(Role).where(Role.id == role_est_id))).scalar_one()
                est_row.is_active = False
                await db.commit()

            assert (await client.get("/api/v1/_test-rbac/multi-all", headers=bearer)).status_code == 403
            perm_after_inact = await client.get("/api/v1/auth/permissions", headers=bearer)
            assert perm_after_inact.json()["roles"] == [role_sales_code]
            assert perm_after_inact.json()["permissions"] == ["crm.client.read"]

            # Re-activate role_est, then revoke its RolePermission -> role remains listed, permission revoked
            async with session_factory() as db:
                est_row = (await db.execute(select(Role).where(Role.id == role_est_id))).scalar_one()
                est_row.is_active = True
                await db.execute(delete(RolePermission).where(RolePermission.id == rp_est_id))
                await db.commit()

            perm_after_rp_del = await client.get("/api/v1/auth/permissions", headers=bearer)
            assert perm_after_rp_del.json()["roles"] == sorted([role_sales_code, role_est_code])
            assert perm_after_rp_del.json()["permissions"] == ["crm.client.read"]
            assert (await client.get("/api/v1/_test-rbac/multi-all", headers=bearer)).status_code == 403

            # 4. Revoke UserRole completely -> zero roles & empty permissions immediately
            async with session_factory() as db:
                await db.execute(
                    delete(UserRole).where(
                        UserRole.membership_id == membership_id,
                        UserRole.role_id.in_([role_sales_id, role_est_id]),
                    )
                )
                await db.commit()

            perm_zero = await client.get("/api/v1/auth/permissions", headers=bearer)
            assert perm_zero.json()["roles"] == []
            assert perm_zero.json()["permissions"] == []
            assert (await client.get("/api/v1/_test-rbac/client-read", headers=bearer)).status_code == 403
            assert (await client.get("/api/v1/_test-rbac/multi-any", headers=bearer)).status_code == 403
    finally:
        await _cleanup_entities(
            user_ids=user_ids,
            membership_ids=membership_ids,
            role_ids=role_ids,
            role_permission_ids=role_permission_ids,
            department_ids=[],
            organisation_ids=[],
        )


@pytest.mark.anyio
async def test_no_owner_director_bypass_and_cross_organisation_isolation(phase4_env) -> None:
    suffix = uuid.uuid4().hex[:8]
    email = f"p4-iso-{suffix}@example.com"
    now = datetime.now(timezone.utc)
    user_ids: list[uuid.UUID] = []
    membership_ids: list[uuid.UUID] = []
    role_ids: list[uuid.UUID] = []
    role_permission_ids: list[uuid.UUID] = []
    organisation_ids: list[uuid.UUID] = []

    session_factory = get_session_factory()
    try:
        async with session_factory() as db:
            adg_org = (
                await db.execute(select(Organisation).where(Organisation.code == "ADG"))
            ).scalar_one()
            perms = {
                p.code: p
                for p in (
                    await db.execute(
                        select(Permission).where(
                            Permission.code.in_(
                                ["crm.client.read", "finance.invoice.issue"]
                            )
                        )
                    )
                )
                .scalars()
                .all()
            }

            org_b = Organisation(
                code=f"P4B{suffix.upper()}",
                name=f"Phase 4 Org B {suffix}",
                slug=f"p4b-{suffix}",
                is_active=True,
                settings={},
            )
            db.add(org_b)
            await db.flush()
            organisation_ids.append(org_b.id)

            user = User(
                email=email,
                full_name="Cross Org RBAC User",
                password_hash=hash_password(_TEST_PASSWORD),
                auth_provider="local",
                is_verified=True,
                is_active=True,
            )
            db.add(user)
            await db.flush()
            user_ids.append(user.id)

            m_adg = OrganisationMembership(
                organisation_id=adg_org.id,
                user_id=user.id,
                status="active",
                joined_at=now,
            )
            m_org_b = OrganisationMembership(
                organisation_id=org_b.id,
                user_id=user.id,
                status="active",
                joined_at=now,
            )
            db.add_all([m_adg, m_org_b])
            await db.flush()
            membership_ids.extend([m_adg.id, m_org_b.id])

            # Temporary ADG role with crm.client.read ONLY
            adg_role = Role(
                organisation_id=adg_org.id,
                code=f"P4_ADG_READ_{suffix.upper()}",
                name=f"P4 ADG Read {suffix}",
                is_system=False,
                is_active=True,
            )
            # Org B system OWNER_DIRECTOR role (used strictly to prove NO hardcoded bypass!)
            org_b_owner_role = Role(
                organisation_id=org_b.id,
                code="OWNER_DIRECTOR",
                name="Owner / Director",
                is_system=True,
                is_active=True,
            )
            db.add_all([adg_role, org_b_owner_role])
            await db.flush()
            role_ids.extend([adg_role.id, org_b_owner_role.id])

            rp_adg = RolePermission(
                organisation_id=adg_org.id,
                role_id=adg_role.id,
                permission_id=perms["crm.client.read"].id,
            )
            rp_b_fin = RolePermission(
                organisation_id=org_b.id,
                role_id=org_b_owner_role.id,
                permission_id=perms["finance.invoice.issue"].id,
            )
            db.add_all([rp_adg, rp_b_fin])
            await db.flush()
            role_permission_ids.extend([rp_adg.id, rp_b_fin.id])

            db.add_all(
                [
                    UserRole(
                        organisation_id=adg_org.id,
                        membership_id=m_adg.id,
                        role_id=adg_role.id,
                    ),
                    UserRole(
                        organisation_id=org_b.id,
                        membership_id=m_org_b.id,
                        role_id=org_b_owner_role.id,
                    ),
                ]
            )
            await db.commit()

            adg_id = adg_org.id
            org_b_id = org_b.id
            m_adg_id = m_adg.id
            m_org_b_id = m_org_b.id
            rp_b_fin_id = rp_b_fin.id

        app = _create_test_rbac_app()
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://localhost:3000") as client:
            login_resp = await client.post(
                "/api/v1/auth/login",
                json={"email": email, "password": _TEST_PASSWORD},
            )
            assert login_resp.status_code == 200
            bearer = {"Authorization": f"Bearer {login_resp.json()['access_token']}"}

            # Org B allows finance.invoice.issue via OWNER_DIRECTOR's granted RolePermission
            ok_b = await client.get(
                "/api/v1/_test-rbac/finance-approve",
                headers={**bearer, "X-Organisation-ID": str(org_b_id)},
            )
            assert ok_b.status_code == 200

            # Org A denies finance.invoice.issue even though user is OWNER_DIRECTOR in Org B
            deny_adg = await client.get(
                "/api/v1/_test-rbac/finance-approve",
                headers={**bearer, "X-Organisation-ID": str(adg_id)},
            )
            assert deny_adg.status_code == 403
            assert deny_adg.json() == {"detail": "Insufficient permissions."}

            # Removing finance.invoice.issue from OWNER_DIRECTOR in Org B IMMEDIATELY denies (no bypass!)
            async with session_factory() as db:
                await db.execute(delete(RolePermission).where(RolePermission.id == rp_b_fin_id))
                await db.commit()

            deny_owner_without_perm = await client.get(
                "/api/v1/_test-rbac/finance-approve",
                headers={**bearer, "X-Organisation-ID": str(org_b_id)},
            )
            assert deny_owner_without_perm.status_code == 403

            # Verify denial audit logs are strictly organisation-scoped
            async with session_factory() as db:
                adg_audits = (
                    await db.execute(
                        select(AuditLog).where(
                            AuditLog.organisation_id == adg_id,
                            AuditLog.actor_membership_id == m_adg_id,
                            AuditLog.action == "rbac.permission.denied",
                        )
                    )
                ).scalars().all()
                org_b_audits = (
                    await db.execute(
                        select(AuditLog).where(
                            AuditLog.organisation_id == org_b_id,
                            AuditLog.actor_membership_id == m_org_b_id,
                            AuditLog.action == "rbac.permission.denied",
                        )
                    )
                ).scalars().all()
                assert len(adg_audits) == 1
                assert len(org_b_audits) == 1
                assert adg_audits[0].event_metadata["required_permissions"] == ["finance.invoice.issue"]
                assert org_b_audits[0].event_metadata["granted_roles"] == ["OWNER_DIRECTOR"]

            # Suspending Org B membership fails closed even though UserRole OWNER_DIRECTOR remains
            async with session_factory() as db:
                # Re-grant crm.client.read to OWNER_DIRECTOR in Org B, then suspend membership
                rp_b_crm = RolePermission(
                    organisation_id=org_b_id,
                    role_id=org_b_owner_role.id,
                    permission_id=perms["crm.client.read"].id,
                )
                db.add(rp_b_crm)
                m_row = (
                    await db.execute(
                        select(OrganisationMembership).where(
                            OrganisationMembership.id == m_org_b_id
                        )
                    )
                ).scalar_one()
                m_row.status = "suspended"
                m_row.suspended_at = datetime.now(timezone.utc)
                await db.commit()

            suspended_resp = await client.get(
                "/api/v1/_test-rbac/client-read",
                headers={**bearer, "X-Organisation-ID": str(org_b_id)},
            )
            assert suspended_resp.status_code == 403

            # ADG remains active and permitted
            adg_ok = await client.get(
                "/api/v1/_test-rbac/client-read",
                headers={**bearer, "X-Organisation-ID": str(adg_id)},
            )
            assert adg_ok.status_code == 200
    finally:
        await _cleanup_entities(
            user_ids=user_ids,
            membership_ids=membership_ids,
            role_ids=role_ids,
            role_permission_ids=role_permission_ids,
            department_ids=[],
            organisation_ids=organisation_ids,
        )


@pytest.mark.anyio
async def test_isolated_denial_audit_and_audit_failure_resilience(
    phase4_env,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    suffix = uuid.uuid4().hex[:8]
    email = f"p4-audit-{suffix}@example.com"
    now = datetime.now(timezone.utc)
    user_ids: list[uuid.UUID] = []
    membership_ids: list[uuid.UUID] = []
    role_ids: list[uuid.UUID] = []
    role_permission_ids: list[uuid.UUID] = []

    session_factory = get_session_factory()
    try:
        async with session_factory() as db:
            adg_org = (
                await db.execute(select(Organisation).where(Organisation.code == "ADG"))
            ).scalar_one()
            crm_perm = (
                await db.execute(select(Permission).where(Permission.code == "crm.client.read"))
            ).scalar_one()

            user = User(
                email=email,
                full_name="Audit Isolation User",
                password_hash=hash_password(_TEST_PASSWORD),
                auth_provider="local",
                is_verified=True,
                is_active=True,
            )
            db.add(user)
            await db.flush()
            user_ids.append(user.id)

            membership = OrganisationMembership(
                organisation_id=adg_org.id,
                user_id=user.id,
                status="active",
                joined_at=now,
            )
            db.add(membership)
            await db.flush()
            membership_ids.append(membership.id)

            role = Role(
                organisation_id=adg_org.id,
                code=f"P4_AUD_{suffix.upper()}",
                name=f"P4 Audit {suffix}",
                is_system=False,
                is_active=True,
            )
            db.add(role)
            await db.flush()
            role_ids.append(role.id)

            rp = RolePermission(
                organisation_id=adg_org.id,
                role_id=role.id,
                permission_id=crm_perm.id,
            )
            db.add(rp)
            await db.flush()
            role_permission_ids.append(rp.id)

            db.add(
                UserRole(
                    organisation_id=adg_org.id,
                    membership_id=membership.id,
                    role_id=role.id,
                )
            )
            await db.commit()

            adg_id = adg_org.id
            membership_id = membership.id

        app = _create_test_rbac_app()
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://localhost:3000") as client:
            login_resp = await client.post(
                "/api/v1/auth/login",
                json={"email": email, "password": _TEST_PASSWORD},
            )
            assert login_resp.status_code == 200
            bearer = {"Authorization": f"Bearer {login_resp.json()['access_token']}"}
            req_uuid = str(uuid.uuid4())

            # 1. Request stages an uncommitted Department in request DB before RBAC fails (403).
            #    Isolated audit must commit ONLY the audit log and NEVER commit UNCOMMITTED_PROBE!
            probe_resp = await client.post(
                "/api/v1/_test-rbac/staged-tx-probe",
                headers={**bearer, "X-Request-ID": req_uuid},
            )
            assert probe_resp.status_code == 403
            assert probe_resp.json() == {"detail": "Insufficient permissions."}

            async with session_factory() as db:
                uncommitted_dept = (
                    await db.execute(
                        select(Department).where(
                            Department.organisation_id == adg_id,
                            Department.code == "UNCOMMITTED_PROBE",
                        )
                    )
                ).scalar_one_or_none()
                assert uncommitted_dept is None

                audits = (
                    await db.execute(
                        select(AuditLog).where(
                            AuditLog.organisation_id == adg_id,
                            AuditLog.actor_membership_id == membership_id,
                            AuditLog.action == "rbac.permission.denied",
                        )
                    )
                ).scalars().all()
                assert len(audits) == 1
                assert str(audits[0].request_id) == req_uuid
                assert audits[0].entity_type == "endpoint"
                assert audits[0].entity_id == "/api/v1/_test-rbac/staged-tx-probe"
                assert audits[0].event_metadata["method"] == "POST"

            # 2. Simulate isolated audit write failure:
            #    Must STILL return 403, NEVER grant access, NEVER commit staged request DB writes,
            #    never expose internal errors in response, and log a structured non-sensitive error.
            async def _failing_record_event(*args, **kwargs):
                raise RuntimeError("sensitive-internal-db-secret-should-not-leak")

            monkeypatch.setattr(AuditLogRepository, "record_event", _failing_record_event)
            caplog.set_level(logging.ERROR, logger="app.services.rbac")

            fail_audit_resp = await client.post(
                "/api/v1/_test-rbac/staged-tx-probe",
                headers=bearer,
            )
            assert fail_audit_resp.status_code == 403
            assert fail_audit_resp.json() == {"detail": "Insufficient permissions."}
            assert "sensitive-internal-db-secret" not in fail_audit_resp.text

            async with session_factory() as db:
                uncommitted_dept_2 = (
                    await db.execute(
                        select(Department).where(
                            Department.organisation_id == adg_id,
                            Department.code == "UNCOMMITTED_PROBE",
                        )
                    )
                ).scalar_one_or_none()
                assert uncommitted_dept_2 is None

            error_records = [
                rec
                for rec in caplog.records
                if rec.name == "app.services.rbac" and rec.levelno == logging.ERROR
            ]
            assert len(error_records) == 1
            record = error_records[0]
            assert record.getMessage() == "rbac_permission_denial_audit_failed"
            assert getattr(record, "organisation_id") == str(adg_id)
            assert getattr(record, "membership_id") == str(membership_id)
            assert getattr(record, "error_type") == "RuntimeError"
            assert "sensitive-internal-db-secret" not in record.getMessage()
    finally:
        await _cleanup_entities(
            user_ids=user_ids,
            membership_ids=membership_ids,
            role_ids=role_ids,
            role_permission_ids=role_permission_ids,
            department_ids=[],
            organisation_ids=[],
        )


@pytest.mark.anyio
async def test_denial_audit_session_factory_failure_resilience(
    phase4_env,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    suffix = uuid.uuid4().hex[:8]
    email = f"p4-audsf-{suffix}@example.com"
    now = datetime.now(timezone.utc)
    user_ids: list[uuid.UUID] = []
    membership_ids: list[uuid.UUID] = []
    role_ids: list[uuid.UUID] = []
    role_permission_ids: list[uuid.UUID] = []

    session_factory = get_session_factory()
    try:
        async with session_factory() as db:
            adg_org = (
                await db.execute(select(Organisation).where(Organisation.code == "ADG"))
            ).scalar_one()
            crm_perm = (
                await db.execute(select(Permission).where(Permission.code == "crm.client.read"))
            ).scalar_one()

            user = User(
                email=email,
                full_name="Audit SessionFactory Failure User",
                password_hash=hash_password(_TEST_PASSWORD),
                auth_provider="local",
                is_verified=True,
                is_active=True,
            )
            db.add(user)
            await db.flush()
            user_ids.append(user.id)

            membership = OrganisationMembership(
                organisation_id=adg_org.id,
                user_id=user.id,
                status="active",
                joined_at=now,
            )
            db.add(membership)
            await db.flush()
            membership_ids.append(membership.id)

            role = Role(
                organisation_id=adg_org.id,
                code=f"P4_SF_{suffix.upper()}",
                name=f"P4 SF {suffix}",
                is_system=False,
                is_active=True,
            )
            db.add(role)
            await db.flush()
            role_ids.append(role.id)

            rp = RolePermission(
                organisation_id=adg_org.id,
                role_id=role.id,
                permission_id=crm_perm.id,
            )
            db.add(rp)
            await db.flush()
            role_permission_ids.append(rp.id)

            db.add(
                UserRole(
                    organisation_id=adg_org.id,
                    membership_id=membership.id,
                    role_id=role.id,
                )
            )
            await db.commit()

            adg_id = adg_org.id
            membership_id = membership.id

        app = _create_test_rbac_app()
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://localhost:3000") as client:
            login_resp = await client.post(
                "/api/v1/auth/login",
                json={"email": email, "password": _TEST_PASSWORD},
            )
            assert login_resp.status_code == 200
            bearer = {"Authorization": f"Bearer {login_resp.json()['access_token']}"}

            def _failing_session_factory():
                raise RuntimeError("sensitive-audit-pool-failure-secret")

            monkeypatch.setattr(
                rbac_service_module,
                "get_session_factory",
                _failing_session_factory,
            )
            caplog.set_level(logging.ERROR, logger="app.services.rbac")

            resp = await client.post(
                "/api/v1/_test-rbac/staged-tx-probe",
                headers=bearer,
            )
            assert resp.status_code == 403
            assert resp.json() == {"detail": "Insufficient permissions."}
            assert "sensitive-audit-pool-failure-secret" not in resp.text

            async with session_factory() as db:
                uncommitted_dept = (
                    await db.execute(
                        select(Department).where(
                            Department.organisation_id == adg_id,
                            Department.code == "UNCOMMITTED_PROBE",
                        )
                    )
                ).scalar_one_or_none()
                assert uncommitted_dept is None

            error_records = [
                rec
                for rec in caplog.records
                if rec.name == "app.services.rbac" and rec.levelno == logging.ERROR
            ]
            assert len(error_records) == 1
            record = error_records[0]
            assert record.getMessage() == "rbac_permission_denial_audit_failed"
            assert getattr(record, "organisation_id") == str(adg_id)
            assert getattr(record, "membership_id") == str(membership_id)
            assert getattr(record, "error_type") == "RuntimeError"
            assert "sensitive-audit-pool-failure-secret" not in record.getMessage()
    finally:
        await _cleanup_entities(
            user_ids=user_ids,
            membership_ids=membership_ids,
            role_ids=role_ids,
            role_permission_ids=role_permission_ids,
            department_ids=[],
            organisation_ids=[],
        )
