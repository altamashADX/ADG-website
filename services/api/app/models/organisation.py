"""Organisation and department ORM models."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.rbac import Role
    from app.models.user import OrganisationMembership


class Organisation(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Root multi-tenant organisation entity (e.g., ADG and ADXverse entities)."""

    __tablename__ = "organisations"
    __table_args__ = (
        UniqueConstraint("code", name="uq_organisations_code"),
        UniqueConstraint("slug", name="uq_organisations_slug"),
        CheckConstraint("code = upper(code)", name="code_upper"),
        CheckConstraint("slug = lower(slug)", name="slug_lower"),
    )

    code: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    slug: Mapped[str] = mapped_column(String(80), nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )
    settings: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )

    departments: Mapped[list[Department]] = relationship(
        back_populates="organisation",
        passive_deletes=True,
    )
    memberships: Mapped[list[OrganisationMembership]] = relationship(
        back_populates="organisation",
        passive_deletes=True,
    )
    roles: Mapped[list[Role]] = relationship(
        back_populates="organisation",
        passive_deletes=True,
    )


class Department(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Organisation-owned operational department."""

    __tablename__ = "departments"
    __table_args__ = (
        UniqueConstraint(
            "organisation_id",
            "id",
            name="uq_departments_organisation_id_id",
        ),
        UniqueConstraint(
            "organisation_id",
            "code",
            name="uq_departments_organisation_id_code",
        ),
        UniqueConstraint(
            "organisation_id",
            "name",
            name="uq_departments_organisation_id_name",
        ),
        CheckConstraint("code = upper(code)", name="code_upper"),
        Index("ix_departments_organisation_id", "organisation_id"),
    )

    organisation_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )

    organisation: Mapped[Organisation] = relationship(
        back_populates="departments",
        overlaps="memberships",
    )
    memberships: Mapped[list[OrganisationMembership]] = relationship(
        back_populates="department",
        foreign_keys="[OrganisationMembership.organisation_id, OrganisationMembership.department_id]",
        overlaps="organisation,memberships",
        passive_deletes=True,
    )
