"""Public website CMS ORM models for projects, services, and insights."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.organisation import Organisation


class CmsProject(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Portfolio case study / architectural dossier managed through ADX OS."""

    __tablename__ = "cms_projects"
    __table_args__ = (
        UniqueConstraint(
            "organisation_id",
            "slug",
            name="uq_cms_projects_organisation_id_slug",
        ),
        CheckConstraint(
            "pillar IN ('spaces-interiors', 'signage-branding', 'fabrication-engineering')",
            name="cms_projects_pillar_valid",
        ),
        Index(
            "ix_cms_projects_organisation_id_published_order",
            "organisation_id",
            "is_published",
            "display_order",
        ),
    )

    organisation_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    slug: Mapped[str] = mapped_column(String(160), nullable=False)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    category: Mapped[str] = mapped_column(String(120), nullable=False)
    pillar: Mapped[str] = mapped_column(String(48), nullable=False)
    location: Mapped[str] = mapped_column(String(160), nullable=False)
    client_name: Mapped[str | None] = mapped_column(String(180), nullable=True)
    client_approved: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    brief: Mapped[str] = mapped_column(Text, nullable=False)
    challenge: Mapped[str] = mapped_column(Text, nullable=False)
    solution: Mapped[str] = mapped_column(Text, nullable=False)
    materials: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    execution_details: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    related_service_slugs: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    gallery_images: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    imagery_status: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
        default="awaiting_approved_imagery",
        server_default=text("'awaiting_approved_imagery'"),
    )
    is_published: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    seo_title: Mapped[str | None] = mapped_column(String(180), nullable=True)
    seo_description: Mapped[str | None] = mapped_column(String(320), nullable=True)
    display_order: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )

    organisation: Mapped[Organisation] = relationship()


class CmsInsight(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Technical resource / insight article managed through ADX OS."""

    __tablename__ = "cms_insights"
    __table_args__ = (
        UniqueConstraint(
            "organisation_id",
            "slug",
            name="uq_cms_insights_organisation_id_slug",
        ),
        Index(
            "ix_cms_insights_organisation_id_published",
            "organisation_id",
            "is_published",
            text("published_at DESC"),
        ),
    )

    organisation_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    slug: Mapped[str] = mapped_column(String(160), nullable=False)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    category: Mapped[str] = mapped_column(String(120), nullable=False)
    excerpt: Mapped[str] = mapped_column(Text, nullable=False)
    content_markdown: Mapped[str] = mapped_column(Text, nullable=False)
    seo_title: Mapped[str | None] = mapped_column(String(180), nullable=True)
    seo_description: Mapped[str | None] = mapped_column(String(320), nullable=True)
    reading_time_minutes: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=5,
        server_default=text("5"),
    )
    is_published: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    organisation: Mapped[Organisation] = relationship()


class CmsServiceOverride(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Editable SEO and summary metadata overrides for public service landing pages."""

    __tablename__ = "cms_service_overrides"
    __table_args__ = (
        UniqueConstraint(
            "organisation_id",
            "slug",
            name="uq_cms_service_overrides_organisation_id_slug",
        ),
    )

    organisation_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    slug: Mapped[str] = mapped_column(String(160), nullable=False)
    pillar: Mapped[str] = mapped_column(String(48), nullable=False)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    seo_title: Mapped[str | None] = mapped_column(String(180), nullable=True)
    seo_description: Mapped[str | None] = mapped_column(String(320), nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_published: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )

    organisation: Mapped[Organisation] = relationship()
