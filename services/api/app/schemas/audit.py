"""Pydantic response schemas for read-only organisation-scoped audit log endpoints."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel

ActorType = Literal["user", "system", "worker"]


class AuditActorSummary(BaseModel):
    """Non-credential actor summary attached to user-initiated audit records."""

    membership_id: uuid.UUID
    user_id: uuid.UUID
    full_name: str
    email: str
    status: str


class AuditLogItemResponse(BaseModel):
    """Sanitized read-only representation of one organisation-scoped audit event."""

    id: uuid.UUID
    organisation_id: uuid.UUID
    actor_type: ActorType
    actor_membership_id: uuid.UUID | None
    actor: AuditActorSummary | None
    action: str
    entity_type: str
    entity_id: str | None
    request_id: uuid.UUID | None
    ip_address: str | None
    user_agent: str | None
    metadata: dict[str, Any]
    created_at: datetime


class AuditLogListResponse(BaseModel):
    """Deterministically paginated collection of organisation audit events."""

    items: list[AuditLogItemResponse]
    total: int
    limit: int
    offset: int
