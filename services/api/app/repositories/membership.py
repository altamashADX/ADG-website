"""Repository for organisation membership and context resolution."""

from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from app.models.organisation import Organisation
from app.models.rbac import UserRole
from app.models.user import OrganisationMembership


class MembershipRepository:
    """Data-access helper for organisation memberships and tenant context."""

    @staticmethod
    async def list_active_for_user(
        session: AsyncSession,
        *,
        user_id: uuid.UUID,
    ) -> Sequence[OrganisationMembership]:
        """List active memberships in active organisations for a global user.

        Does not filter out inactive departments; inactive departments remain
        represented on the membership record without invalidating access.
        """
        stmt = (
            select(OrganisationMembership)
            .join(
                Organisation,
                Organisation.id == OrganisationMembership.organisation_id,
            )
            .options(
                joinedload(OrganisationMembership.organisation),
                joinedload(OrganisationMembership.department),
            )
            .where(
                OrganisationMembership.user_id == user_id,
                OrganisationMembership.status == "active",
                Organisation.is_active.is_(True),
            )
            .order_by(Organisation.name.asc())
        )
        return (await session.execute(stmt)).scalars().unique().all()

    @staticmethod
    async def get_for_user_and_organisation(
        session: AsyncSession,
        *,
        user_id: uuid.UUID,
        organisation_id: uuid.UUID,
    ) -> OrganisationMembership | None:
        """Load a user's membership in a specific organisation regardless of status."""
        stmt = (
            select(OrganisationMembership)
            .options(
                joinedload(OrganisationMembership.organisation),
                joinedload(OrganisationMembership.department),
            )
            .where(
                OrganisationMembership.user_id == user_id,
                OrganisationMembership.organisation_id == organisation_id,
            )
        )
        return (await session.execute(stmt)).scalar_one_or_none()

    @staticmethod
    async def list_for_organisation(
        session: AsyncSession,
        *,
        organisation_id: uuid.UUID,
    ) -> Sequence[OrganisationMembership]:
        """List all memberships for an organisation with user, department, and role assignments."""
        stmt = (
            select(OrganisationMembership)
            .options(
                joinedload(OrganisationMembership.user),
                joinedload(OrganisationMembership.department),
                selectinload(OrganisationMembership.role_assignments).joinedload(
                    UserRole.role
                ),
            )
            .where(OrganisationMembership.organisation_id == organisation_id)
            .order_by(
                OrganisationMembership.created_at.asc(),
                OrganisationMembership.id.asc(),
            )
        )
        return (await session.execute(stmt)).scalars().unique().all()

    @staticmethod
    async def get_for_organisation_by_id(
        session: AsyncSession,
        *,
        organisation_id: uuid.UUID,
        membership_id: uuid.UUID,
    ) -> OrganisationMembership | None:
        """Load one tenant-scoped membership with fresh DB state and eager relationships."""
        stmt = (
            select(OrganisationMembership)
            .options(
                joinedload(OrganisationMembership.user),
                joinedload(OrganisationMembership.department),
                selectinload(OrganisationMembership.role_assignments).joinedload(
                    UserRole.role
                ),
            )
            .where(
                OrganisationMembership.organisation_id == organisation_id,
                OrganisationMembership.id == membership_id,
            )
            .execution_options(populate_existing=True)
        )
        return (await session.execute(stmt)).scalar_one_or_none()
