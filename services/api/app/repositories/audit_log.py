"""Append-only repository for organisation-scoped AuditLog records."""

from __future__ import annotations

import uuid
from collections.abc import Mapping, Sequence
from typing import Any, Literal

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import AuditLog

ActorType = Literal["user", "system", "worker"]

_VALID_ACTOR_TYPES: frozenset[str] = frozenset({"user", "system", "worker"})
_SENSITIVE_METADATA_KEYS: frozenset[str] = frozenset(
    {
        "password",
        "password_hash",
        "passwd",
        "secret",
        "client_secret",
        "token",
        "access_token",
        "refresh_token",
        "id_token",
        "api_key",
        "authorization",
        "cookie",
        "private_key",
    }
)


def _sanitize_value(value: Any) -> Any:
    """Recursively redact sensitive keys from metadata payloads."""
    if isinstance(value, Mapping):
        sanitized: dict[str, Any] = {}
        for key, item in value.items():
            key_str = str(key)
            if key_str.lower() in _SENSITIVE_METADATA_KEYS:
                sanitized[key_str] = "[REDACTED]"
            else:
                sanitized[key_str] = _sanitize_value(item)
        return sanitized
    if isinstance(value, (list, tuple)):
        return [_sanitize_value(item) for item in value]
    return value


class AuditLogRepository:
    """Append-only repository enforcing tenant scoping and actor integrity.

    Intentionally omits any update or delete operations.
    """

    @staticmethod
    async def record_event(
        session: AsyncSession,
        *,
        organisation_id: uuid.UUID,
        action: str,
        entity_type: str,
        actor_type: ActorType = "user",
        actor_membership_id: uuid.UUID | None = None,
        entity_id: str | None = None,
        request_id: uuid.UUID | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
        metadata: Mapping[str, Any] | None = None,
    ) -> AuditLog:
        """Append a single immutable audit event within an organisation."""
        if actor_type not in _VALID_ACTOR_TYPES:
            raise ValueError(f"Unsupported actor_type: {actor_type!r}")
        if actor_type == "user" and actor_membership_id is None:
            raise ValueError("actor_membership_id is required when actor_type='user'.")
        if actor_type in {"system", "worker"} and actor_membership_id is not None:
            raise ValueError(
                "actor_membership_id must be None when actor_type is 'system' or 'worker'."
            )

        clean_metadata = _sanitize_value(dict(metadata)) if metadata else {}

        entry = AuditLog(
            organisation_id=organisation_id,
            actor_membership_id=actor_membership_id,
            actor_type=actor_type,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            request_id=request_id,
            ip_address=ip_address,
            user_agent=user_agent,
            event_metadata=clean_metadata,
        )
        session.add(entry)
        await session.flush()
        return entry

    @staticmethod
    async def get_by_id(
        session: AsyncSession,
        *,
        organisation_id: uuid.UUID,
        audit_id: uuid.UUID,
    ) -> AuditLog | None:
        """Fetch one audit log entry strictly scoped to organisation_id."""
        stmt = select(AuditLog).where(
            AuditLog.organisation_id == organisation_id,
            AuditLog.id == audit_id,
        )
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def list_by_organisation(
        session: AsyncSession,
        *,
        organisation_id: uuid.UUID,
        limit: int = 50,
        offset: int = 0,
    ) -> Sequence[AuditLog]:
        """List recent audit events for a single organisation."""
        stmt = (
            select(AuditLog)
            .where(AuditLog.organisation_id == organisation_id)
            .order_by(desc(AuditLog.created_at))
            .limit(limit)
            .offset(offset)
        )
        result = await session.execute(stmt)
        return result.scalars().all()

    @staticmethod
    async def list_by_entity(
        session: AsyncSession,
        *,
        organisation_id: uuid.UUID,
        entity_type: str,
        entity_id: str,
        limit: int = 50,
        offset: int = 0,
    ) -> Sequence[AuditLog]:
        """List audit events for a specific entity within an organisation."""
        stmt = (
            select(AuditLog)
            .where(
                AuditLog.organisation_id == organisation_id,
                AuditLog.entity_type == entity_type,
                AuditLog.entity_id == entity_id,
            )
            .order_by(desc(AuditLog.created_at))
            .limit(limit)
            .offset(offset)
        )
        result = await session.execute(stmt)
        return result.scalars().all()
