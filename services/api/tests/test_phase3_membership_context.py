"""Phase 3 PostgreSQL-backed integration tests for organisation membership context."""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from datetime import datetime, timezone

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, select

from app.core.config import get_settings
from app.core.rate_limit import login_rate_limiter
from app.core.security import hash_password
from app.db.session import dispose_engine, get_session_factory
from app.main import create_app
from app.models.organisation import Department, Organisation
from app.models.session import UserSession
from app.models.user import OrganisationMembership, User
from tests.disposable_db import managed_disposable_database

_TEST_JWT_SECRET = "phase3-test-jwt-secret-key-at-least-32-chars-long"
_TEST_PASSWORD = "Phase3!StrongPassword#2026"


@pytest.fixture(scope="module")
def phase3_disposable_db() -> Iterator[str]:
    """Provide a seeded disposable PostgreSQL test database for Phase 3."""
    with managed_disposable_database("phase3", seed=True) as test_db_url:
        yield test_db_url


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
async def phase3_env(phase3_disposable_db: str, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("DATABASE_URL", phase3_disposable_db)
    monkeypatch.setenv("JWT_SECRET_KEY", _TEST_JWT_SECRET)
    get_settings.cache_clear()
    login_rate_limiter.reset()
    await dispose_engine()
    try:
        yield phase3_disposable_db
    finally:
        await dispose_engine()
        login_rate_limiter.reset()
        get_settings.cache_clear()


async def _cleanup_entities(
    *,
    user_ids: list[uuid.UUID],
    membership_ids: list[uuid.UUID],
    department_ids: list[uuid.UUID],
    organisation_ids: list[uuid.UUID],
) -> None:
    session_factory = get_session_factory()
    async with session_factory() as db:
        if user_ids:
            await db.execute(delete(UserSession).where(UserSession.user_id.in_(user_ids)))
        if membership_ids:
            await db.execute(
                delete(OrganisationMembership).where(
                    OrganisationMembership.id.in_(membership_ids)
                )
            )
        if department_ids:
            await db.execute(delete(Department).where(Department.id.in_(department_ids)))
        if organisation_ids:
            await db.execute(
                delete(Organisation).where(Organisation.id.in_(organisation_ids))
            )
        if user_ids:
            await db.execute(delete(User).where(User.id.in_(user_ids)))
        await db.commit()


@pytest.mark.anyio
async def test_multi_org_context_and_per_device_session_selection(phase3_env) -> None:
    suffix = uuid.uuid4().hex[:8]
    email = f"p3-multi-{suffix}@example.com"
    now = datetime.now(timezone.utc)
    user_ids: list[uuid.UUID] = []
    membership_ids: list[uuid.UUID] = []
    department_ids: list[uuid.UUID] = []
    organisation_ids: list[uuid.UUID] = []

    session_factory = get_session_factory()
    try:
        async with session_factory() as db:
            adg_org = (
                await db.execute(select(Organisation).where(Organisation.code == "ADG"))
            ).scalar_one()
            adg_dept = (
                await db.execute(
                    select(Department).where(
                        Department.organisation_id == adg_org.id,
                        Department.code == "SALES",
                    )
                )
            ).scalar_one()

            org_b = Organisation(
                code=f"P3B{suffix.upper()}",
                name=f"Phase 3 Studio {suffix}",
                slug=f"p3b-{suffix}",
                is_active=True,
                settings={},
            )
            db.add(org_b)
            await db.flush()
            organisation_ids.append(org_b.id)

            dept_b = Department(
                organisation_id=org_b.id,
                code="ENG",
                name="Engineering",
                is_active=True,
            )
            db.add(dept_b)
            await db.flush()
            department_ids.append(dept_b.id)

            user = User(
                email=email,
                full_name="Multi Org Operator",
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
                department_id=adg_dept.id,
                job_title="Sales Lead",
                status="active",
                joined_at=now,
            )
            m_org_b = OrganisationMembership(
                organisation_id=org_b.id,
                user_id=user.id,
                department_id=dept_b.id,
                job_title="Systems Architect",
                status="active",
                joined_at=now,
            )
            db.add_all([m_adg, m_org_b])
            await db.flush()
            membership_ids.extend([m_adg.id, m_org_b.id])
            await db.commit()

            adg_id = adg_org.id
            org_b_id = org_b.id

        app = create_app()
        transport = ASGITransport(app=app)

        async with (
            AsyncClient(transport=transport, base_url="http://localhost:3000") as device_a,
            AsyncClient(transport=transport, base_url="http://localhost:3000") as device_b,
        ):
            login_a = await device_a.post(
                "/api/v1/auth/login",
                json={"email": email, "password": _TEST_PASSWORD},
                headers={"User-Agent": "Device-A"},
            )
            assert login_a.status_code == 200
            tokens_a = login_a.json()

            login_b = await device_b.post(
                "/api/v1/auth/login",
                json={"email": email, "password": _TEST_PASSWORD},
                headers={"User-Agent": "Device-B"},
            )
            assert login_b.status_code == 200
            tokens_b = login_b.json()

            bearer_a = {"Authorization": f"Bearer {tokens_a['access_token']}"}
            bearer_b = {"Authorization": f"Bearer {tokens_b['access_token']}"}

            # List active memberships shows both organisations with distinct departments & titles
            memberships_resp = await device_a.get("/api/v1/auth/memberships", headers=bearer_a)
            assert memberships_resp.status_code == 200
            memberships_data = memberships_resp.json()
            assert len(memberships_data) == 2
            by_org_id = {item["organisation"]["id"]: item for item in memberships_data}
            assert by_org_id[str(adg_id)]["job_title"] == "Sales Lead"
            assert by_org_id[str(adg_id)]["department"]["code"] == "SALES"
            assert by_org_id[str(org_b_id)]["job_title"] == "Systems Architect"
            assert by_org_id[str(org_b_id)]["department"]["code"] == "ENG"

            # Without selection or X-Organisation-ID, multi-org context requires explicit selection
            no_ctx_resp = await device_a.get("/api/v1/auth/context", headers=bearer_a)
            assert no_ctx_resp.status_code == 400

            # X-Organisation-ID switches context for a single request
            ctx_adg_hdr = await device_a.get(
                "/api/v1/auth/context",
                headers={**bearer_a, "X-Organisation-ID": str(adg_id)},
            )
            assert ctx_adg_hdr.status_code == 200
            assert ctx_adg_hdr.json()["organisation"]["id"] == str(adg_id)

            ctx_b_hdr = await device_a.get(
                "/api/v1/auth/context",
                headers={**bearer_a, "X-Organisation-ID": str(org_b_id)},
            )
            assert ctx_b_hdr.status_code == 200
            assert ctx_b_hdr.json()["organisation"]["id"] == str(org_b_id)

            # Malformed X-Organisation-ID returns 400
            bad_hdr = await device_a.get(
                "/api/v1/auth/context",
                headers={**bearer_a, "X-Organisation-ID": "not-a-uuid"},
            )
            assert bad_hdr.status_code == 400
            blank_hdr = await device_a.get(
                "/api/v1/auth/context",
                headers={**bearer_a, "X-Organisation-ID": "   "},
            )
            assert blank_hdr.status_code == 400

            # Device A selects ADG; Device B selects Org B independently
            sel_a = await device_a.post(
                "/api/v1/auth/select-organisation",
                json={"organisation_id": str(adg_id)},
                headers=bearer_a,
            )
            assert sel_a.status_code == 200
            assert sel_a.json()["organisation"]["id"] == str(adg_id)

            sel_b = await device_b.post(
                "/api/v1/auth/select-organisation",
                json={"organisation_id": str(org_b_id)},
                headers=bearer_b,
            )
            assert sel_b.status_code == 200
            assert sel_b.json()["organisation"]["id"] == str(org_b_id)

            # Without header, each device resolves its own persisted session active_organisation_id
            ctx_a = await device_a.get("/api/v1/auth/context", headers=bearer_a)
            assert ctx_a.status_code == 200
            assert ctx_a.json()["organisation"]["id"] == str(adg_id)

            ctx_b = await device_b.get("/api/v1/auth/context", headers=bearer_b)
            assert ctx_b.status_code == 200
            assert ctx_b.json()["organisation"]["id"] == str(org_b_id)

            # Sessions listing reflects per-session active_organisation_id
            sessions_resp = await device_a.get("/api/v1/auth/sessions", headers=bearer_a)
            assert sessions_resp.status_code == 200
            sessions_by_id = {s["id"]: s for s in sessions_resp.json()}
            assert sessions_by_id[tokens_a["session_id"]]["active_organisation_id"] == str(adg_id)
            assert sessions_by_id[tokens_b["session_id"]]["active_organisation_id"] == str(org_b_id)

            # X-Organisation-ID overrides without mutating persisted active_organisation_id
            override_a = await device_a.get(
                "/api/v1/auth/context",
                headers={**bearer_a, "X-Organisation-ID": str(org_b_id)},
            )
            assert override_a.status_code == 200
            assert override_a.json()["organisation"]["id"] == str(org_b_id)

            ctx_a_after_override = await device_a.get("/api/v1/auth/context", headers=bearer_a)
            assert ctx_a_after_override.status_code == 200
            assert ctx_a_after_override.json()["organisation"]["id"] == str(adg_id)

            # Refreshing Device A preserves active_organisation_id
            csrf_header = get_settings().CSRF_HEADER_NAME
            refresh_a = await device_a.post(
                "/api/v1/auth/refresh",
                json={"refresh_token": tokens_a["refresh_token"]},
                headers={
                    "Origin": "http://localhost:3000",
                    csrf_header: tokens_a["csrf_token"],
                },
            )
            assert refresh_a.status_code == 200
            new_bearer_a = {"Authorization": f"Bearer {refresh_a.json()['access_token']}"}
            ctx_a_after_refresh = await device_a.get("/api/v1/auth/context", headers=new_bearer_a)
            assert ctx_a_after_refresh.status_code == 200
            assert ctx_a_after_refresh.json()["organisation"]["id"] == str(adg_id)

            # Cookie-authenticated POST /select-organisation enforces CSRF
            csrf_fail = await device_a.post(
                "/api/v1/auth/select-organisation",
                json={"organisation_id": str(org_b_id)},
                headers={"Origin": "http://localhost:3000"},
            )
            assert csrf_fail.status_code == 403

            csrf_ok = await device_a.post(
                "/api/v1/auth/select-organisation",
                json={"organisation_id": str(org_b_id)},
                headers={
                    "Origin": "http://localhost:3000",
                    csrf_header: refresh_a.json()["csrf_token"],
                },
            )
            assert csrf_ok.status_code == 200
            assert csrf_ok.json()["organisation"]["id"] == str(org_b_id)
    finally:
        await _cleanup_entities(
            user_ids=user_ids,
            membership_ids=membership_ids,
            department_ids=department_ids,
            organisation_ids=organisation_ids,
        )


@pytest.mark.anyio
async def test_single_membership_fallback_and_foreign_org_isolation(phase3_env) -> None:
    suffix = uuid.uuid4().hex[:8]
    email = f"p3-single-{suffix}@example.com"
    now = datetime.now(timezone.utc)
    user_ids: list[uuid.UUID] = []
    membership_ids: list[uuid.UUID] = []
    organisation_ids: list[uuid.UUID] = []

    session_factory = get_session_factory()
    try:
        async with session_factory() as db:
            adg_org = (
                await db.execute(select(Organisation).where(Organisation.code == "ADG"))
            ).scalar_one()

            foreign_org = Organisation(
                code=f"P3F{suffix.upper()}",
                name=f"Foreign Org {suffix}",
                slug=f"p3f-{suffix}",
                is_active=True,
                settings={},
            )
            db.add(foreign_org)
            await db.flush()
            organisation_ids.append(foreign_org.id)

            user = User(
                email=email,
                full_name="Single Org User",
                password_hash=hash_password(_TEST_PASSWORD),
                auth_provider="local",
                is_verified=True,
                is_active=True,
            )
            db.add(user)
            await db.flush()
            user_ids.append(user.id)

            # Nullable department (department_id=None) must still succeed
            membership = OrganisationMembership(
                organisation_id=adg_org.id,
                user_id=user.id,
                department_id=None,
                job_title="Advisor",
                status="active",
                joined_at=now,
            )
            db.add(membership)
            await db.flush()
            membership_ids.append(membership.id)
            await db.commit()

            adg_id = adg_org.id
            foreign_id = foreign_org.id

        app = create_app()
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://localhost:3000") as client:
            login_resp = await client.post(
                "/api/v1/auth/login",
                json={"email": email, "password": _TEST_PASSWORD},
            )
            assert login_resp.status_code == 200
            bearer = {"Authorization": f"Bearer {login_resp.json()['access_token']}"}

            # Single active membership auto-resolves without header or selection
            ctx_resp = await client.get("/api/v1/auth/context", headers=bearer)
            assert ctx_resp.status_code == 200
            payload = ctx_resp.json()
            assert payload["organisation"]["id"] == str(adg_id)
            assert payload["department"] is None

            # Cross-organisation access attempt is denied
            foreign_ctx = await client.get(
                "/api/v1/auth/context",
                headers={**bearer, "X-Organisation-ID": str(foreign_id)},
            )
            assert foreign_ctx.status_code == 403

            foreign_select = await client.post(
                "/api/v1/auth/select-organisation",
                json={"organisation_id": str(foreign_id)},
                headers=bearer,
            )
            assert foreign_select.status_code == 403
    finally:
        await _cleanup_entities(
            user_ids=user_ids,
            membership_ids=membership_ids,
            department_ids=[],
            organisation_ids=organisation_ids,
        )


@pytest.mark.anyio
async def test_zero_active_memberships_allow_global_auth_but_deny_org_context(phase3_env) -> None:
    suffix = uuid.uuid4().hex[:8]
    email = f"p3-zero-{suffix}@example.com"
    now = datetime.now(timezone.utc)
    user_ids: list[uuid.UUID] = []
    membership_ids: list[uuid.UUID] = []

    session_factory = get_session_factory()
    try:
        async with session_factory() as db:
            adg_org = (
                await db.execute(select(Organisation).where(Organisation.code == "ADG"))
            ).scalar_one()

            user = User(
                email=email,
                full_name="Invited Only User",
                password_hash=hash_password(_TEST_PASSWORD),
                auth_provider="local",
                is_verified=True,
                is_active=True,
            )
            db.add(user)
            await db.flush()
            user_ids.append(user.id)

            invited = OrganisationMembership(
                organisation_id=adg_org.id,
                user_id=user.id,
                status="invited",
                invited_at=now,
            )
            db.add(invited)
            await db.flush()
            membership_ids.append(invited.id)
            await db.commit()
            adg_id = adg_org.id

        app = create_app()
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://localhost:3000") as client:
            login_resp = await client.post(
                "/api/v1/auth/login",
                json={"email": email, "password": _TEST_PASSWORD},
            )
            assert login_resp.status_code == 200
            bearer = {"Authorization": f"Bearer {login_resp.json()['access_token']}"}

            # Global endpoints remain accessible without active memberships
            me_resp = await client.get("/api/v1/auth/me", headers=bearer)
            assert me_resp.status_code == 200

            sessions_resp = await client.get("/api/v1/auth/sessions", headers=bearer)
            assert sessions_resp.status_code == 200
            assert len(sessions_resp.json()) == 1

            memberships_resp = await client.get("/api/v1/auth/memberships", headers=bearer)
            assert memberships_resp.status_code == 200
            assert memberships_resp.json() == []

            # Org-scoped context and selection fail closed
            ctx_no_hdr = await client.get("/api/v1/auth/context", headers=bearer)
            assert ctx_no_hdr.status_code == 403

            ctx_hdr = await client.get(
                "/api/v1/auth/context",
                headers={**bearer, "X-Organisation-ID": str(adg_id)},
            )
            assert ctx_hdr.status_code == 403

            select_resp = await client.post(
                "/api/v1/auth/select-organisation",
                json={"organisation_id": str(adg_id)},
                headers=bearer,
            )
            assert select_resp.status_code == 403

            logout_resp = await client.post("/api/v1/auth/logout", headers=bearer)
            assert logout_resp.status_code == 200
    finally:
        await _cleanup_entities(
            user_ids=user_ids,
            membership_ids=membership_ids,
            department_ids=[],
            organisation_ids=[],
        )


@pytest.mark.anyio
async def test_suspended_revoked_inactive_org_and_inactive_department_rules(phase3_env) -> None:
    suffix = uuid.uuid4().hex[:8]
    email = f"p3-states-{suffix}@example.com"
    now = datetime.now(timezone.utc)
    user_ids: list[uuid.UUID] = []
    membership_ids: list[uuid.UUID] = []
    department_ids: list[uuid.UUID] = []
    organisation_ids: list[uuid.UUID] = []

    session_factory = get_session_factory()
    try:
        async with session_factory() as db:
            adg_org = (
                await db.execute(select(Organisation).where(Organisation.code == "ADG"))
            ).scalar_one()

            org_b = Organisation(
                code=f"P3S{suffix.upper()}",
                name=f"State Test Org {suffix}",
                slug=f"p3s-{suffix}",
                is_active=True,
                settings={},
            )
            org_inactive = Organisation(
                code=f"P3I{suffix.upper()}",
                name=f"Inactive Org {suffix}",
                slug=f"p3i-{suffix}",
                is_active=False,
                settings={},
            )
            db.add_all([org_b, org_inactive])
            await db.flush()
            organisation_ids.extend([org_b.id, org_inactive.id])

            inactive_dept = Department(
                organisation_id=adg_org.id,
                code=f"INACT{suffix.upper()[:4]}",
                name=f"Inactive Dept {suffix}",
                is_active=False,
            )
            db.add(inactive_dept)
            await db.flush()
            department_ids.append(inactive_dept.id)

            user = User(
                email=email,
                full_name="Lifecycle User",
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
                department_id=inactive_dept.id,
                job_title="Legacy Ops",
                status="active",
                joined_at=now,
            )
            m_org_b = OrganisationMembership(
                organisation_id=org_b.id,
                user_id=user.id,
                status="active",
                joined_at=now,
            )
            m_inactive_org = OrganisationMembership(
                organisation_id=org_inactive.id,
                user_id=user.id,
                status="active",
                joined_at=now,
            )
            db.add_all([m_adg, m_org_b, m_inactive_org])
            await db.flush()
            membership_ids.extend([m_adg.id, m_org_b.id, m_inactive_org.id])
            await db.commit()

            adg_id = adg_org.id
            org_b_id = org_b.id
            org_inactive_id = org_inactive.id
            m_org_b_id = m_org_b.id

        app = create_app()
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://localhost:3000") as client:
            login_resp = await client.post(
                "/api/v1/auth/login",
                json={"email": email, "password": _TEST_PASSWORD},
            )
            assert login_resp.status_code == 200
            bearer = {"Authorization": f"Bearer {login_resp.json()['access_token']}"}

            # Inactive department does NOT invalidate active membership
            adg_ctx = await client.get(
                "/api/v1/auth/context",
                headers={**bearer, "X-Organisation-ID": str(adg_id)},
            )
            assert adg_ctx.status_code == 200
            assert adg_ctx.json()["department"]["is_active"] is False

            # Inactive organisation is denied even when membership is active
            inactive_ctx = await client.get(
                "/api/v1/auth/context",
                headers={**bearer, "X-Organisation-ID": str(org_inactive_id)},
            )
            assert inactive_ctx.status_code == 403

            inactive_sel = await client.post(
                "/api/v1/auth/select-organisation",
                json={"organisation_id": str(org_inactive_id)},
                headers=bearer,
            )
            assert inactive_sel.status_code == 403

            # Active orgs listed exclude inactive org
            listed = await client.get("/api/v1/auth/memberships", headers=bearer)
            assert listed.status_code == 200
            listed_org_ids = {item["organisation"]["id"] for item in listed.json()}
            assert listed_org_ids == {str(adg_id), str(org_b_id)}

            # Select Org B on the session, then suspend Org B membership
            sel_b = await client.post(
                "/api/v1/auth/select-organisation",
                json={"organisation_id": str(org_b_id)},
                headers=bearer,
            )
            assert sel_b.status_code == 200

            async with session_factory() as db:
                row = (
                    await db.execute(
                        select(OrganisationMembership).where(
                            OrganisationMembership.id == m_org_b_id
                        )
                    )
                ).scalar_one()
                row.status = "suspended"
                row.suspended_at = datetime.now(timezone.utc)
                await db.commit()

            # Persisted session active_organisation_id now fails closed (403)
            ctx_suspended = await client.get("/api/v1/auth/context", headers=bearer)
            assert ctx_suspended.status_code == 403

            # Explicit header to Org B also fails (403)
            ctx_b_hdr = await client.get(
                "/api/v1/auth/context",
                headers={**bearer, "X-Organisation-ID": str(org_b_id)},
            )
            assert ctx_b_hdr.status_code == 403

            # ADG access remains completely independent and succeeds (200) even with inactive dept
            ctx_adg_still_ok = await client.get(
                "/api/v1/auth/context",
                headers={**bearer, "X-Organisation-ID": str(adg_id)},
            )
            assert ctx_adg_still_ok.status_code == 200
            assert ctx_adg_still_ok.json()["department"]["is_active"] is False

            # Revoke Org B membership -> still denied (403), ADG unaffected
            async with session_factory() as db:
                row = (
                    await db.execute(
                        select(OrganisationMembership).where(
                            OrganisationMembership.id == m_org_b_id
                        )
                    )
                ).scalar_one()
                row.status = "revoked"
                row.revoked_at = datetime.now(timezone.utc)
                await db.commit()

            ctx_revoked = await client.get(
                "/api/v1/auth/context",
                headers={**bearer, "X-Organisation-ID": str(org_b_id)},
            )
            assert ctx_revoked.status_code == 403

            ctx_adg_after_revoke = await client.get(
                "/api/v1/auth/context",
                headers={**bearer, "X-Organisation-ID": str(adg_id)},
            )
            assert ctx_adg_after_revoke.status_code == 200
    finally:
        await _cleanup_entities(
            user_ids=user_ids,
            membership_ids=membership_ids,
            department_ids=department_ids,
            organisation_ids=organisation_ids,
        )
