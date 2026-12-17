"""public_enquiries_and_cms

Add persistent website enquiry intake and CMS tables (enquiries, cms_projects,
cms_insights, cms_service_overrides) scoped to organisation_id.

Revision ID: 005
Revises: 004
Create Date: 2026-12-16 14:30:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "005"
down_revision: str | Sequence[str] | None = "004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create public enquiry and CMS tables."""
    op.create_table(
        "enquiries",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("organisation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("reference_code", sa.String(length=40), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("phone", sa.String(length=40), nullable=False),
        sa.Column("company", sa.String(length=180), nullable=True),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("service_required", sa.String(length=160), nullable=False),
        sa.Column("project_location", sa.String(length=200), nullable=False),
        sa.Column("approximate_dimensions", sa.String(length=160), nullable=True),
        sa.Column("indicative_budget", sa.String(length=120), nullable=True),
        sa.Column("project_description", sa.Text(), nullable=False),
        sa.Column("attachment_filename", sa.String(length=255), nullable=True),
        sa.Column("attachment_content_type", sa.String(length=120), nullable=True),
        sa.Column("attachment_size_bytes", sa.Integer(), nullable=True),
        sa.Column("attachment_storage_key", sa.String(length=255), nullable=True),
        sa.Column("source_url", sa.String(length=512), nullable=True),
        sa.Column("landing_page", sa.String(length=512), nullable=True),
        sa.Column("referrer", sa.String(length=512), nullable=True),
        sa.Column("utm_source", sa.String(length=120), nullable=True),
        sa.Column("utm_medium", sa.String(length=120), nullable=True),
        sa.Column("utm_campaign", sa.String(length=160), nullable=True),
        sa.Column(
            "status",
            sa.String(length=24),
            server_default=sa.text("'new'"),
            nullable=False,
        ),
        sa.Column("assigned_membership_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("internal_notes", sa.Text(), nullable=True),
        sa.Column("ip_address", postgresql.INET(), nullable=True),
        sa.Column("user_agent", sa.String(length=512), nullable=True),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id", "assigned_membership_id"],
            ["organisation_memberships.organisation_id", "organisation_memberships.id"],
            name="fk_enquiries_org_assigned_membership",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "organisation_id",
            "reference_code",
            name="uq_enquiries_organisation_id_reference_code",
        ),
        sa.CheckConstraint(
            "status IN ('new', 'qualified', 'quoted', 'won', 'lost', 'spam')",
            name="enquiry_status_valid",
        ),
    )
    op.create_index(
        "ix_enquiries_organisation_id_created_at_desc",
        "enquiries",
        ["organisation_id", sa.text("created_at DESC")],
    )
    op.create_index(
        "ix_enquiries_organisation_id_status",
        "enquiries",
        ["organisation_id", "status"],
    )

    op.create_table(
        "cms_projects",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("organisation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("slug", sa.String(length=160), nullable=False),
        sa.Column("title", sa.String(length=220), nullable=False),
        sa.Column("category", sa.String(length=120), nullable=False),
        sa.Column("pillar", sa.String(length=48), nullable=False),
        sa.Column("location", sa.String(length=160), nullable=False),
        sa.Column("client_name", sa.String(length=180), nullable=True),
        sa.Column(
            "client_approved",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column("brief", sa.Text(), nullable=False),
        sa.Column("challenge", sa.Text(), nullable=False),
        sa.Column("solution", sa.Text(), nullable=False),
        sa.Column(
            "materials",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "execution_details",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "related_service_slugs",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "gallery_images",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "imagery_status",
            sa.String(length=40),
            server_default=sa.text("'awaiting_approved_imagery'"),
            nullable=False,
        ),
        sa.Column(
            "is_published",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column("seo_title", sa.String(length=180), nullable=True),
        sa.Column("seo_description", sa.String(length=320), nullable=True),
        sa.Column(
            "display_order",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "organisation_id",
            "slug",
            name="uq_cms_projects_organisation_id_slug",
        ),
        sa.CheckConstraint(
            "pillar IN ('spaces-interiors', 'signage-branding', 'fabrication-engineering')",
            name="cms_projects_pillar_valid",
        ),
    )
    op.create_index(
        "ix_cms_projects_organisation_id_published_order",
        "cms_projects",
        ["organisation_id", "is_published", "display_order"],
    )

    op.create_table(
        "cms_insights",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("organisation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("slug", sa.String(length=160), nullable=False),
        sa.Column("title", sa.String(length=220), nullable=False),
        sa.Column("category", sa.String(length=120), nullable=False),
        sa.Column("excerpt", sa.Text(), nullable=False),
        sa.Column("content_markdown", sa.Text(), nullable=False),
        sa.Column("seo_title", sa.String(length=180), nullable=True),
        sa.Column("seo_description", sa.String(length=320), nullable=True),
        sa.Column(
            "reading_time_minutes",
            sa.Integer(),
            server_default=sa.text("5"),
            nullable=False,
        ),
        sa.Column(
            "is_published",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "organisation_id",
            "slug",
            name="uq_cms_insights_organisation_id_slug",
        ),
    )
    op.create_index(
        "ix_cms_insights_organisation_id_published",
        "cms_insights",
        ["organisation_id", "is_published", sa.text("published_at DESC")],
    )

    op.create_table(
        "cms_service_overrides",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("organisation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("slug", sa.String(length=160), nullable=False),
        sa.Column("pillar", sa.String(length=48), nullable=False),
        sa.Column("title", sa.String(length=220), nullable=False),
        sa.Column("seo_title", sa.String(length=180), nullable=True),
        sa.Column("seo_description", sa.String(length=320), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column(
            "is_published",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "organisation_id",
            "slug",
            name="uq_cms_service_overrides_organisation_id_slug",
        ),
    )


def downgrade() -> None:
    """Drop public enquiry and CMS tables."""
    op.drop_table("cms_service_overrides")
    op.drop_index("ix_cms_insights_organisation_id_published", table_name="cms_insights")
    op.drop_table("cms_insights")
    op.drop_index(
        "ix_cms_projects_organisation_id_published_order",
        table_name="cms_projects",
    )
    op.drop_table("cms_projects")
    op.drop_index("ix_enquiries_organisation_id_status", table_name="enquiries")
    op.drop_index("ix_enquiries_organisation_id_created_at_desc", table_name="enquiries")
    op.drop_table("enquiries")
