"""Tests for public enquiry intake, attachment security, rate limits, and CRM/CMS guards."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.core.rate_limit import enquiry_rate_limiter
from app.db.session import get_db_session
from app.main import app
from app.models.enquiry import Enquiry
from app.repositories.audit_log import AuditLogRepository
from app.schemas.enquiry import PublicEnquiryCreate
from app.services.enquiry import (
    EnquiryValidationError,
    _sanitize_filename,
    _validate_attachment_bytes,
)


def test_public_enquiry_schema_sanitization_and_validation() -> None:
    payload = PublicEnquiryCreate(
        name="  Aarav\x00 Sen  ",
        phone=" +91 98310 62459 ",
        company=" Bengal Retail ",
        email="Aarav@Example.COM ",
        service_required="LED Signage in Kolkata",
        project_location="Park Street, Kolkata",
        approximate_dimensions="14 ft x 3.5 ft",
        indicative_budget="INR 1.5L - 3L",
        project_description="Need illuminated fascia signage for flagship storefront.",
    )
    assert payload.name == "Aarav Sen"
    assert payload.email == "aarav@example.com"

    with pytest.raises(ValueError):
        PublicEnquiryCreate(
            name="Test",
            phone="123",
            service_required="LED Signage",
            project_location="Kolkata",
            project_description="Short enough description here.",
        )


def test_attachment_magic_byte_and_filename_validation() -> None:
    assert _sanitize_filename("../../evil<script>.pdf") == "evil_script_.pdf"

    name, ctype = _validate_attachment_bytes(
        filename="elevation.pdf",
        content_type="application/pdf",
        data=b"%PDF-1.7\n1 0 obj\n",
        max_bytes=5_000_000,
    )
    assert name == "elevation.pdf"
    assert ctype == "application/pdf"

    with pytest.raises(EnquiryValidationError):
        _validate_attachment_bytes(
            filename="spoofed.pdf",
            content_type="application/pdf",
            data=b"MZ\x90\x00not-a-pdf",
            max_bytes=5_000_000,
        )

    with pytest.raises(EnquiryValidationError):
        _validate_attachment_bytes(
            filename="script.exe",
            content_type="application/octet-stream",
            data=b"MZ\x90\x00",
            max_bytes=5_000_000,
        )


def test_public_enquiry_endpoint_honeypot_rate_limit_and_persistence(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    enquiry_rate_limiter.reset()
    org_id = uuid.uuid4()

    class FakeResult:
        def __init__(self, obj):
            self._obj = obj

        def scalar_one_or_none(self):
            return self._obj

    class FakeSession:
        def __init__(self) -> None:
            self.added = []
            self.committed = False

        async def execute(self, stmt):
            return FakeResult(SimpleNamespace(id=org_id, code="ADG", is_active=True))

        def add(self, obj) -> None:
            if isinstance(obj, Enquiry) and getattr(obj, "id", None) is None:
                obj.id = uuid.uuid4()
                obj.created_at = datetime.now(UTC)
                obj.updated_at = datetime.now(UTC)
            self.added.append(obj)

        async def flush(self) -> None:
            return None

        async def commit(self) -> None:
            self.committed = True

        async def refresh(self, obj) -> None:
            if getattr(obj, "created_at", None) is None:
                obj.created_at = datetime.now(UTC)

    fake_db = FakeSession()

    async def fake_record_event(*args, **kwargs):
        return SimpleNamespace(id=uuid.uuid4())

    monkeypatch.setattr(AuditLogRepository, "record_event", fake_record_event)

    test_settings = Settings(
        _env_file=None,
        ENVIRONMENT="development",
        ENQUIRY_UPLOAD_DIR=str(tmp_path / "enquiries"),
        ENQUIRY_RATE_LIMIT_MAX_ATTEMPTS=2,
        ENQUIRY_RATE_LIMIT_WINDOW_SECONDS=60,
    )

    async def override_db():
        yield fake_db

    app.dependency_overrides[get_db_session] = override_db
    app.dependency_overrides[get_settings] = lambda: test_settings

    try:
        client = TestClient(app)

        # 1. Honeypot trap blocks submission
        spam_res = client.post(
            "/api/v1/public/enquiries",
            json={
                "name": "Bot User",
                "phone": "+91 98310 62459",
                "service_required": "LED Signage",
                "project_location": "Kolkata",
                "project_description": "Automated spam message submission test.",
                "website_url": "https://spam.example",
            },
        )
        assert spam_res.status_code == 400

        # 2. Valid submission with attachment persists and returns reference code
        ok_res = client.post(
            "/api/v1/public/enquiries",
            data={
                "name": "Rohan Chatterjee",
                "phone": "+91 98310 62459",
                "company": "Chatterjee Jewellers",
                "service_required": "3D Letter Signage in Kolkata",
                "project_location": "Camac Street, Kolkata",
                "approximate_dimensions": "12 ft x 3 ft",
                "project_description": "Backlit SS 3D channel letters for ground-floor showroom fascia.",
                "utm_source": "google",
                "utm_medium": "organic",
            },
            files={
                "attachment": ("facade.png", b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR", "image/png")
            },
        )
        assert ok_res.status_code == 201
        body = ok_res.json()
        assert body["reference_code"].startswith("ADG-ENQ-")
        assert body["status"] == "new"
        assert fake_db.committed is True

        # 3. Rate limit triggers on 3rd attempt within window
        limit_res = client.post(
            "/api/v1/public/enquiries",
            json={
                "name": "Second Test",
                "phone": "+91 98310 62459",
                "service_required": "ACP Signage",
                "project_location": "Salt Lake",
                "project_description": "Need ACP cladding and fascia signage quotation.",
            },
        )
        assert limit_res.status_code == 429

        # 4. Protected CRM and CMS endpoints require authentication
        assert client.get("/api/v1/crm/enquiries").status_code == 401
        assert client.get("/api/v1/cms/projects").status_code == 401
        assert client.get("/api/v1/health").status_code == 200
    finally:
        app.dependency_overrides.clear()
        enquiry_rate_limiter.reset()
