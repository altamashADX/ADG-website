"""Append-only repository for organisation-scoped AuditLog records."""

from __future__ import annotations

import uuid
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any, Literal

from sqlalchemy import ColumnElement, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import load_only, selectinload

from app.core.logging import sanitize_log_value
from app.models.audit import AuditLog
from app.models.user import OrganisationMembership, User

ActorType = Literal["user", "system", "worker"]

_VALID_ACTOR_TYPES: frozenset[str] = frozenset({"user", "system", "worker"})


def sanitize_audit_metadata(value: Any) -> Any:
    """Recursively redact sensitive keys/values across nested dicts and lists."""
    sanitized = sanitize_log_value(value)
    return sanitized if isinstance(sanitized, dict) else {}


def _actor_load_options():
    """Load only non-credential actor identity fields alongside an audit entry."""
    return (
        selectinload(AuditLog.actor_membership)
        .load_only(
            OrganisationMembership.id,
            OrganisationMembership.organisation_id,
            OrganisationMembership.user_id,
            OrganisationMembership.status,
        )
        .selectinload(OrganisationMembership.user)
        .load_only(
            User.id,
            User.full_name,
            User.email,
        )
    )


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

        clean_metadata = sanitize_audit_metadata(dict(metadata)) if metadata else {}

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
    async def get_by_id_with_actor(
        session: AsyncSession,
        *,
        organisation_id: uuid.UUID,
        audit_id: uuid.UUID,
    ) -> AuditLog | None:
        """Fetch one audit log entry with safe actor summary, strictly tenant-scoped."""
        stmt = (
            select(AuditLog)
            .where(
                AuditLog.organisation_id == organisation_id,
                AuditLog.id == audit_id,
            )
            .options(_actor_load_options())
        )
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def list_filtered(
        session: AsyncSession,
        *,
        organisation_id: uuid.UUID,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        actor_membership_id: uuid.UUID | None = None,
        actor_type: ActorType | None = None,
        action: str | None = None,
        entity_type: str | None = None,
        entity_id: str | None = None,
        request_id: uuid.UUID | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[Sequence[AuditLog], int]:
        """List audit events for a single organisation with filters, count & safe actor info."""
        filters: list[ColumnElement[bool]] = [
            AuditLog.organisation_id == organisation_id
        ]
        if date_from is not None:
            filters.append(AuditLog.created_at >= date_from)
        if date_to is not None:
            filters.append(AuditLog.created_at <= date_to)
        if actor_membership_id is not None:
            filters.append(AuditLog.actor_membership_id == actor_membership_id)
        if actor_type is not None:
            filters.append(AuditLog.actor_type == actor_type)
        if action is not None:
            filters.append(AuditLog.action == action)
        if entity_type is not None:
            filters.append(AuditLog.entity_type == entity_type)
        if entity_id is not None:
            filters.append(AuditLog.entity_id == entity_id)
        if request_id is not None:
            filters.append(AuditLog.request_id == request_id)

        count_stmt = select(func.count(AuditLog.id)).where(*filters)
        total = int((await session.execute(count_stmt)).scalar_one())

        if total == 0 or offset >= total:
            return (), total

        items_stmt = (
            select(AuditLog)
            .where(*filters)
            .options(_actor_load_options())
            .order_by(desc(AuditLog.created_at), desc(AuditLog.id))
            .limit(limit)
            .offset(offset)
        )
        items = (await session.execute(items_stmt)).scalars().all()
        return items, total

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
            .order_by(desc(AuditLog.created_at), desc(AuditLog.id))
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
            .order_by(desc(AuditLog.created_at), desc(AuditLog.id))
            .limit(limit)
            .offset(offset)
        )
        result = await session.execute(stmt)
        return result.scalars().all()
