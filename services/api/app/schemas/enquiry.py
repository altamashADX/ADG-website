"""Pydantic schemas for public enquiry submission and CRM enquiry management."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

EnquiryStatus = Literal["new", "qualified", "quoted", "won", "lost", "spam"]


def _clean_text(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = "".join(ch for ch in value if ch == "\n" or ch == "\t" or ord(ch) >= 32)
    cleaned = cleaned.strip()
    return cleaned or None


class PublicEnquiryCreate(BaseModel):
    """Public website enquiry / quotation request payload."""

    name: str = Field(min_length=2, max_length=160)
    phone: str = Field(min_length=7, max_length=40)
    company: str | None = Field(default=None, max_length=180)
    email: str | None = Field(default=None, max_length=255)
    service_required: str = Field(min_length=2, max_length=160)
    project_location: str = Field(min_length=2, max_length=200)
    approximate_dimensions: str | None = Field(default=None, max_length=160)
    indicative_budget: str | None = Field(default=None, max_length=120)
    project_description: str = Field(min_length=10, max_length=4000)

    source_url: str | None = Field(default=None, max_length=512)
    landing_page: str | None = Field(default=None, max_length=512)
    referrer: str | None = Field(default=None, max_length=512)
    utm_source: str | None = Field(default=None, max_length=120)
    utm_medium: str | None = Field(default=None, max_length=120)
    utm_campaign: str | None = Field(default=None, max_length=160)

    # Anti-spam fields
    website_url: str | None = Field(default=None, max_length=200)
    form_rendered_at_ms: int | None = Field(default=None, ge=0)

    @field_validator(
        "name",
        "phone",
        "service_required",
        "project_location",
        "project_description",
        mode="before",
    )
    @classmethod
    def sanitize_required_text(cls, value: object) -> str:
        if not isinstance(value, str):
            raise ValueError("Field must be a text string.")
        cleaned = _clean_text(value)
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned

    @field_validator(
        "company",
        "email",
        "approximate_dimensions",
        "indicative_budget",
        "source_url",
        "landing_page",
        "referrer",
        "utm_source",
        "utm_medium",
        "utm_campaign",
        mode="before",
    )
    @classmethod
    def sanitize_optional_text(cls, value: object) -> str | None:
        if value is None:
            return None
        if not isinstance(value, str):
            raise ValueError("Field must be a text string.")
        return _clean_text(value)

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        digits = [ch for ch in value if ch.isdigit()]
        if len(digits) < 7 or len(digits) > 15:
            raise ValueError("Please enter a valid contact phone number (7–15 digits).")
        return value

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if "@" not in value or "." not in value.split("@", 1)[-1] or " " in value:
            raise ValueError("Please enter a valid email address.")
        return value.lower()


class PublicEnquiryResponse(BaseModel):
    """Confirmed server response returned after persistent storage."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    reference_code: str
    status: EnquiryStatus
    submitted_at: datetime
    notification_dispatched: bool
    message: str


class EnquiryAdminResponse(BaseModel):
    """Detailed CRM enquiry record for authenticated ADX OS staff."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    reference_code: str
    name: str
    phone: str
    company: str | None
    email: str | None
    service_required: str
    project_location: str
    approximate_dimensions: str | None
    indicative_budget: str | None
    project_description: str
    attachment_filename: str | None
    attachment_content_type: str | None
    attachment_size_bytes: int | None
    source_url: str | None
    landing_page: str | None
    referrer: str | None
    utm_source: str | None
    utm_medium: str | None
    utm_campaign: str | None
    status: EnquiryStatus
    assigned_membership_id: uuid.UUID | None
    internal_notes: str | None
    created_at: datetime
    updated_at: datetime


class EnquiryAdminUpdateRequest(BaseModel):
    """CRM workflow status & notes update payload."""

    status: EnquiryStatus | None = None
    assigned_membership_id: uuid.UUID | None = None
    internal_notes: str | None = Field(default=None, max_length=4000)

    @field_validator("internal_notes", mode="before")
    @classmethod
    def clean_notes(cls, value: object) -> str | None:
        if value is None:
            return None
        if not isinstance(value, str):
            raise ValueError("internal_notes must be a string.")
        return _clean_text(value)


class EnquiryListResponse(BaseModel):
    items: list[EnquiryAdminResponse]
    total: int
