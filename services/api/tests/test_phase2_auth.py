"""Phase 2 integration tests: login, rotation, reuse detection, concurrency, CSRF & rate limit."""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncIterator, Iterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, select

from app.core.config import get_settings
from app.core.rate_limit import login_rate_limiter
from app.core.security import hash_password
from app.db.session import dispose_engine, get_session_factory
from app.main import create_app
from app.models.session import UserSession
from app.models.user import User
from tests.disposable_db import managed_disposable_database

_TEST_JWT_SECRET = "Ph2!TestJwtSecretKey_MustBeAtLeast32CharsLong_2026"
_TEST_PASSWORD = "Phase2!StrongUserPass#2026"


@pytest.fixture(scope="module")
def phase2_disposable_db() -> Iterator[str]:
    """Provide an isolated disposable PostgreSQL test database for Phase 2."""
    with managed_disposable_database("phase2", seed=False) as test_db_url:
        yield test_db_url


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
async def phase2_env(
    phase2_disposable_db: str,
    monkeypatch: pytest.MonkeyPatch,
) -> AsyncIterator[str]:
    """Bind Phase 2 runtime configuration strictly to its disposable DB."""
    monkeypatch.setenv("DATABASE_URL", phase2_disposable_db)
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("JWT_SECRET_KEY", _TEST_JWT_SECRET)
    monkeypatch.setenv("LOGIN_RATE_LIMIT_MAX_ATTEMPTS", "5")
    monkeypatch.setenv("LOGIN_RATE_LIMIT_WINDOW_SECONDS", "60")
    monkeypatch.setenv("CORS_ORIGINS", '["http://localhost:3000"]')
    get_settings.cache_clear()
    login_rate_limiter.reset()
    await dispose_engine()
    try:
        yield phase2_disposable_db
    finally:
        await dispose_engine()
        login_rate_limiter.reset()
        get_settings.cache_clear()


@pytest.fixture
async def auth_client(phase2_env: str) -> AsyncIterator[AsyncClient]:
    """Provide an isolated FastAPI test client backed by the Phase 2 disposable DB."""
    test_app = create_app()
    transport = ASGITransport(app=test_app)
    async with AsyncClient(transport=transport, base_url="http://localhost:3000") as client:
        yield client


@pytest.fixture
async def disposable_user(phase2_env: str) -> AsyncIterator[User]:
    """Create a temporary verified User inside the disposable DB and clean up afterwards."""
    email = f"phase2-{uuid.uuid4().hex[:12]}@example.com"
    user_id: uuid.UUID | None = None
    session_factory = get_session_factory()

    async with session_factory() as db:
        async with db.begin():
            user = User(
                email=email,
                full_name="Phase 2 Test User",
                password_hash=hash_password(_TEST_PASSWORD),
                is_verified=True,
                is_active=True,
            )
            db.add(user)
            await db.flush()
            user_id = user.id

    try:
        async with session_factory() as db:
            loaded = (
                await db.execute(select(User).where(User.id == user_id))
            ).scalar_one()
            yield loaded
    finally:
        if user_id is not None:
            async with session_factory() as db:
                async with db.begin():
                    await db.execute(
                        delete(UserSession).where(UserSession.user_id == user_id)
                    )
                    await db.execute(delete(User).where(User.id == user_id))


@pytest.mark.anyio
async def test_login_generic_failures_and_success_headers(
    auth_client: AsyncClient,
    disposable_user: User,
) -> None:
    # Unknown email
    r_unknown = await auth_client.post(
        "/api/v1/auth/login",
        json={"email": "nonexistent@example.com", "password": _TEST_PASSWORD},
    )
    assert r_unknown.status_code == 401
    assert r_unknown.json()["detail"] == "Invalid email or password."

    # Wrong password
    r_wrong = await auth_client.post(
        "/api/v1/auth/login",
        json={"email": disposable_user.email, "password": "WrongPassword!999"},
    )
    assert r_wrong.status_code == 401
    assert r_wrong.json()["detail"] == "Invalid email or password."

    # Valid login
    r_ok = await auth_client.post(
        "/api/v1/auth/login",
        json={"email": disposable_user.email, "password": _TEST_PASSWORD},
        headers={"User-Agent": "ADX-Test-Agent/1.0"},
    )
    assert r_ok.status_code == 200
    body = r_ok.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["csrf_token"]
    assert r_ok.headers["X-Content-Type-Options"] == "nosniff"
    assert r_ok.headers["X-Frame-Options"] == "DENY"
    assert r_ok.headers["Cache-Control"] == "no-store"

    # Stored refresh token must be hashed, never plaintext
    session_factory = get_session_factory()
    async with session_factory() as db:
        sess = (
            await db.execute(
                select(UserSession).where(UserSession.id == uuid.UUID(body["session_id"]))
            )
        ).scalar_one()
        assert sess.refresh_token_hash != body["refresh_token"]
        assert len(sess.refresh_token_hash) == 64


@pytest.mark.anyio
async def test_inactive_and_unverified_users_rejected_generically(
    auth_client: AsyncClient,
    disposable_user: User,
) -> None:
    session_factory = get_session_factory()

    # Unverified
    async with session_factory() as db:
        async with db.begin():
            u = (
                await db.execute(select(User).where(User.id == disposable_user.id))
            ).scalar_one()
            u.is_verified = False

    r_unverified = await auth_client.post(
        "/api/v1/auth/login",
        json={"email": disposable_user.email, "password": _TEST_PASSWORD},
    )
    assert r_unverified.status_code == 401
    assert r_unverified.json()["detail"] == "Invalid email or password."

    # Verified but inactive
    async with session_factory() as db:
        async with db.begin():
            u = (
                await db.execute(select(User).where(User.id == disposable_user.id))
            ).scalar_one()
            u.is_verified = True
            u.is_active = False

    r_inactive = await auth_client.post(
        "/api/v1/auth/login",
        json={"email": disposable_user.email, "password": _TEST_PASSWORD},
    )
    assert r_inactive.status_code == 401
    assert r_inactive.json()["detail"] == "Invalid email or password."


@pytest.mark.anyio
async def test_per_device_and_global_logout_invalidate_access_tokens(
    auth_client: AsyncClient,
    disposable_user: User,
) -> None:
    r1 = await auth_client.post(
        "/api/v1/auth/login",
        json={"email": disposable_user.email, "password": _TEST_PASSWORD},
        headers={"User-Agent": "Device-A"},
    )
    r2 = await auth_client.post(
        "/api/v1/auth/login",
        json={"email": disposable_user.email, "password": _TEST_PASSWORD},
        headers={"User-Agent": "Device-B"},
    )
    assert r1.status_code == 200 and r2.status_code == 200
    d1, d2 = r1.json(), r2.json()

    # Clear cookies on shared client so Bearer tests are pure Bearer
    auth_client.cookies.clear()

    # Both devices can access /me and list 2 active sessions
    me1 = await auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {d1['access_token']}"},
    )
    assert me1.status_code == 200
    assert me1.json()["email"] == disposable_user.email

    sess_list = await auth_client.get(
        "/api/v1/auth/sessions",
        headers={"Authorization": f"Bearer {d1['access_token']}"},
    )
    assert sess_list.status_code == 200
    assert len(sess_list.json()) == 2

    # Revoke Device-B from Device-A
    del_resp = await auth_client.delete(
        f"/api/v1/auth/sessions/{d2['session_id']}",
        headers={"Authorization": f"Bearer {d1['access_token']}"},
    )
    assert del_resp.status_code == 200

    # Device-B access token is immediately rejected, Device-A still valid
    assert (
        await auth_client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {d2['access_token']}"},
        )
    ).status_code == 401
    assert (
        await auth_client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {d1['access_token']}"},
        )
    ).status_code == 200

    # Login a third device and perform global logout
    r3 = await auth_client.post(
        "/api/v1/auth/login",
        json={"email": disposable_user.email, "password": _TEST_PASSWORD},
        headers={"User-Agent": "Device-C"},
    )
    d3 = r3.json()
    auth_client.cookies.clear()

    logout_all = await auth_client.post(
        "/api/v1/auth/logout-all",
        headers={"Authorization": f"Bearer {d1['access_token']}"},
    )
    assert logout_all.status_code == 200
    assert logout_all.json()["revoked_sessions"] == 2

    # Both Device-A and Device-C access tokens immediately fail
    assert (
        await auth_client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {d1['access_token']}"},
        )
    ).status_code == 401
    assert (
        await auth_client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {d3['access_token']}"},
        )
    ).status_code == 401


@pytest.mark.anyio
async def test_refresh_rotation_reuse_detection_and_unknown_guess(
    auth_client: AsyncClient,
    disposable_user: User,
) -> None:
    login_resp = await auth_client.post(
        "/api/v1/auth/login",
        json={"email": disposable_user.email, "password": _TEST_PASSWORD},
    )
    assert login_resp.status_code == 200
    t1 = login_resp.json()
    auth_client.cookies.clear()

    # Rotate 1 -> 2
    r2 = await auth_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": t1["refresh_token"]},
    )
    assert r2.status_code == 200
    t2 = r2.json()
    assert t2["refresh_token"] != t1["refresh_token"]
    auth_client.cookies.clear()

    # Arbitrary guessed/invalid secret must NOT revoke active t2 session
    r_guess = await auth_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": f"{t2['session_id']}.arbitrary-guessed-secret-value"},
    )
    assert r_guess.status_code == 401

    # t2 still rotates cleanly to t3!
    r3 = await auth_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": t2["refresh_token"]},
    )
    assert r3.status_code == 200
    t3 = r3.json()
    auth_client.cookies.clear()

    # Replaying previously valid rotated token t1 triggers reuse detection and revokes family!
    r_reuse = await auth_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": t1["refresh_token"]},
    )
    assert r_reuse.status_code == 401

    # Active t3 refresh and access token are now revoked!
    assert (
        await auth_client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": t3["refresh_token"]},
        )
    ).status_code == 401
    assert (
        await auth_client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {t3['access_token']}"},
        )
    ).status_code == 401


@pytest.mark.anyio
async def test_concurrent_refresh_attempts_locked_safely(
    auth_client: AsyncClient,
    disposable_user: User,
) -> None:
    login_resp = await auth_client.post(
        "/api/v1/auth/login",
        json={"email": disposable_user.email, "password": _TEST_PASSWORD},
    )
    t1 = login_resp.json()
    auth_client.cookies.clear()

    async def call_refresh() -> int:
        test_app = create_app()
        async with AsyncClient(
            transport=ASGITransport(app=test_app),
            base_url="http://localhost:3000",
        ) as c:
            resp = await c.post(
                "/api/v1/auth/refresh",
                json={"refresh_token": t1["refresh_token"]},
            )
            return resp.status_code

    statuses = await asyncio.gather(call_refresh(), call_refresh())
    assert sorted(statuses) == [200, 401]


@pytest.mark.anyio
async def test_cookie_auth_and_csrf_enforcement(
    auth_client: AsyncClient,
    disposable_user: User,
) -> None:
    r_login = await auth_client.post(
        "/api/v1/auth/login",
        json={"email": disposable_user.email, "password": _TEST_PASSWORD},
    )
    assert r_login.status_code == 200
    csrf_token = r_login.json()["csrf_token"]

    # Cookie-authenticated GET /me works without Authorization header
    r_me = await auth_client.get("/api/v1/auth/me")
    assert r_me.status_code == 200

    # Cookie-authenticated POST /logout without X-CSRF-Token fails 403
    r_no_csrf = await auth_client.post("/api/v1/auth/logout")
    assert r_no_csrf.status_code == 403
    assert r_no_csrf.json()["detail"] == "CSRF validation failed."

    # Cookie-authenticated POST /logout with disallowed Origin fails 403
    r_bad_origin = await auth_client.post(
        "/api/v1/auth/logout",
        headers={"X-CSRF-Token": csrf_token, "Origin": "https://evil.example"},
    )
    assert r_bad_origin.status_code == 403

    # Cookie-authenticated POST /logout with valid CSRF + allowed Origin succeeds
    r_ok_logout = await auth_client.post(
        "/api/v1/auth/logout",
        headers={"X-CSRF-Token": csrf_token, "Origin": "http://localhost:3000"},
    )
    assert r_ok_logout.status_code == 200


@pytest.mark.anyio
async def test_login_rate_limiting(
    auth_client: AsyncClient,
    disposable_user: User,
) -> None:
    for _ in range(5):
        r = await auth_client.post(
            "/api/v1/auth/login",
            json={"email": disposable_user.email, "password": "WrongPassword!999"},
        )
        assert r.status_code == 401

    r_limited = await auth_client.post(
        "/api/v1/auth/login",
        json={"email": disposable_user.email, "password": _TEST_PASSWORD},
    )
    assert r_limited.status_code == 429
    assert "Retry-After" in r_limited.headers
