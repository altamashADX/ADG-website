"""Repository for global User identity lookup and credential lifecycle updates."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


class UserRepository:
    """Data-access helper for global User entities."""

    @staticmethod
    async def get_by_id(
        session: AsyncSession,
        user_id: uuid.UUID,
    ) -> User | None:
        stmt = select(User).where(User.id == user_id)
        return (await session.execute(stmt)).scalar_one_or_none()

    @staticmethod
    async def get_by_id_for_update(
        session: AsyncSession,
        user_id: uuid.UUID,
    ) -> User | None:
        stmt = (
            select(User)
            .where(User.id == user_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return (await session.execute(stmt)).scalar_one_or_none()

    @staticmethod
    async def get_by_email(
        session: AsyncSession,
        email: str,
    ) -> User | None:
        normalized = email.strip().lower()
        stmt = select(User).where(User.email == normalized)
        return (await session.execute(stmt)).scalar_one_or_none()

    @staticmethod
    async def update_login_metadata(
        session: AsyncSession,
        user: User,
        *,
        logged_in_at: datetime,
        new_password_hash: str | None = None,
    ) -> None:
        user.last_login_at = logged_in_at
        if new_password_hash is not None:
            user.password_hash = new_password_hash
        await session.flush()

    @staticmethod
    async def increment_token_version(
        session: AsyncSession,
        user_id: uuid.UUID,
    ) -> int:
        stmt = (
            update(User)
            .where(User.id == user_id)
            .values(token_version=User.token_version + 1)
            .returning(User.token_version)
        )
        return (await session.execute(stmt)).scalar_one()
