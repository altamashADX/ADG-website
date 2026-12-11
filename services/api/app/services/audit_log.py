"""Organisation-scoped read-only audit log query service and access telemetry."""

from __future__ import annotations

import asyncio
import logging
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.db.session import get_session_factory
from app.models.audit import AuditLog
from app.repositories.audit_log import (
    ActorType,
    AuditLogRepository,
    sanitize_audit_metadata,
)
from app.schemas.audit import (
    AuditActorSummary,
    AuditLogItemResponse,
    AuditLogListResponse,
)
from app.services.rbac import AuthorizedPrincipal
from app.services.rbac_governance import AuditRequestContext

logger = logging.getLogger("app.security")

AUDIT_LOG_ACCESSED_ACTION = "administration.audit_log.accessed"


class AuditLogServiceError(Exception):
    """Base error for audit-log read operations."""

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class AuditLogValidationError(AuditLogServiceError):
    """Raised when filter or pagination arguments are invalid (400)."""


class AuditLogNotFoundError(AuditLogServiceError):
    """Raised when an audit record does not exist in the active organisation (404)."""


class AuditLogAccessAuditError(AuditLogServiceError):
    """Raised when explicit detail-access audit persistence fails (500)."""


@dataclass(frozen=True, slots=True)
class AuditLogQueryFilters:
    """Validated query parameters for listing organisation audit events."""

    date_from: datetime | None = None
    date_to: datetime | None = None
    actor_membership_id: uuid.UUID | None = None
    actor_type: ActorType | None = None
    action: str | None = None
    entity_type: str | None = None
    entity_id: str | None = None
    request_id: uuid.UUID | None = None
    limit: int | None = None
    offset: int = 0


def _normalize_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _normalize_optional_filter_str(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def _to_audit_item_response(entry: AuditLog) -> AuditLogItemResponse:
    """Serialize an AuditLog ORM instance with read-boundary metadata sanitization."""
    actor_summary: AuditActorSummary | None = None
    membership = entry.actor_membership
    if membership is not None and membership.user is not None:
        actor_summary = AuditActorSummary(
            membership_id=membership.id,
            user_id=membership.user.id,
            full_name=membership.user.full_name,
            email=membership.user.email,
            status=membership.status,
        )

    return AuditLogItemResponse(
        id=entry.id,
        organisation_id=entry.organisation_id,
        actor_type=entry.actor_type,  # type: ignore[arg-type]
        actor_membership_id=entry.actor_membership_id,
        actor=actor_summary,
        action=entry.action,
        entity_type=entry.entity_type,
        entity_id=entry.entity_id,
        request_id=entry.request_id,
        ip_address=str(entry.ip_address) if entry.ip_address is not None else None,
        user_agent=entry.user_agent,
        metadata=sanitize_audit_metadata(entry.event_metadata or {}),
        created_at=entry.created_at,
    )


async def _record_audit_detail_access_isolated(
    *,
    authorized: AuthorizedPrincipal,
    inspected_entry: AuditLogItemResponse,
    audit_ctx: AuditRequestContext,
) -> None:
    """Persist explicit detail-inspection audit event in a separate DB transaction.

    Skips recursive auditing when inspecting an `administration.audit_log.accessed` row.
    """
    if inspected_entry.action == AUDIT_LOG_ACCESSED_ACTION:
        return

    try:
        session_factory = get_session_factory()
        async with session_factory() as audit_db:
            try:
                await AuditLogRepository.record_event(
                    audit_db,
                    organisation_id=authorized.principal.organisation.id,
                    actor_type="user",
                    actor_membership_id=authorized.principal.membership.id,
                    action=AUDIT_LOG_ACCESSED_ACTION,
                    entity_type="audit_log",
                    entity_id=str(inspected_entry.id),
                    request_id=audit_ctx.request_id,
                    ip_address=audit_ctx.ip_address,
                    user_agent=audit_ctx.user_agent[:512] if audit_ctx.user_agent else None,
                    metadata={
                        "inspected_audit_id": str(inspected_entry.id),
                        "inspected_action": inspected_entry.action,
                        "inspected_entity_type": inspected_entry.entity_type,
                    },
                )
                await audit_db.commit()
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                try:
                    await audit_db.rollback()
                except asyncio.CancelledError:
                    raise
                except Exception:
                    pass
                logger.error(
                    "administration.audit_log_access_audit_failed",
                    extra={
                        "event": "administration.audit_log_access_audit_failed",
                        "organisation_id": str(authorized.principal.organisation.id),
                        "actor_membership_id": str(authorized.principal.membership.id),
                        "inspected_audit_id": str(inspected_entry.id),
                    },
                )
                raise AuditLogAccessAuditError("Internal server error.") from exc
    except asyncio.CancelledError:
        raise
    except AuditLogAccessAuditError:
        raise
    except Exception as exc:
        logger.error(
            "administration.audit_log_access_audit_failed",
            extra={
                "event": "administration.audit_log_access_audit_failed",
                "organisation_id": str(authorized.principal.organisation.id),
                "actor_membership_id": str(authorized.principal.membership.id),
                "inspected_audit_id": str(inspected_entry.id),
            },
        )
        raise AuditLogAccessAuditError("Internal server error.") from exc


class AuditLogService:
    """Tenant-scoped read-only audit log query service."""

    @staticmethod
    async def list_audit_logs(
        db: AsyncSession,
        *,
        authorized: AuthorizedPrincipal,
        filters: AuditLogQueryFilters,
        settings: Settings | None = None,
    ) -> AuditLogListResponse:
        cfg = settings or get_settings()
        resolved_limit = (
            filters.limit if filters.limit is not None else cfg.AUDIT_LOG_DEFAULT_LIMIT
        )
        if resolved_limit < 1 or resolved_limit > cfg.AUDIT_LOG_MAX_LIMIT:
            raise AuditLogValidationError(
                f"limit must be between 1 and {cfg.AUDIT_LOG_MAX_LIMIT}."
            )
        if filters.offset < 0:
            raise AuditLogValidationError("offset must be >= 0.")

        date_from = _normalize_utc(filters.date_from)
        date_to = _normalize_utc(filters.date_to)
        if date_from is not None and date_to is not None and date_from > date_to:
            raise AuditLogValidationError("date_from must not be after date_to.")

        action = _normalize_optional_filter_str(filters.action)
        entity_type = _normalize_optional_filter_str(filters.entity_type)
        entity_id = _normalize_optional_filter_str(filters.entity_id)

        entries, total = await AuditLogRepository.list_filtered(
            db,
            organisation_id=authorized.principal.organisation.id,
            date_from=date_from,
            date_to=date_to,
            actor_membership_id=filters.actor_membership_id,
            actor_type=filters.actor_type,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            request_id=filters.request_id,
            limit=resolved_limit,
            offset=filters.offset,
        )

        # Ordinary list / dashboard polling never writes DB audit rows.
        logger.info(
            "administration.audit_log.listed",
            extra={
                "event": "administration.audit_log.listed",
                "returned": len(entries),
                "total": total,
                "limit": resolved_limit,
                "offset": filters.offset,
            },
        )
        return AuditLogListResponse(
            items=[_to_audit_item_response(item) for item in entries],
            total=total,
            limit=resolved_limit,
            offset=filters.offset,
        )

    @staticmethod
    async def get_audit_log_detail(
        db: AsyncSession,
        *,
        authorized: AuthorizedPrincipal,
        audit_id: uuid.UUID,
        audit_ctx: AuditRequestContext,
    ) -> AuditLogItemResponse:
        entry = await AuditLogRepository.get_by_id_with_actor(
            db,
            organisation_id=authorized.principal.organisation.id,
            audit_id=audit_id,
        )
        if entry is None:
            raise AuditLogNotFoundError("Audit log entry not found.")

        response = _to_audit_item_response(entry)
        await _record_audit_detail_access_isolated(
            authorized=authorized,
            inspected_entry=response,
            audit_ctx=audit_ctx,
        )
        return response
