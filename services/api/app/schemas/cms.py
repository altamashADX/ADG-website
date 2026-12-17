"""Pydantic schemas for CMS projects, insights, and service SEO overrides."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

PillarSlug = Literal[
    "spaces-interiors",
    "signage-branding",
    "fabrication-engineering",
]


class CmsProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    slug: str
    title: str
    category: str
    pillar: PillarSlug
    location: str
    client_name: str | None
    client_approved: bool
    brief: str
    challenge: str
    solution: str
    materials: list[str]
    execution_details: list[str]
    related_service_slugs: list[str]
    gallery_images: list[dict[str, Any]]
    imagery_status: str
    is_published: bool
    seo_title: str | None
    seo_description: str | None
    display_order: int
    created_at: datetime
    updated_at: datetime


class CmsProjectUpsertRequest(BaseModel):
    slug: str = Field(min_length=2, max_length=160, pattern=r"^[a-z0-9-]+$")
    title: str = Field(min_length=3, max_length=220)
    category: str = Field(min_length=2, max_length=120)
    pillar: PillarSlug
    location: str = Field(min_length=2, max_length=160)
    client_name: str | None = Field(default=None, max_length=180)
    client_approved: bool = False
    brief: str = Field(min_length=10, max_length=4000)
    challenge: str = Field(min_length=10, max_length=4000)
    solution: str = Field(min_length=10, max_length=4000)
    materials: list[str] = Field(default_factory=list)
    execution_details: list[str] = Field(default_factory=list)
    related_service_slugs: list[str] = Field(default_factory=list)
    gallery_images: list[dict[str, Any]] = Field(default_factory=list)
    imagery_status: str = Field(default="awaiting_approved_imagery", max_length=40)
    is_published: bool = False
    seo_title: str | None = Field(default=None, max_length=180)
    seo_description: str | None = Field(default=None, max_length=320)
    display_order: int = Field(default=0, ge=0, le=10000)


class CmsInsightResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    slug: str
    title: str
    category: str
    excerpt: str
    content_markdown: str
    seo_title: str | None
    seo_description: str | None
    reading_time_minutes: int
    is_published: bool
    published_at: datetime | None
    created_at: datetime
    updated_at: datetime


class CmsInsightUpsertRequest(BaseModel):
    slug: str = Field(min_length=2, max_length=160, pattern=r"^[a-z0-9-]+$")
    title: str = Field(min_length=3, max_length=220)
    category: str = Field(min_length=2, max_length=120)
    excerpt: str = Field(min_length=10, max_length=1000)
    content_markdown: str = Field(min_length=20, max_length=40000)
    seo_title: str | None = Field(default=None, max_length=180)
    seo_description: str | None = Field(default=None, max_length=320)
    reading_time_minutes: int = Field(default=5, ge=1, le=60)
    is_published: bool = False
    published_at: datetime | None = None


class CmsServiceOverrideResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    slug: str
    pillar: PillarSlug
    title: str
    seo_title: str | None
    seo_description: str | None
    summary: str | None
    is_published: bool
    created_at: datetime
    updated_at: datetime


class CmsServiceOverrideUpsertRequest(BaseModel):
    slug: str = Field(min_length=2, max_length=160, pattern=r"^[a-z0-9-]+$")
    pillar: PillarSlug
    title: str = Field(min_length=3, max_length=220)
    seo_title: str | None = Field(default=None, max_length=180)
    seo_description: str | None = Field(default=None, max_length=320)
    summary: str | None = Field(default=None, max_length=2000)
    is_published: bool = True
