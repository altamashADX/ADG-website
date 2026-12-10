"""Repository for UserSession creation, row-locked rotation, and revocation."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import desc, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.session import UserSession


class SessionRepository:
    """Data-access helper for per-device authentication sessions."""

    @staticmethod
    async def create_session(
        session: AsyncSession,
        *,
        session_id: uuid.UUID,
        user_id: uuid.UUID,
        token_family_id: uuid.UUID,
        refresh_token_hash: str,
        token_version_snapshot: int,
        expires_at: datetime,
        ip_address: str | None,
        user_agent: str | None,
    ) -> UserSession:
        entry = UserSession(
            id=session_id,
            user_id=user_id,
            token_family_id=token_family_id,
            refresh_token_hash=refresh_token_hash,
            rotated_token_hashes=[],
            token_version_snapshot=token_version_snapshot,
            ip_address=ip_address,
            user_agent=user_agent[:512] if user_agent else None,
            expires_at=expires_at,
        )
        session.add(entry)
        await session.flush()
        return entry

    @staticmethod
    async def get_by_id(
        session: AsyncSession,
        session_id: uuid.UUID,
    ) -> UserSession | None:
        stmt = select(UserSession).where(UserSession.id == session_id)
        return (await session.execute(stmt)).scalar_one_or_none()

    @staticmethod
    async def get_by_id_for_update(
        session: AsyncSession,
        session_id: uuid.UUID,
    ) -> UserSession | None:
        stmt = (
            select(UserSession)
            .where(UserSession.id == session_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return (await session.execute(stmt)).scalar_one_or_none()

    @staticmethod
    async def list_active_for_user(
        session: AsyncSession,
        *,
        user_id: uuid.UUID,
        now: datetime,
    ) -> Sequence[UserSession]:
        stmt = (
            select(UserSession)
            .where(
                UserSession.user_id == user_id,
                UserSession.revoked_at.is_(None),
                UserSession.expires_at > now,
            )
            .order_by(desc(UserSession.created_at))
        )
        return (await session.execute(stmt)).scalars().all()

    @staticmethod
    async def rotate_session_token(
        session: AsyncSession,
        user_session: UserSession,
        *,
        previous_hash: str,
        new_hash: str,
        new_expires_at: datetime,
        now: datetime,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> UserSession:
        # Re-assign a fresh list so SQLAlchemy JSONB change tracking persists the update
        history = list(user_session.rotated_token_hashes or [])
        history.append(previous_hash)
        user_session.rotated_token_hashes = history
        user_session.refresh_token_hash = new_hash
        user_session.last_used_at = now
        user_session.expires_at = new_expires_at
        if ip_address is not None:
            user_session.ip_address = ip_address
        if user_agent is not None:
            user_session.user_agent = user_agent[:512]
        await session.flush()
        return user_session

    @staticmethod
    async def revoke_session(
        session: AsyncSession,
        user_session: UserSession,
        *,
        reason: str,
        now: datetime,
    ) -> None:
        if user_session.revoked_at is None:
            user_session.revoked_at = now
            user_session.revocation_reason = reason
            await session.flush()

    @staticmethod
    async def revoke_token_family(
        session: AsyncSession,
        *,
        token_family_id: uuid.UUID,
        reason: str,
        now: datetime,
    ) -> int:
        stmt = (
            update(UserSession)
            .where(
                UserSession.token_family_id == token_family_id,
                UserSession.revoked_at.is_(None),
            )
            .values(revoked_at=now, revocation_reason=reason)
        )
        result = await session.execute(stmt)
        return int(result.rowcount or 0)

    @staticmethod
    async def revoke_all_for_user(
        session: AsyncSession,
        *,
        user_id: uuid.UUID,
        reason: str,
        now: datetime,
    ) -> int:
        stmt = (
            update(UserSession)
            .where(
                UserSession.user_id == user_id,
                UserSession.revoked_at.is_(None),
            )
            .values(revoked_at=now, revocation_reason=reason)
        )
        result = await session.execute(stmt)
        return int(result.rowcount or 0)

    @staticmethod
    async def update_active_organisation(
        session: AsyncSession,
        user_session: UserSession,
        *,
        organisation_id: uuid.UUID | None,
    ) -> None:
        user_session.active_organisation_id = organisation_id
        await session.flush()
