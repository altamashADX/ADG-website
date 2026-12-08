"""Focused Phase 1 tests: configuration invariants, Argon2id, JWT, and HMAC helpers."""

from __future__ import annotations

import uuid
from datetime import timedelta

import jwt
import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.core.security import (
    PasswordPolicyError,
    TokenValidationError,
    create_access_token,
    decode_access_token,
    generate_csrf_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_secret,
    needs_password_rehash,
    parse_refresh_token,
    validate_password_policy,
    verify_password,
    verify_refresh_secret,
)
from app.main import app


def _dev_settings(
    *,
    jwt_secret: str = "k9L!mN2pQrStUvWxYz0123456789AbCdEfGhIjKlMnOpQrStUv",
    refresh_secret: str | None = None,
) -> Settings:
    return Settings(
        _env_file=None,
        ENVIRONMENT="development",
        JWT_SECRET_KEY=jwt_secret,
        REFRESH_TOKEN_HMAC_SECRET=refresh_secret,
        CORS_ORIGINS=["http://localhost:3000"],
    )


def test_argon2id_hash_and_verify() -> None:
    raw = "Strong!ADXverse#2026"
    digest = hash_password(raw)
    assert digest.startswith("$argon2id$")
    assert verify_password(raw, digest) is True
    assert verify_password("Wrong!Password#2026", digest) is False
    assert verify_password(raw, None) is False
    assert verify_password("", digest) is False
    assert verify_password(raw, "not-a-valid-argon2-hash") is False
    assert needs_password_rehash(digest) is False
    assert needs_password_rehash("corrupt") is True


def test_password_policy_enforcement() -> None:
    validate_password_policy("Valid!Passphrase99", min_length=12)

    with pytest.raises(PasswordPolicyError):
        validate_password_policy("Short!1", min_length=12)

    with pytest.raises(PasswordPolicyError):
        validate_password_policy("lowercaseonly1234!", min_length=12)

    with pytest.raises(PasswordPolicyError):
        validate_password_policy("NoDigitsHere!Abc", min_length=12)

    with pytest.raises(PasswordPolicyError):
        validate_password_policy(" LeadingSpace123!A", min_length=12)


def test_access_jwt_roundtrip_and_tamper_rejection() -> None:
    settings = _dev_settings()
    user_id = uuid.uuid4()
    session_id = uuid.uuid4()

    token, expires_at = create_access_token(
        subject=user_id,
        session_id=session_id,
        token_version=3,
        settings=settings,
    )
    assert expires_at is not None

    claims = decode_access_token(token, settings=settings)
    assert claims.sub == user_id
    assert claims.sid == session_id
    assert claims.tv == 3
    assert claims.iss == settings.JWT_ISSUER

    # Wrong signing secret must fail
    other_settings = _dev_settings(
        jwt_secret="z9Y!xW8vUtSrQpOnMlKjIhGfEdCbA9876543210ZyXwVuTsRq"
    )
    with pytest.raises(TokenValidationError):
        decode_access_token(token, settings=other_settings)

    # Expired token must fail
    expired_token, _ = create_access_token(
        subject=user_id,
        session_id=session_id,
        token_version=1,
        expires_delta=timedelta(seconds=-5),
        settings=settings,
    )
    with pytest.raises(TokenValidationError):
        decode_access_token(expired_token, settings=settings)

    # Unsigned alg=none token must fail
    unsigned = jwt.encode(
        {
            "sub": str(user_id),
            "sid": str(session_id),
            "tv": 1,
            "type": "access",
            "iss": settings.JWT_ISSUER,
            "iat": 1700000000,
            "nbf": 1700000000,
            "exp": 9999999999,
            "jti": str(uuid.uuid4()),
        },
        key="",
        algorithm="none",
    )
    with pytest.raises(TokenValidationError):
        decode_access_token(unsigned, settings=settings)


def test_missing_jwt_secret_fails_explicitly() -> None:
    settings = Settings(_env_file=None, ENVIRONMENT="development", JWT_SECRET_KEY=None)
    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY"):
        create_access_token(
            subject=uuid.uuid4(),
            session_id=uuid.uuid4(),
            token_version=1,
            settings=settings,
        )


def test_refresh_token_generation_parsing_and_hmac() -> None:
    settings = _dev_settings()
    session_id = uuid.uuid4()

    raw_token, secret_part = generate_refresh_token(session_id)
    parsed_sid, parsed_secret = parse_refresh_token(raw_token)
    assert parsed_sid == session_id
    assert parsed_secret == secret_part

    digest = hash_refresh_secret(secret_part, settings=settings)
    assert len(digest) == 64
    assert verify_refresh_secret(secret_part, digest, settings=settings) is True
    assert verify_refresh_secret("wrong-secret", digest, settings=settings) is False

    # Dedicated REFRESH_TOKEN_HMAC_SECRET produces distinct domain hash
    separate_settings = _dev_settings(
        refresh_secret="a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8s9T0u1V2w3X4"
    )
    separate_digest = hash_refresh_secret(secret_part, settings=separate_settings)
    assert separate_digest != digest

    with pytest.raises(TokenValidationError):
        parse_refresh_token("invalid-without-dot")

    with pytest.raises(TokenValidationError):
        parse_refresh_token("not-a-uuid.abcdefghijklmnop")


def test_csrf_token_uniqueness() -> None:
    t1 = generate_csrf_token()
    t2 = generate_csrf_token()
    assert len(t1) >= 32
    assert t1 != t2


def test_settings_production_and_cors_guards() -> None:
    # Wildcard CORS rejected
    with pytest.raises(ValidationError, match="Wildcard"):
        Settings(_env_file=None, CORS_ORIGINS=["*"])

    # SameSite=none without Secure=True rejected
    with pytest.raises(ValidationError, match="COOKIE_SECURE"):
        Settings(_env_file=None, COOKIE_SAMESITE="none", COOKIE_SECURE=False)

    # Production requires strong JWT_SECRET_KEY, COOKIE_SECURE=True, https CORS, DEBUG=False
    with pytest.raises(ValidationError, match="JWT_SECRET_KEY"):
        Settings(
            _env_file=None,
            ENVIRONMENT="production",
            JWT_SECRET_KEY="replace-with-placeholder-secret-value-123456",
            COOKIE_SECURE=True,
            CORS_ORIGINS=["https://os.adxverse.com"],
        )

    with pytest.raises(ValidationError, match="COOKIE_SECURE"):
        Settings(
            _env_file=None,
            ENVIRONMENT="production",
            JWT_SECRET_KEY="k9L!mN2pQrStUvWxYz0123456789AbCdEfGhIjKlMnOpQrStUv",
            COOKIE_SECURE=False,
            CORS_ORIGINS=["https://os.adxverse.com"],
        )

    with pytest.raises(ValidationError, match="https://"):
        Settings(
            _env_file=None,
            ENVIRONMENT="production",
            JWT_SECRET_KEY="k9L!mN2pQrStUvWxYz0123456789AbCdEfGhIjKlMnOpQrStUv",
            COOKIE_SECURE=True,
            CORS_ORIGINS=["http://os.adxverse.com"],
        )

    valid_prod = Settings(
        _env_file=None,
        ENVIRONMENT="production",
        DEBUG=False,
        JWT_SECRET_KEY="k9L!mN2pQrStUvWxYz0123456789AbCdEfGhIjKlMnOpQrStUv",
        COOKIE_SECURE=True,
        COOKIE_SAMESITE="lax",
        CORS_ORIGINS=["https://os.adxverse.com"],
    )
    assert valid_prod.ENVIRONMENT == "production"


def test_fastapi_app_health_route_preserved() -> None:
    assert "/api/v1/health" in app.openapi()["paths"]
