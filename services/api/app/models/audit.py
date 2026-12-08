"""Append-only organisation-scoped audit log ORM model."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    text,
)
from sqlalchemy.dialects.postgresql import INET, JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import CreatedAtMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.organisation import Organisation
    from app.models.user import OrganisationMembership


class AuditLog(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Immutable organisation-scoped audit event record."""

    __tablename__ = "audit_logs"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organisation_id", "actor_membership_id"],
            ["organisation_memberships.organisation_id", "organisation_memberships.id"],
            ondelete="RESTRICT",
            name="fk_audit_logs_org_actor_membership",
        ),
        CheckConstraint(
            "("
            "(actor_type = 'user' AND actor_membership_id IS NOT NULL) "
            "OR (actor_type IN ('system', 'worker') AND actor_membership_id IS NULL)"
            ")",
            name="actor_integrity",
        ),
        Index(
            "ix_audit_logs_organisation_id_created_at_desc",
            "organisation_id",
            text("created_at DESC"),
        ),
        Index(
            "ix_audit_logs_organisation_id_entity",
            "organisation_id",
            "entity_type",
            "entity_id",
        ),
        Index(
            "ix_audit_logs_organisation_id_actor_created",
            "organisation_id",
            "actor_membership_id",
            text("created_at DESC"),
        ),
        Index(
            "ix_audit_logs_metadata_gin",
            "metadata",
            postgresql_using="gin",
        ),
    )

    organisation_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    actor_membership_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        nullable=True,
    )
    actor_type: Mapped[str] = mapped_column(
        String(24),
        nullable=False,
        default="user",
        server_default=text("'user'"),
    )
    action: Mapped[str] = mapped_column(String(120), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    request_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        nullable=True,
    )
    ip_address: Mapped[str | None] = mapped_column(INET, nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(512), nullable=True)
    event_metadata: Mapped[dict[str, Any]] = mapped_column(
        "metadata",
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )

    organisation: Mapped[Organisation] = relationship(
        overlaps="actor_membership",
    )
    actor_membership: Mapped[OrganisationMembership | None] = relationship(
        foreign_keys="[AuditLog.organisation_id, AuditLog.actor_membership_id]",
        overlaps="organisation",
    )
