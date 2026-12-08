"""Global user identity and organisation membership ORM models."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.organisation import Department, Organisation
    from app.models.rbac import UserRole
    from app.models.session import UserSession


class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Global user identity decoupled from organisation-specific access."""

    __tablename__ = "users"
    __table_args__ = (
        UniqueConstraint("email", name="uq_users_email"),
        CheckConstraint("email = lower(email)", name="email_lower"),
        CheckConstraint("token_version >= 1", name="token_version_positive"),
    )

    email: Mapped[str] = mapped_column(String(320), nullable=False)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    auth_provider: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
        default="local",
        server_default=text("'local'"),
    )
    is_verified: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    token_version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default=text("1"),
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )
    last_login_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    memberships: Mapped[list[OrganisationMembership]] = relationship(
        back_populates="user",
        passive_deletes=True,
    )
    sessions: Mapped[list[UserSession]] = relationship(
        back_populates="user",
        passive_deletes=True,
    )


class OrganisationMembership(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Organisation-scoped membership linking a global user to one organisation."""

    __tablename__ = "organisation_memberships"
    __table_args__ = (
        UniqueConstraint(
            "organisation_id",
            "user_id",
            name="uq_organisation_memberships_organisation_id_user_id",
        ),
        UniqueConstraint(
            "organisation_id",
            "id",
            name="uq_organisation_memberships_organisation_id_id",
        ),
        ForeignKeyConstraint(
            ["organisation_id", "department_id"],
            ["departments.organisation_id", "departments.id"],
            ondelete="RESTRICT",
            name="fk_organisation_memberships_org_department",
        ),
        CheckConstraint(
            "status IN ('invited', 'active', 'suspended', 'revoked')",
            name="status_valid",
        ),
        CheckConstraint(
            "("
            "(status = 'invited' AND invited_at IS NOT NULL AND joined_at IS NULL AND suspended_at IS NULL AND revoked_at IS NULL) "
            "OR (status = 'active' AND joined_at IS NOT NULL AND revoked_at IS NULL) "
            "OR (status = 'suspended' AND suspended_at IS NOT NULL AND revoked_at IS NULL) "
            "OR (status = 'revoked' AND revoked_at IS NOT NULL)"
            ")",
            name="lifecycle",
        ),
        Index("ix_organisation_memberships_user_id_status", "user_id", "status"),
        Index(
            "ix_organisation_memberships_organisation_id_status",
            "organisation_id",
            "status",
        ),
        Index(
            "ix_organisation_memberships_organisation_id_department_id",
            "organisation_id",
            "department_id",
        ),
    )

    organisation_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    department_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        nullable=True,
    )
    job_title: Mapped[str | None] = mapped_column(String(120), nullable=True)
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="invited",
        server_default=text("'invited'"),
    )
    invited_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    joined_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    suspended_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    organisation: Mapped[Organisation] = relationship(
        back_populates="memberships",
        overlaps="department,memberships",
    )
    user: Mapped[User] = relationship(back_populates="memberships")
    department: Mapped[Department | None] = relationship(
        back_populates="memberships",
        foreign_keys="[OrganisationMembership.organisation_id, OrganisationMembership.department_id]",
        overlaps="organisation,memberships",
    )
    role_assignments: Mapped[list[UserRole]] = relationship(
        back_populates="membership",
        foreign_keys="[UserRole.organisation_id, UserRole.membership_id]",
        overlaps="assigned_roles,role,role_assignments",
        passive_deletes=True,
    )
