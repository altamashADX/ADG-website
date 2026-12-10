"""Repository for live, organisation-scoped RBAC role and permission resolution."""

from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import and_, delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from app.models.organisation import Organisation
from app.models.rbac import Permission, Role, RolePermission, UserRole
from app.models.session import UserSession
from app.models.user import OrganisationMembership, User


class RbacRepository:
    """Queries live RBAC role assignments and permissions scoped by membership and tenant."""

    @staticmethod
    async def get_effective_roles_and_permissions(
        session: AsyncSession,
        *,
        organisation_id: uuid.UUID,
        membership_id: uuid.UUID,
    ) -> tuple[tuple[str, ...], frozenset[str]]:
        """Resolve active role codes and aggregated permission codes from PostgreSQL.

        Always executes live against database state; no caching is performed.
        Inactive roles (Role.is_active == False) are excluded.
        """
        stmt = (
            select(Role.code, Permission.code)
            .select_from(UserRole)
            .join(
                Role,
                and_(
                    Role.organisation_id == UserRole.organisation_id,
                    Role.id == UserRole.role_id,
                ),
            )
            .outerjoin(
                RolePermission,
                and_(
                    RolePermission.organisation_id == Role.organisation_id,
                    RolePermission.role_id == Role.id,
                ),
            )
            .outerjoin(
                Permission,
                Permission.id == RolePermission.permission_id,
            )
            .where(
                UserRole.organisation_id == organisation_id,
                UserRole.membership_id == membership_id,
                Role.organisation_id == organisation_id,
                Role.is_active.is_(True),
            )
            .order_by(Role.code.asc(), Permission.code.asc())
        )
        rows = (await session.execute(stmt)).all()

        role_codes: set[str] = set()
        permission_codes: set[str] = set()
        for role_code, permission_code in rows:
            role_codes.add(role_code)
            if permission_code is not None:
                permission_codes.add(permission_code)

        return tuple(sorted(role_codes)), frozenset(permission_codes)

    @staticmethod
    async def lock_organisation_for_update(
        session: AsyncSession,
        *,
        organisation_id: uuid.UUID,
    ) -> Organisation | None:
        stmt = (
            select(Organisation)
            .where(Organisation.id == organisation_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return (await session.execute(stmt)).scalar_one_or_none()

    @staticmethod
    async def reload_actor_records(
        session: AsyncSession,
        *,
        organisation_id: uuid.UUID,
        user_id: uuid.UUID,
        session_id: uuid.UUID,
        membership_id: uuid.UUID,
    ) -> tuple[User | None, UserSession | None, OrganisationMembership | None]:
        user_stmt = (
            select(User)
            .where(User.id == user_id)
            .execution_options(populate_existing=True)
        )
        session_stmt = (
            select(UserSession)
            .where(UserSession.id == session_id)
            .execution_options(populate_existing=True)
        )
        membership_stmt = (
            select(OrganisationMembership)
            .where(
                OrganisationMembership.organisation_id == organisation_id,
                OrganisationMembership.id == membership_id,
            )
            .execution_options(populate_existing=True)
        )
        user = (await session.execute(user_stmt)).scalar_one_or_none()
        user_session = (await session.execute(session_stmt)).scalar_one_or_none()
        membership = (await session.execute(membership_stmt)).scalar_one_or_none()
        return user, user_session, membership

    @staticmethod
    async def list_all_permissions(session: AsyncSession) -> Sequence[Permission]:
        stmt = select(Permission).order_by(
            Permission.module.asc(),
            Permission.resource.asc(),
            Permission.action.asc(),
        )
        return (await session.execute(stmt)).scalars().all()

    @staticmethod
    async def get_permissions_by_codes(
        session: AsyncSession,
        *,
        codes: Sequence[str],
    ) -> list[Permission]:
        if not codes:
            return []
        stmt = (
            select(Permission)
            .where(Permission.code.in_(codes))
            .order_by(Permission.code.asc())
        )
        return list((await session.execute(stmt)).scalars().all())

    @staticmethod
    async def list_roles_with_permissions(
        session: AsyncSession,
        *,
        organisation_id: uuid.UUID,
    ) -> list[tuple[Role, list[str]]]:
        stmt = (
            select(Role)
            .options(
                selectinload(Role.role_permissions).joinedload(RolePermission.permission)
            )
            .where(Role.organisation_id == organisation_id)
            .order_by(Role.is_system.desc(), Role.code.asc())
        )
        roles = (await session.execute(stmt)).scalars().unique().all()
        result: list[tuple[Role, list[str]]] = []
        for role in roles:
            codes = sorted(
                rp.permission.code
                for rp in role.role_permissions
                if rp.permission is not None
            )
            result.append((role, codes))
        return result

    @staticmethod
    async def get_role_by_id(
        session: AsyncSession,
        *,
        organisation_id: uuid.UUID,
        role_id: uuid.UUID,
    ) -> Role | None:
        stmt = (
            select(Role)
            .where(
                Role.organisation_id == organisation_id,
                Role.id == role_id,
            )
            .execution_options(populate_existing=True)
        )
        return (await session.execute(stmt)).scalar_one_or_none()

    @staticmethod
    async def get_role_permission_rows(
        session: AsyncSession,
        *,
        organisation_id: uuid.UUID,
        role_id: uuid.UUID,
    ) -> list[tuple[RolePermission, Permission]]:
        stmt = (
            select(RolePermission, Permission)
            .join(Permission, Permission.id == RolePermission.permission_id)
            .where(
                RolePermission.organisation_id == organisation_id,
                RolePermission.role_id == role_id,
            )
            .order_by(Permission.code.asc())
        )
        return list((await session.execute(stmt)).all())

    @staticmethod
    async def get_role_permission_codes(
        session: AsyncSession,
        *,
        organisation_id: uuid.UUID,
        role_id: uuid.UUID,
    ) -> frozenset[str]:
        stmt = (
            select(Permission.code)
            .join(RolePermission, RolePermission.permission_id == Permission.id)
            .where(
                RolePermission.organisation_id == organisation_id,
                RolePermission.role_id == role_id,
            )
        )
        return frozenset((await session.execute(stmt)).scalars().all())

    @staticmethod
    async def create_role(
        session: AsyncSession,
        *,
        organisation_id: uuid.UUID,
        code: str,
        name: str,
        description: str | None,
    ) -> Role:
        role = Role(
            organisation_id=organisation_id,
            code=code,
            name=name,
            description=description,
            is_system=False,
            is_active=True,
        )
        session.add(role)
        await session.flush()
        return role

    @staticmethod
    async def sync_role_permissions(
        session: AsyncSession,
        *,
        organisation_id: uuid.UUID,
        role_id: uuid.UUID,
        target_permissions: Sequence[Permission],
    ) -> tuple[list[str], list[str]]:
        existing_rows = await RbacRepository.get_role_permission_rows(
            session,
            organisation_id=organisation_id,
            role_id=role_id,
        )
        existing_by_perm_id: dict[uuid.UUID, tuple[RolePermission, Permission]] = {
            perm.id: (rp, perm) for rp, perm in existing_rows
        }
        target_by_perm_id: dict[uuid.UUID, Permission] = {
            perm.id: perm for perm in target_permissions
        }

        to_remove_ids = [
            rp.id
            for perm_id, (rp, _) in existing_by_perm_id.items()
            if perm_id not in target_by_perm_id
        ]
        removed_codes = sorted(
            perm.code
            for perm_id, (_, perm) in existing_by_perm_id.items()
            if perm_id not in target_by_perm_id
        )
        added_perms = [
            perm
            for perm_id, perm in target_by_perm_id.items()
            if perm_id not in existing_by_perm_id
        ]
        added_codes = sorted(perm.code for perm in added_perms)

        if to_remove_ids:
            await session.execute(
                delete(RolePermission).where(
                    RolePermission.organisation_id == organisation_id,
                    RolePermission.role_id == role_id,
                    RolePermission.id.in_(to_remove_ids),
                )
            )
        for perm in added_perms:
            session.add(
                RolePermission(
                    organisation_id=organisation_id,
                    role_id=role_id,
                    permission_id=perm.id,
                )
            )
        await session.flush()
        return added_codes, removed_codes

    @staticmethod
    async def get_user_role(
        session: AsyncSession,
        *,
        organisation_id: uuid.UUID,
        membership_id: uuid.UUID,
        role_id: uuid.UUID,
    ) -> UserRole | None:
        stmt = (
            select(UserRole)
            .where(
                UserRole.organisation_id == organisation_id,
                UserRole.membership_id == membership_id,
                UserRole.role_id == role_id,
            )
            .execution_options(populate_existing=True)
        )
        return (await session.execute(stmt)).scalar_one_or_none()

    @staticmethod
    async def create_user_role(
        session: AsyncSession,
        *,
        organisation_id: uuid.UUID,
        membership_id: uuid.UUID,
        role_id: uuid.UUID,
        assigned_by_membership_id: uuid.UUID,
    ) -> UserRole:
        assignment = UserRole(
            organisation_id=organisation_id,
            membership_id=membership_id,
            role_id=role_id,
            assigned_by_membership_id=assigned_by_membership_id,
        )
        session.add(assignment)
        await session.flush()
        return assignment

    @staticmethod
    async def delete_user_role(
        session: AsyncSession,
        *,
        organisation_id: uuid.UUID,
        user_role_id: uuid.UUID,
    ) -> None:
        await session.execute(
            delete(UserRole).where(
                UserRole.organisation_id == organisation_id,
                UserRole.id == user_role_id,
            )
        )
        await session.flush()

    @staticmethod
    async def count_active_governance_holders(
        session: AsyncSession,
        *,
        organisation_id: uuid.UUID,
        required_codes: tuple[str, str],
    ) -> int:
        holders_subq = (
            select(OrganisationMembership.id)
            .select_from(OrganisationMembership)
            .join(User, User.id == OrganisationMembership.user_id)
            .join(
                UserRole,
                and_(
                    UserRole.organisation_id == OrganisationMembership.organisation_id,
                    UserRole.membership_id == OrganisationMembership.id,
                ),
            )
            .join(
                Role,
                and_(
                    Role.organisation_id == UserRole.organisation_id,
                    Role.id == UserRole.role_id,
                ),
            )
            .join(
                RolePermission,
                and_(
                    RolePermission.organisation_id == Role.organisation_id,
                    RolePermission.role_id == Role.id,
                ),
            )
            .join(Permission, Permission.id == RolePermission.permission_id)
            .where(
                OrganisationMembership.organisation_id == organisation_id,
                OrganisationMembership.status == "active",
                User.is_active.is_(True),
                User.is_verified.is_(True),
                Role.organisation_id == organisation_id,
                Role.is_active.is_(True),
                Permission.code.in_(required_codes),
            )
            .group_by(OrganisationMembership.id)
            .having(func.count(func.distinct(Permission.code)) == len(required_codes))
            .subquery()
        )
        count_stmt = select(func.count()).select_from(holders_subq)
        return int((await session.execute(count_stmt)).scalar_one() or 0)
