"""Authentication, refresh-token rotation, reuse detection, and session service."""

from __future__ import annotations

import hmac
import logging
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.security import (
    TokenValidationError,
    create_access_token,
    decode_access_token,
    generate_csrf_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_secret,
    needs_password_rehash,
    parse_refresh_token,
    verify_password,
)
from app.models.session import UserSession
from app.models.user import User
from app.repositories.session import SessionRepository
from app.repositories.user import UserRepository

security_logger = logging.getLogger("app.security")

# Precomputed dummy Argon2id hash to equalise timing when an unknown email is submitted
_DUMMY_ARGON2_HASH: str = hash_password(
    "DummyTimingEqualiser!2026#",
    enforce_policy=False,
)


class AuthenticationError(Exception):
    """Generic authentication failure without disclosing internal account state."""

    def __init__(self, detail: str = "Authentication failed.") -> None:
        super().__init__(detail)
        self.detail = detail


class SessionNotFoundError(Exception):
    """Raised when a target session does not exist for the authenticated user."""

    def __init__(self, detail: str = "Session not found.") -> None:
        super().__init__(detail)
        self.detail = detail


@dataclass(frozen=True, slots=True)
class AuthSessionTokens:
    """Issued session metadata, access JWT, refresh token, and CSRF token."""

    user: User
    session: UserSession
    access_token: str
    access_expires_at: datetime
    refresh_token: str
    refresh_expires_at: datetime
    csrf_token: str


class AuthService:
    """Handles login, row-locked refresh rotation, reuse detection, and logout."""

    @staticmethod
    async def login(
        db: AsyncSession,
        *,
        email: str,
        password: str,
        ip_address: str | None,
        user_agent: str | None,
        settings: Settings | None = None,
    ) -> AuthSessionTokens:
        cfg = settings or get_settings()
        now = datetime.now(timezone.utc)

        user = await UserRepository.get_by_email(db, email)
        stored_hash = user.password_hash if user and user.password_hash else _DUMMY_ARGON2_HASH
        password_ok = verify_password(password, stored_hash)

        if (
            user is None
            or user.password_hash is None
            or not password_ok
            or not user.is_active
            or not user.is_verified
        ):
            reason = (
                "unknown_user"
                if user is None or user.password_hash is None
                else ("invalid_password" if not password_ok else "account_ineligible")
            )
            security_logger.warning(
                "auth.login.failed",
                extra={
                    "event": "auth.login.failed",
                    "reason": reason,
                    "user_id": str(user.id) if user is not None else None,
                },
            )
            raise AuthenticationError("Invalid email or password.")

        upgraded_hash = (
            hash_password(password, enforce_policy=False)
            if needs_password_rehash(user.password_hash)
            else None
        )
        await UserRepository.update_login_metadata(
            db,
            user,
            logged_in_at=now,
            new_password_hash=upgraded_hash,
        )

        session_id = uuid.uuid4()
        token_family_id = uuid.uuid4()
        raw_refresh, secret_part = generate_refresh_token(session_id)
        refresh_hash = hash_refresh_secret(secret_part, settings=cfg)
        refresh_expires_at = now + timedelta(days=cfg.REFRESH_TOKEN_EXPIRE_DAYS)

        user_session = await SessionRepository.create_session(
            db,
            session_id=session_id,
            user_id=user.id,
            token_family_id=token_family_id,
            refresh_token_hash=refresh_hash,
            token_version_snapshot=user.token_version,
            expires_at=refresh_expires_at,
            ip_address=ip_address,
            user_agent=user_agent,
        )

        access_token, access_expires_at = create_access_token(
            subject=user.id,
            session_id=user_session.id,
            token_version=user.token_version,
            settings=cfg,
        )
        csrf_token = generate_csrf_token()
        await db.commit()
        security_logger.info(
            "auth.login.succeeded",
            extra={
                "event": "auth.login.succeeded",
                "user_id": str(user.id),
                "session_id": str(user_session.id),
                "token_family_id": str(token_family_id),
            },
        )

        return AuthSessionTokens(
            user=user,
            session=user_session,
            access_token=access_token,
            access_expires_at=access_expires_at,
            refresh_token=raw_refresh,
            refresh_expires_at=refresh_expires_at,
            csrf_token=csrf_token,
        )

    @staticmethod
    async def refresh(
        db: AsyncSession,
        *,
        raw_refresh_token: str,
        ip_address: str | None,
        user_agent: str | None,
        settings: Settings | None = None,
    ) -> AuthSessionTokens:
        cfg = settings or get_settings()
        now = datetime.now(timezone.utc)

        try:
            session_id, secret_part = parse_refresh_token(raw_refresh_token)
            incoming_hash = hash_refresh_secret(secret_part, settings=cfg)
        except TokenValidationError as exc:
            security_logger.warning(
                "auth.refresh.failed",
                extra={"event": "auth.refresh.failed", "reason": "malformed_token"},
            )
            raise AuthenticationError("Invalid or expired session.") from exc

        # Row-level lock prevents concurrent rotation races
        user_session = await SessionRepository.get_by_id_for_update(db, session_id)
        if user_session is None:
            security_logger.warning(
                "auth.refresh.failed",
                extra={
                    "event": "auth.refresh.failed",
                    "reason": "session_not_found",
                    "session_id": str(session_id),
                },
            )
            raise AuthenticationError("Invalid or expired session.")

        matches_current = hmac.compare_digest(
            incoming_hash,
            user_session.refresh_token_hash,
        )
        matches_rotated = any(
            hmac.compare_digest(incoming_hash, prior_hash)
            for prior_hash in (user_session.rotated_token_hashes or [])
        )

        # Reuse detection: previously valid rotated token replayed, or revoked current token replayed
        if matches_rotated or (matches_current and user_session.revoked_at is not None):
            revoked_count = await SessionRepository.revoke_token_family(
                db,
                token_family_id=user_session.token_family_id,
                reason="refresh_token_reuse_detected",
                now=now,
            )
            await db.commit()
            security_logger.warning(
                "auth.refresh.reuse_detected",
                extra={
                    "event": "auth.refresh.reuse_detected",
                    "user_id": str(user_session.user_id),
                    "session_id": str(user_session.id),
                    "token_family_id": str(user_session.token_family_id),
                    "revoked_sessions": revoked_count,
                },
            )
            raise AuthenticationError("Invalid or expired session.")

        # Unknown / guessed secret: reject without revoking the legitimate active session
        if not matches_current:
            security_logger.warning(
                "auth.refresh.failed",
                extra={
                    "event": "auth.refresh.failed",
                    "reason": "invalid_secret",
                    "session_id": str(user_session.id),
                },
            )
            raise AuthenticationError("Invalid or expired session.")

        if user_session.expires_at <= now:
            await SessionRepository.revoke_session(
                db,
                user_session,
                reason="refresh_token_expired",
                now=now,
            )
            await db.commit()
            security_logger.warning(
                "auth.refresh.failed",
                extra={
                    "event": "auth.refresh.failed",
                    "reason": "session_expired",
                    "user_id": str(user_session.user_id),
                    "session_id": str(user_session.id),
                },
            )
            raise AuthenticationError("Invalid or expired session.")

        user = await UserRepository.get_by_id(db, user_session.user_id)
        if (
            user is None
            or not user.is_active
            or not user.is_verified
            or user.token_version != user_session.token_version_snapshot
        ):
            await SessionRepository.revoke_session(
                db,
                user_session,
                reason="user_or_token_version_invalid",
                now=now,
            )
            await db.commit()
            security_logger.warning(
                "auth.refresh.failed",
                extra={
                    "event": "auth.refresh.failed",
                    "reason": "user_or_token_version_invalid",
                    "user_id": str(user_session.user_id),
                    "session_id": str(user_session.id),
                },
            )
            raise AuthenticationError("Invalid or expired session.")

        new_raw_refresh, new_secret = generate_refresh_token(user_session.id)
        new_hash = hash_refresh_secret(new_secret, settings=cfg)
        new_expires_at = now + timedelta(days=cfg.REFRESH_TOKEN_EXPIRE_DAYS)

        await SessionRepository.rotate_session_token(
            db,
            user_session,
            previous_hash=user_session.refresh_token_hash,
            new_hash=new_hash,
            new_expires_at=new_expires_at,
            now=now,
            ip_address=ip_address,
            user_agent=user_agent,
        )

        access_token, access_expires_at = create_access_token(
            subject=user.id,
            session_id=user_session.id,
            token_version=user.token_version,
            settings=cfg,
        )
        csrf_token = generate_csrf_token()
        await db.commit()
        security_logger.info(
            "auth.refresh.succeeded",
            extra={
                "event": "auth.refresh.succeeded",
                "user_id": str(user.id),
                "session_id": str(user_session.id),
                "token_family_id": str(user_session.token_family_id),
            },
        )

        return AuthSessionTokens(
            user=user,
            session=user_session,
            access_token=access_token,
            access_expires_at=access_expires_at,
            refresh_token=new_raw_refresh,
            refresh_expires_at=new_expires_at,
            csrf_token=csrf_token,
        )

    @staticmethod
    async def validate_access_token(
        db: AsyncSession,
        *,
        token: str,
        settings: Settings | None = None,
    ) -> tuple[User, UserSession]:
        cfg = settings or get_settings()
        now = datetime.now(timezone.utc)

        try:
            claims = decode_access_token(token, settings=cfg)
        except TokenValidationError as exc:
            raise AuthenticationError("Invalid or expired access token.") from exc

        user = await UserRepository.get_by_id(db, claims.sub)
        if (
            user is None
            or not user.is_active
            or not user.is_verified
            or user.token_version != claims.tv
        ):
            raise AuthenticationError("Invalid or expired access token.")

        user_session = await SessionRepository.get_by_id(db, claims.sid)
        if (
            user_session is None
            or user_session.user_id != user.id
            or user_session.revoked_at is not None
            or user_session.expires_at <= now
            or user_session.token_version_snapshot != user.token_version
        ):
            raise AuthenticationError("Invalid or expired access token.")

        return user, user_session

    @staticmethod
    async def logout_session(
        db: AsyncSession,
        *,
        user_id: uuid.UUID,
        session_id: uuid.UUID,
    ) -> None:
        now = datetime.now(timezone.utc)
        user_session = await SessionRepository.get_by_id(db, session_id)
        if user_session is None or user_session.user_id != user_id:
            raise SessionNotFoundError("Session not found.")
        await SessionRepository.revoke_session(
            db,
            user_session,
            reason="user_logout",
            now=now,
        )
        await db.commit()
        security_logger.info(
            "auth.logout.succeeded",
            extra={
                "event": "auth.logout.succeeded",
                "user_id": str(user_id),
                "session_id": str(session_id),
            },
        )

    @staticmethod
    async def logout_all_sessions(
        db: AsyncSession,
        *,
        user_id: uuid.UUID,
    ) -> int:
        now = datetime.now(timezone.utc)
        await UserRepository.increment_token_version(db, user_id)
        revoked_count = await SessionRepository.revoke_all_for_user(
            db,
            user_id=user_id,
            reason="global_logout",
            now=now,
        )
        await db.commit()
        security_logger.info(
            "auth.logout_all.succeeded",
            extra={
                "event": "auth.logout_all.succeeded",
                "user_id": str(user_id),
                "revoked_sessions": revoked_count,
            },
        )
        return revoked_count

    @staticmethod
    async def list_sessions(
        db: AsyncSession,
        *,
        user_id: uuid.UUID,
    ) -> Sequence[UserSession]:
        now = datetime.now(timezone.utc)
        return await SessionRepository.list_active_for_user(
            db,
            user_id=user_id,
            now=now,
        )
