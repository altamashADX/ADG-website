"""Organisation membership resolution and CurrentPrincipal context service."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.organisation import Department, Organisation
from app.models.session import UserSession
from app.models.user import OrganisationMembership, User
from app.repositories.membership import MembershipRepository
from app.repositories.session import SessionRepository


class InvalidOrganisationHeaderError(Exception):
    """Raised when X-Organisation-ID is not a valid UUID."""

    def __init__(self, detail: str = "Invalid X-Organisation-ID header.") -> None:
        super().__init__(detail)
        self.detail = detail


class OrganisationSelectionRequiredError(Exception):
    """Raised when a multi-org user must explicitly select an organisation."""

    def __init__(
        self,
        detail: str = "Organisation selection required. Provide X-Organisation-ID or select an organisation.",
    ) -> None:
        super().__init__(detail)
        self.detail = detail


class MembershipAccessDeniedError(Exception):
    """Raised when membership is absent, non-active, or organisation is inactive."""

    def __init__(self, detail: str = "Organisation access denied.") -> None:
        super().__init__(detail)
        self.detail = detail


@dataclass(frozen=True, slots=True)
class CurrentPrincipal:
    """Verified, immutable tenant-scoped principal for authenticated requests."""

    user: User
    session: UserSession
    organisation: Organisation
    membership: OrganisationMembership
    department: Department | None


class MembershipService:
    """Resolves active organisation memberships and per-session organisation selection."""

    @staticmethod
    async def list_active_memberships(
        db: AsyncSession,
        *,
        user_id: uuid.UUID,
    ) -> Sequence[OrganisationMembership]:
        return await MembershipRepository.list_active_for_user(db, user_id=user_id)

    @staticmethod
    async def _validate_membership_access(
        db: AsyncSession,
        *,
        user: User,
        session: UserSession,
        organisation_id: uuid.UUID,
    ) -> CurrentPrincipal:
        membership = await MembershipRepository.get_for_user_and_organisation(
            db,
            user_id=user.id,
            organisation_id=organisation_id,
        )
        if membership is None or membership.status != "active":
            raise MembershipAccessDeniedError("Organisation access denied.")

        organisation = membership.organisation
        if organisation is None or not organisation.is_active:
            raise MembershipAccessDeniedError("Organisation access denied.")

        # Inactive departments do NOT invalidate an active membership
        return CurrentPrincipal(
            user=user,
            session=session,
            organisation=organisation,
            membership=membership,
            department=membership.department,
        )

    @staticmethod
    async def resolve_principal(
        db: AsyncSession,
        *,
        user: User,
        session: UserSession,
        header_organisation_id: str | None,
    ) -> CurrentPrincipal:
        if header_organisation_id is not None:
            raw_header = header_organisation_id.strip()
            if not raw_header:
                raise InvalidOrganisationHeaderError("Invalid X-Organisation-ID header.")
            try:
                requested_org_id = uuid.UUID(raw_header)
            except ValueError as exc:
                raise InvalidOrganisationHeaderError(
                    "Invalid X-Organisation-ID header."
                ) from exc

            return await MembershipService._validate_membership_access(
                db,
                user=user,
                session=session,
                organisation_id=requested_org_id,
            )

        if session.active_organisation_id is not None:
            return await MembershipService._validate_membership_access(
                db,
                user=user,
                session=session,
                organisation_id=session.active_organisation_id,
            )

        active_memberships = await MembershipRepository.list_active_for_user(
            db,
            user_id=user.id,
        )
        if not active_memberships:
            raise MembershipAccessDeniedError("No active organisation membership.")
        if len(active_memberships) > 1:
            raise OrganisationSelectionRequiredError(
                "Organisation selection required. Provide X-Organisation-ID or select an organisation."
            )

        only_membership = active_memberships[0]
        return CurrentPrincipal(
            user=user,
            session=session,
            organisation=only_membership.organisation,
            membership=only_membership,
            department=only_membership.department,
        )

    @staticmethod
    async def select_organisation(
        db: AsyncSession,
        *,
        user: User,
        session: UserSession,
        organisation_id: uuid.UUID,
    ) -> CurrentPrincipal:
        principal = await MembershipService._validate_membership_access(
            db,
            user=user,
            session=session,
            organisation_id=organisation_id,
        )
        await SessionRepository.update_active_organisation(
            db,
            session,
            organisation_id=principal.organisation.id,
        )
        await db.commit()
        return principal
