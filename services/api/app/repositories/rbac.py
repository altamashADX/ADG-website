"""Repository for live, organisation-scoped RBAC role and permission resolution."""

from __future__ import annotations

import uuid

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.rbac import Permission, Role, RolePermission, UserRole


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
