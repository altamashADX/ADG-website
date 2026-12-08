"""Cryptographic password hashing, JWT, HMAC refresh-token, and CSRF utilities."""

from __future__ import annotations

import hashlib
import hmac
import secrets
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from jwt import InvalidTokenError

from app.core.config import Settings, get_settings

# OWASP-aligned Argon2id parameters (64 MiB memory, 3 iterations, 4 lanes)
_PASSWORD_HASHER = PasswordHasher(
    time_cost=3,
    memory_cost=65536,
    parallelism=4,
    hash_len=32,
    salt_len=16,
    type=Type.ID,
)

_REFRESH_KEY_CONTEXT = b"adx-os:refresh-token-hmac-v1"


class PasswordPolicyError(ValueError):
    """Raised when a password fails minimum complexity requirements."""


class TokenValidationError(ValueError):
    """Raised when an access or refresh token is invalid, expired, or malformed."""


@dataclass(frozen=True, slots=True)
class AccessTokenPayload:
    """Validated claims extracted from an ADX OS access JWT."""

    sub: uuid.UUID
    sid: uuid.UUID
    tv: int
    jti: uuid.UUID
    iss: str
    iat: datetime
    exp: datetime


def _require_jwt_secret(settings: Settings) -> str:
    if not settings.JWT_SECRET_KEY:
        raise RuntimeError(
            "JWT_SECRET_KEY is not configured. Set a strong secret before issuing or verifying tokens."
        )
    return settings.JWT_SECRET_KEY


def _derive_refresh_hmac_key(settings: Settings) -> bytes:
    if settings.REFRESH_TOKEN_HMAC_SECRET:
        return settings.REFRESH_TOKEN_HMAC_SECRET.encode("utf-8")
    jwt_secret = _require_jwt_secret(settings)
    return hmac.new(
        jwt_secret.encode("utf-8"),
        _REFRESH_KEY_CONTEXT,
        hashlib.sha256,
    ).digest()


def validate_password_policy(
    password: str,
    *,
    min_length: int | None = None,
) -> None:
    """Enforce baseline password complexity rules."""
    resolved_min = (
        min_length if min_length is not None else get_settings().PASSWORD_MIN_LENGTH
    )
    if not isinstance(password, str) or len(password) < resolved_min:
        raise PasswordPolicyError(
            f"Password must be at least {resolved_min} characters long."
        )
    if password.strip() != password:
        raise PasswordPolicyError(
            "Password must not start or end with whitespace."
        )
    has_upper = any(ch.isupper() for ch in password)
    has_lower = any(ch.islower() for ch in password)
    has_digit = any(ch.isdigit() for ch in password)
    has_symbol = any(not ch.isalnum() for ch in password)
    if not (has_upper and has_lower and has_digit and has_symbol):
        raise PasswordPolicyError(
            "Password must include uppercase, lowercase, numeric, and special characters."
        )


def hash_password(password: str, *, enforce_policy: bool = True) -> str:
    """Hash a plaintext password using Argon2id."""
    if enforce_policy:
        validate_password_policy(password)
    elif not password:
        raise PasswordPolicyError("Password must not be empty.")
    return _PASSWORD_HASHER.hash(password)


def verify_password(plain_password: str, password_hash: str | None) -> bool:
    """Verify a plaintext password against a stored Argon2id hash safely."""
    if not plain_password or not password_hash:
        return False
    try:
        return bool(_PASSWORD_HASHER.verify(password_hash, plain_password))
    except (VerifyMismatchError, InvalidHashError, VerificationError):
        return False


def needs_password_rehash(password_hash: str) -> bool:
    """Return True if a stored hash should be re-hashed with updated Argon2id params."""
    try:
        return _PASSWORD_HASHER.check_needs_rehash(password_hash)
    except InvalidHashError:
        return True


def create_access_token(
    *,
    subject: uuid.UUID | str,
    session_id: uuid.UUID | str,
    token_version: int,
    expires_delta: timedelta | None = None,
    settings: Settings | None = None,
) -> tuple[str, datetime]:
    """Sign a short-lived JWT access token carrying user, session, and version claims."""
    cfg = settings or get_settings()
    secret = _require_jwt_secret(cfg)

    now = datetime.now(timezone.utc)
    delta = (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=cfg.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    expires_at = now + delta

    payload: dict[str, Any] = {
        "sub": str(subject),
        "sid": str(session_id),
        "tv": int(token_version),
        "type": "access",
        "iss": cfg.JWT_ISSUER,
        "iat": now,
        "nbf": now,
        "exp": expires_at,
        "jti": str(uuid.uuid4()),
    }
    token = jwt.encode(payload, secret, algorithm=cfg.JWT_ALGORITHM)
    return token, expires_at


def decode_access_token(
    token: str,
    *,
    settings: Settings | None = None,
) -> AccessTokenPayload:
    """Validate signature, issuer, lifetime, and claims of an access JWT."""
    if not token or not isinstance(token, str):
        raise TokenValidationError("Access token is missing.")

    cfg = settings or get_settings()
    secret = _require_jwt_secret(cfg)

    try:
        raw_claims = jwt.decode(
            token,
            secret,
            algorithms=[cfg.JWT_ALGORITHM],
            issuer=cfg.JWT_ISSUER,
            options={
                "require": ["sub", "sid", "tv", "type", "iss", "iat", "nbf", "exp", "jti"],
                "verify_signature": True,
                "verify_exp": True,
                "verify_nbf": True,
                "verify_iat": True,
                "verify_iss": True,
            },
        )
    except InvalidTokenError as exc:
        raise TokenValidationError("Invalid or expired access token.") from exc

    if raw_claims.get("type") != "access":
        raise TokenValidationError("Invalid token type.")

    try:
        sub_uuid = uuid.UUID(str(raw_claims["sub"]))
        sid_uuid = uuid.UUID(str(raw_claims["sid"]))
        jti_uuid = uuid.UUID(str(raw_claims["jti"]))
        tv_int = int(raw_claims["tv"])
        if tv_int < 1:
            raise ValueError("token_version must be >= 1")
        iat_dt = datetime.fromtimestamp(int(raw_claims["iat"]), tz=timezone.utc)
        exp_dt = datetime.fromtimestamp(int(raw_claims["exp"]), tz=timezone.utc)
    except (KeyError, TypeError, ValueError) as exc:
        raise TokenValidationError("Malformed access token claims.") from exc

    return AccessTokenPayload(
        sub=sub_uuid,
        sid=sid_uuid,
        tv=tv_int,
        jti=jti_uuid,
        iss=str(raw_claims["iss"]),
        iat=iat_dt,
        exp=exp_dt,
    )


def generate_refresh_token(session_id: uuid.UUID) -> tuple[str, str]:
    """Generate an opaque composite refresh token (`<session_id>.<secret>`)."""
    secret_part = secrets.token_urlsafe(48)
    return f"{session_id}.{secret_part}", secret_part


def parse_refresh_token(raw_token: str) -> tuple[uuid.UUID, str]:
    """Parse `<session_id>.<secret>` into a validated UUID and secret component."""
    if not raw_token or "." not in raw_token:
        raise TokenValidationError("Malformed refresh token.")
    session_str, secret_part = raw_token.split(".", 1)
    if not secret_part or len(secret_part) < 16:
        raise TokenValidationError("Malformed refresh token secret.")
    try:
        session_id = uuid.UUID(session_str)
    except ValueError as exc:
        raise TokenValidationError("Invalid refresh token session identifier.") from exc
    return session_id, secret_part


def hash_refresh_secret(
    secret_part: str,
    *,
    settings: Settings | None = None,
) -> str:
    """Compute keyed HMAC-SHA256 hex digest of a refresh token secret."""
    if not secret_part:
        raise TokenValidationError("Refresh token secret must not be empty.")
    cfg = settings or get_settings()
    key = _derive_refresh_hmac_key(cfg)
    return hmac.new(key, secret_part.encode("utf-8"), hashlib.sha256).hexdigest()


def verify_refresh_secret(
    secret_part: str,
    expected_hash: str,
    *,
    settings: Settings | None = None,
) -> bool:
    """Constant-time verification of a refresh token secret against stored HMAC hash."""
    if not secret_part or not expected_hash:
        return False
    computed = hash_refresh_secret(secret_part, settings=settings)
    return hmac.compare_digest(computed, expected_hash)


def generate_csrf_token() -> str:
    """Generate a high-entropy double-submit CSRF token."""
    return secrets.token_urlsafe(32)
