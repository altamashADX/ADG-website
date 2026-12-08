"""Organisation-scoped RBAC roles, global permissions, and assignment models."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import CreatedAtMixin, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.organisation import Organisation
    from app.models.user import OrganisationMembership


class Role(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Organisation-scoped RBAC role (system baseline or custom)."""

    __tablename__ = "roles"
    __table_args__ = (
        UniqueConstraint("organisation_id", "id", name="uq_roles_organisation_id_id"),
        UniqueConstraint(
            "organisation_id",
            "code",
            name="uq_roles_organisation_id_code",
        ),
        UniqueConstraint(
            "organisation_id",
            "name",
            name="uq_roles_organisation_id_name",
        ),
        CheckConstraint("code = upper(code)", name="code_upper"),
        Index("ix_roles_organisation_id", "organisation_id"),
    )

    organisation_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_system: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )

    organisation: Mapped[Organisation] = relationship(back_populates="roles")
    role_permissions: Mapped[list[RolePermission]] = relationship(
        back_populates="role",
        foreign_keys="[RolePermission.organisation_id, RolePermission.role_id]",
        passive_deletes=True,
    )
    user_roles: Mapped[list[UserRole]] = relationship(
        back_populates="role",
        foreign_keys="[UserRole.organisation_id, UserRole.role_id]",
        overlaps="role_assignments",
        passive_deletes=True,
    )


class Permission(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Centrally defined global capability key."""

    __tablename__ = "permissions"
    __table_args__ = (
        UniqueConstraint("code", name="uq_permissions_code"),
        UniqueConstraint(
            "module",
            "resource",
            "action",
            name="uq_permissions_module_resource_action",
        ),
        CheckConstraint("code = lower(code)", name="code_lower"),
        Index("ix_permissions_module", "module"),
    )

    code: Mapped[str] = mapped_column(String(120), nullable=False)
    module: Mapped[str] = mapped_column(String(64), nullable=False)
    resource: Mapped[str] = mapped_column(String(64), nullable=False)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    role_permissions: Mapped[list[RolePermission]] = relationship(
        back_populates="permission",
        passive_deletes=True,
    )


class UserRole(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Assigns an organisation role to an organisation membership."""

    __tablename__ = "user_roles"
    __table_args__ = (
        UniqueConstraint(
            "organisation_id",
            "membership_id",
            "role_id",
            name="uq_user_roles_organisation_id_membership_id_role_id",
        ),
        ForeignKeyConstraint(
            ["organisation_id", "membership_id"],
            ["organisation_memberships.organisation_id", "organisation_memberships.id"],
            ondelete="RESTRICT",
            name="fk_user_roles_org_membership",
        ),
        ForeignKeyConstraint(
            ["organisation_id", "role_id"],
            ["roles.organisation_id", "roles.id"],
            ondelete="RESTRICT",
            name="fk_user_roles_org_role",
        ),
        ForeignKeyConstraint(
            ["organisation_id", "assigned_by_membership_id"],
            ["organisation_memberships.organisation_id", "organisation_memberships.id"],
            ondelete="RESTRICT",
            name="fk_user_roles_org_assigned_by_membership",
        ),
        Index(
            "ix_user_roles_organisation_id_membership_id",
            "organisation_id",
            "membership_id",
        ),
        Index("ix_user_roles_organisation_id_role_id", "organisation_id", "role_id"),
    )

    organisation_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    membership_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        nullable=False,
    )
    role_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        nullable=False,
    )
    assigned_by_membership_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        nullable=True,
    )

    membership: Mapped[OrganisationMembership] = relationship(
        back_populates="role_assignments",
        foreign_keys="[UserRole.organisation_id, UserRole.membership_id]",
        overlaps="role,user_roles",
    )
    role: Mapped[Role] = relationship(
        back_populates="user_roles",
        foreign_keys="[UserRole.organisation_id, UserRole.role_id]",
        overlaps="membership,role_assignments",
    )
    assigned_by_membership: Mapped[OrganisationMembership | None] = relationship(
        foreign_keys="[UserRole.organisation_id, UserRole.assigned_by_membership_id]",
        overlaps="membership,role,role_assignments,user_roles",
    )


class RolePermission(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Maps a central permission to an organisation role within the same tenant."""

    __tablename__ = "role_permissions"
    __table_args__ = (
        UniqueConstraint(
            "organisation_id",
            "role_id",
            "permission_id",
            name="uq_role_permissions_organisation_id_role_id_permission_id",
        ),
        ForeignKeyConstraint(
            ["organisation_id", "role_id"],
            ["roles.organisation_id", "roles.id"],
            ondelete="CASCADE",
            name="fk_role_permissions_org_role",
        ),
        Index(
            "ix_role_permissions_organisation_id_role_id",
            "organisation_id",
            "role_id",
        ),
        Index("ix_role_permissions_permission_id", "permission_id"),
    )

    organisation_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    role_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        nullable=False,
    )
    permission_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("permissions.id", ondelete="RESTRICT"),
        nullable=False,
    )

    role: Mapped[Role] = relationship(
        back_populates="role_permissions",
        foreign_keys="[RolePermission.organisation_id, RolePermission.role_id]",
    )
    permission: Mapped[Permission] = relationship(back_populates="role_permissions")
