"""Phase 8.2 Step 2 tests: pluggable bounded rate limiter, refresh throttling & telemetry."""

from __future__ import annotations

import asyncio
import logging
import uuid
from collections.abc import AsyncIterator, Iterator, Sequence

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.core.config import get_settings
from app.core.logging import StructuredJsonFormatter
from app.core.rate_limit import (
    InMemorySlidingWindowBackend,
    RateLimiterBackend,
    SlidingWindowRateLimiter,
    login_rate_limiter,
    refresh_rate_limiter,
)
from app.core.security import hash_password
from app.db.session import dispose_engine, get_session_factory
from app.main import create_app
from app.models.session import UserSession
from app.models.user import User
from app.repositories.session import SessionRepository
from tests.disposable_db import managed_disposable_database

_TEST_JWT_SECRET = "phase8-2-step2-jwt-secret-key-at-least-32-chars"
_TEST_PASSWORD = "Phase82S2!StrongPassword#2026"


@pytest.fixture(scope="module")
def phase82_step2_disposable_db() -> Iterator[str]:
    with managed_disposable_database("phase82_s2", seed=False) as test_db_url:
        yield test_db_url


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
async def step2_env(
    phase82_step2_disposable_db: str,
    monkeypatch: pytest.MonkeyPatch,
) -> AsyncIterator[str]:
    monkeypatch.setenv("DATABASE_URL", phase82_step2_disposable_db)
    monkeypatch.setenv("JWT_SECRET_KEY", _TEST_JWT_SECRET)
    monkeypatch.setenv("LOGIN_RATE_LIMIT_MAX_ATTEMPTS", "5")
    monkeypatch.setenv("LOGIN_RATE_LIMIT_WINDOW_SECONDS", "60")
    monkeypatch.setenv("REFRESH_RATE_LIMIT_MAX_ATTEMPTS", "4")
    monkeypatch.setenv("REFRESH_RATE_LIMIT_WINDOW_SECONDS", "60")
    get_settings.cache_clear()
    login_rate_limiter.reset()
    refresh_rate_limiter.reset()
    await dispose_engine()
    try:
        yield phase82_step2_disposable_db
    finally:
        await dispose_engine()
        login_rate_limiter.reset()
        refresh_rate_limiter.reset()
        get_settings.cache_clear()


class _FakeExternalBackend:
    """Test double verifying pluggable RateLimiterBackend protocol compatibility."""

    def __init__(self) -> None:
        self.calls: list[tuple[tuple[str, ...], int, int]] = []

    async def check_and_record(
        self,
        keys: Sequence[str],
        *,
        max_attempts: int,
        window_seconds: int,
    ) -> tuple[bool, int]:
        self.calls.append((tuple(keys), max_attempts, window_seconds))
        return False, 42

    def reset(self) -> None:
        self.calls.clear()


@pytest.mark.anyio
async def test_pluggable_backend_bounded_memory_expiry_and_concurrency() -> None:
    fake_backend = _FakeExternalBackend()
    assert isinstance(fake_backend, RateLimiterBackend)
    custom_limiter = SlidingWindowRateLimiter(backend=fake_backend)
    allowed_custom, retry_custom = await custom_limiter.check_and_record(
        ["custom:k"],
        max_attempts=3,
        window_seconds=30,
    )
    assert (allowed_custom, retry_custom) == (False, 42)
    assert fake_backend.calls == [(("custom:k",), 3, 30)]
    custom_limiter.reset()
    assert fake_backend.calls == []

    # Bounded memory + deterministic expired-key cleanup
    now = 1000.0
    backend = InMemorySlidingWindowBackend(max_keys=5, clock=lambda: now)
    assert isinstance(backend, RateLimiterBackend)
    limiter = SlidingWindowRateLimiter(backend=backend)

    for i in range(25):
        allowed, _ = await limiter.check_and_record(
            [f"ip:{i}"],
            max_attempts=3,
            window_seconds=10,
        )
        assert allowed is True
        assert backend.key_count() <= 5

    # Advancing clock past window expires all keys on prune_expired()
    now = 1015.0
    pruned = backend.prune_expired()
    assert pruned == 5
    assert backend.key_count() == 0

    # Concurrent calls within one process never bypass limit
    results = await asyncio.gather(
        *[
            limiter.check_and_record(
                ["conc:ip:1.2.3.4"],
                max_attempts=3,
                window_seconds=60,
            )
            for _ in range(8)
        ]
    )
    allowed_flags = [ok for ok, _ in results]
    retry_values = [ra for ok, ra in results if not ok]
    assert allowed_flags.count(True) == 3
    assert allowed_flags.count(False) == 5
    assert all(1 <= ra <= 60 for ra in retry_values)


@pytest.mark.anyio
async def test_refresh_ip_session_and_malformed_throttling_before_row_lock(
    step2_env: str,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    suffix = uuid.uuid4().hex[:8]
    email = f"p82-s2-{suffix}@example.com"
    session_factory = get_session_factory()

    async with session_factory() as db:
        user = User(
            email=email,
            full_name="Step2 Rate Limit User",
            password_hash=hash_password(_TEST_PASSWORD),
            is_active=True,
            is_verified=True,
        )
        db.add(user)
        await db.commit()

    app = create_app()
    orig_get_for_update = SessionRepository.get_by_id_for_update
    lock_calls: list[uuid.UUID] = []

    async def _counting_get_for_update(db_session, session_id: uuid.UUID):
        lock_calls.append(session_id)
        return await orig_get_for_update(db_session, session_id)

    monkeypatch.setattr(
        SessionRepository,
        "get_by_id_for_update",
        _counting_get_for_update,
    )

    with caplog.at_level(logging.INFO, logger="app"):
        async with AsyncClient(
            transport=ASGITransport(app=app, client=("198.51.100.10", 50001)),
            base_url="http://localhost:3000",
        ) as client:
            r_login = await client.post(
                "/api/v1/auth/login",
                json={"email": email, "password": _TEST_PASSWORD},
            )
            assert r_login.status_code == 200
            tokens = r_login.json()
            sid = tokens["session_id"]
            valid_refresh = tokens["refresh_token"]
            secret_part = valid_refresh.split(".", 1)[1]
            client.cookies.clear()

            # 1. Valid rotation #1 works cleanly
            r_rot1 = await client.post(
                "/api/v1/auth/refresh",
                json={"refresh_token": valid_refresh},
            )
            assert r_rot1.status_code == 200
            rotated_refresh = r_rot1.json()["refresh_token"]
            client.cookies.clear()

            # 2. Invalid secret attempts targeting sid (uses 3 more slots -> total 4 for IP & sid)
            guessed_token = f"{sid}.wrong-secret-guess-1234567890"
            for _ in range(3):
                r_bad = await client.post(
                    "/api/v1/auth/refresh",
                    json={"refresh_token": guessed_token},
                )
                assert r_bad.status_code == 401

            locks_before_429 = len(lock_calls)
            assert locks_before_429 == 4

            # 5th attempt from same IP -> 429 BEFORE acquiring row lock
            r_429_ip = await client.post(
                "/api/v1/auth/refresh",
                json={"refresh_token": guessed_token},
            )
            assert r_429_ip.status_code == 429
            retry_after = int(r_429_ip.headers["Retry-After"])
            assert 1 <= retry_after <= 60
            assert len(lock_calls) == locks_before_429

        # 3. Distributed IP attack targeting same session_id also hits session-ID throttling!
        async with AsyncClient(
            transport=ASGITransport(app=app, client=("198.51.100.99", 50002)),
            base_url="http://localhost:3000",
        ) as other_ip_client:
            r_429_sid = await other_ip_client.post(
                "/api/v1/auth/refresh",
                json={"refresh_token": f"{sid}.another-guessed-secret-abcdef"},
            )
            assert r_429_sid.status_code == 429
            assert 1 <= int(r_429_sid.headers["Retry-After"]) <= 60
            assert len(lock_calls) == locks_before_429

        # 4. Malformed refresh floods from a fresh IP hit IP throttling -> 429 cleanly
        malformed_payload = "malformed-not-even-a-uuid-refresh-token"
        async with AsyncClient(
            transport=ASGITransport(app=app, client=("203.0.113.55", 50003)),
            base_url="http://localhost:3000",
        ) as malformed_client:
            for _ in range(4):
                assert (
                    await malformed_client.post(
                        "/api/v1/auth/refresh",
                        json={"refresh_token": malformed_payload},
                    )
                ).status_code == 401
            r_429_malformed = await malformed_client.post(
                "/api/v1/auth/refresh",
                json={"refresh_token": malformed_payload},
            )
            assert r_429_malformed.status_code == 429
            assert 1 <= int(r_429_malformed.headers["Retry-After"]) <= 60
            assert len(lock_calls) == locks_before_429

        # 5. Reset limiter cleanly: legitimate rotated token was NOT revoked by guesses/429s!
        refresh_rate_limiter.reset()
        async with AsyncClient(
            transport=ASGITransport(app=app, client=("198.51.100.10", 50004)),
            base_url="http://localhost:3000",
        ) as clean_client:
            r_rot2 = await clean_client.post(
                "/api/v1/auth/refresh",
                json={"refresh_token": rotated_refresh},
            )
            assert r_rot2.status_code == 200
            clean_client.cookies.clear()

            # Replaying previously valid token `valid_refresh` still triggers family reuse revocation!
            r_reuse = await clean_client.post(
                "/api/v1/auth/refresh",
                json={"refresh_token": valid_refresh},
            )
            assert r_reuse.status_code == 401

    # Confirm DB session family is revoked after reuse
    async with session_factory() as db:
        sess_row = (
            await db.execute(select(UserSession).where(UserSession.id == uuid.UUID(sid)))
        ).scalar_one()
        assert sess_row.revoked_at is not None
        assert sess_row.revocation_reason == "refresh_token_reuse_detected"

    # Confirm telemetry logs recorded safely with zero leaked credentials/secrets/tokens
    events = {rec.message for rec in caplog.records}
    assert "auth.login.succeeded" in events
    assert "auth.refresh.succeeded" in events
    assert "auth.refresh.rate_limited" in events
    assert "auth.refresh.reuse_detected" in events

    serialized = "\n".join(
        StructuredJsonFormatter().format(rec) for rec in caplog.records
    )
    assert email not in serialized
    assert _TEST_PASSWORD not in serialized
    assert secret_part not in serialized
    assert "wrong-secret-guess" not in serialized
    assert malformed_payload not in serialized


@pytest.mark.anyio
async def test_login_throttling_and_telemetry_never_log_credentials(
    step2_env: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    suffix = uuid.uuid4().hex[:8]
    email = f"p82-login-{suffix}@example.com"
    wrong_pw = "Attempted!WrongPassword#999"
    session_factory = get_session_factory()

    async with session_factory() as db:
        db.add(
            User(
                email=email,
                full_name="Step2 Login Throttle User",
                password_hash=hash_password(_TEST_PASSWORD),
                is_active=True,
                is_verified=True,
            )
        )
        await db.commit()

    app = create_app()
    with caplog.at_level(logging.INFO, logger="app"):
        async with AsyncClient(
            transport=ASGITransport(app=app, client=("198.51.100.77", 50010)),
            base_url="http://localhost:3000",
        ) as client:
            for _ in range(5):
                r_fail = await client.post(
                    "/api/v1/auth/login",
                    json={"email": email, "password": wrong_pw},
                )
                assert r_fail.status_code == 401
            r_limited = await client.post(
                "/api/v1/auth/login",
                json={"email": email, "password": _TEST_PASSWORD},
            )
            assert r_limited.status_code == 429
            assert 1 <= int(r_limited.headers["Retry-After"]) <= 60

    events = [rec.message for rec in caplog.records]
    assert events.count("auth.login.failed") == 5
    assert events.count("auth.login.rate_limited") == 1
    serialized = "\n".join(
        StructuredJsonFormatter().format(rec) for rec in caplog.records
    )
    assert email not in serialized
    assert wrong_pw not in serialized
    assert _TEST_PASSWORD not in serialized


@pytest.mark.anyio
async def test_refresh_missing_token_cookie_mode_oversized_cookie_and_lru_eviction(
    step2_env: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.services import auth as auth_service_module

    # 1. LRU eviction retains recently active bucket while evicting stale inactive keys
    now = 2000.0
    lru_backend = InMemorySlidingWindowBackend(max_keys=2, clock=lambda: now)
    lru_limiter = SlidingWindowRateLimiter(backend=lru_backend)
    assert (await lru_limiter.check_and_record(["hot"], max_attempts=5, window_seconds=60))[0]
    now = 2001.0
    assert (await lru_limiter.check_and_record(["cold"], max_attempts=5, window_seconds=60))[0]
    now = 2002.0
    # Touch "hot" again so "cold" becomes LRU
    assert (await lru_limiter.check_and_record(["hot"], max_attempts=5, window_seconds=60))[0]
    now = 2003.0
    # Inserting "new_k" with max_keys=2 must evict "cold", retaining "hot"
    assert (await lru_limiter.check_and_record(["new_k"], max_attempts=5, window_seconds=60))[0]
    assert lru_backend.key_count() == 2
    # "hot" still remembers its 2 prior attempts -> 3 more fill max_attempts=5, then 6th trips!
    for _ in range(3):
        assert (await lru_limiter.check_and_record(["hot"], max_attempts=5, window_seconds=60))[0]
    assert (await lru_limiter.check_and_record(["hot"], max_attempts=5, window_seconds=60)) == (
        False,
        57,
    )

    # Setup real user in disposable DB for HTTP refresh tests
    suffix = uuid.uuid4().hex[:8]
    email = f"p82-cookie-{suffix}@example.com"
    session_factory = get_session_factory()
    async with session_factory() as db:
        db.add(
            User(
                email=email,
                full_name="Step2 Cookie Guard User",
                password_hash=hash_password(_TEST_PASSWORD),
                is_active=True,
                is_verified=True,
            )
        )
        await db.commit()

    app = create_app()

    # 2. Missing-token POST /refresh triggers 429 before AuthService.refresh
    async with AsyncClient(
        transport=ASGITransport(app=app, client=("198.51.100.120", 50020)),
        base_url="http://localhost:3000",
    ) as missing_client:
        for _ in range(4):
            r_miss = await missing_client.post("/api/v1/auth/refresh", json={})
            assert r_miss.status_code == 401
        r_miss_429 = await missing_client.post("/api/v1/auth/refresh", json={})
        assert r_miss_429.status_code == 429
        assert "Retry-After" in r_miss_429.headers

    # 3. Oversized refresh cookie (> 512 chars) is rejected before parsing/HMAC hashing
    hash_calls: list[str] = []
    orig_hash = auth_service_module.hash_refresh_secret

    def _spy_hash(secret_part: str, **kwargs):
        hash_calls.append(secret_part)
        return orig_hash(secret_part, **kwargs)

    monkeypatch.setattr(auth_service_module, "hash_refresh_secret", _spy_hash)

    settings = get_settings()
    async with AsyncClient(
        transport=ASGITransport(app=app, client=("198.51.100.121", 50021)),
        base_url="http://localhost:3000",
    ) as cookie_client:
        r_login = await cookie_client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": _TEST_PASSWORD},
        )
        assert r_login.status_code == 200
        csrf_token = r_login.json()["csrf_token"]
        sid = r_login.json()["session_id"]
        hash_calls.clear()

        oversized_cookie = f"{sid}." + ("X" * 600)
        cookie_client.cookies.set(settings.REFRESH_COOKIE_NAME, oversized_cookie)
        r_over = await cookie_client.post(
            "/api/v1/auth/refresh",
            headers={"X-CSRF-Token": csrf_token, "Origin": "http://localhost:3000"},
        )
        assert r_over.status_code == 401
        assert hash_calls == []

        # Restore legitimate cookie refresh & verify cookie-mode hitting 429 cleanly
        cookie_client.cookies.set(
            settings.REFRESH_COOKIE_NAME,
            r_login.json()["refresh_token"],
        )
        r_cookie_ok = await cookie_client.post(
            "/api/v1/auth/refresh",
            headers={"X-CSRF-Token": csrf_token, "Origin": "http://localhost:3000"},
        )
        assert r_cookie_ok.status_code == 200
        csrf_token = r_cookie_ok.json()["csrf_token"]
        # 2 more requests with stale cookies saturate REFRESH_RATE_LIMIT_MAX_ATTEMPTS=4, then 5th -> 429
        cookie_client.cookies.set(
            settings.REFRESH_COOKIE_NAME,
            r_login.json()["refresh_token"],
        )
        for _ in range(2):
            assert (
                await cookie_client.post(
                    "/api/v1/auth/refresh",
                    headers={"X-CSRF-Token": csrf_token, "Origin": "http://localhost:3000"},
                )
            ).status_code == 401
        r_cookie_429 = await cookie_client.post(
            "/api/v1/auth/refresh",
            headers={"X-CSRF-Token": csrf_token, "Origin": "http://localhost:3000"},
        )
        assert r_cookie_429.status_code == 429
        assert 1 <= int(r_cookie_429.headers["Retry-After"]) <= 60
