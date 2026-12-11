"""Organisation-scoped RBAC and membership governance administrative endpoints."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    _parse_request_id,
    enforce_csrf_for_cookie_auth,
    extract_client_ip,
    require_permissions,
)
from app.core.config import Settings, get_settings
from app.db.session import get_db_session
from app.schemas.admin import (
    AssignRoleRequest,
    MembershipAdminResponse,
    MembershipRoleAssignmentResponse,
    MembershipRoleRemovalResponse,
    MembershipStatusUpdateRequest,
    PermissionCatalogItem,
    RoleCreateRequest,
    RolePermissionsUpdateRequest,
    RoleResponse,
    RoleUpdateRequest,
)
from app.schemas.audit import AuditLogItemResponse, AuditLogListResponse
from app.services.audit_log import (
    AuditLogAccessAuditError,
    AuditLogNotFoundError,
    AuditLogQueryFilters,
    AuditLogService,
    AuditLogServiceError,
    AuditLogValidationError,
)
from app.services.rbac import AuthorizedPrincipal
from app.services.rbac_governance import (
    AuditRequestContext,
    GovernanceConflictError,
    GovernanceError,
    GovernanceNotFoundError,
    GovernancePermissionDeniedError,
    GovernanceReauthRequiredError,
    GovernanceValidationError,
    RbacGovernanceService,
)

router = APIRouter(prefix="/admin", tags=["admin"])


def _build_audit_context(request: Request) -> AuditRequestContext:
    return AuditRequestContext(
        method=request.method,
        path=request.url.path,
        request_id=_parse_request_id(request),
        ip_address=extract_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
    )


def _raise_http_for_governance_error(exc: GovernanceError) -> HTTPException:
    if isinstance(exc, GovernanceValidationError):
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=exc.detail)
    if isinstance(exc, GovernanceReauthRequiredError):
        return HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=exc.detail,
            headers={"WWW-Authenticate": "Bearer"},
        )
    if isinstance(exc, GovernancePermissionDeniedError):
        return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=exc.detail)
    if isinstance(exc, GovernanceNotFoundError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=exc.detail)
    if isinstance(exc, GovernanceConflictError):
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=exc.detail)
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=exc.detail)


@router.get(
    "/permissions",
    response_model=list[PermissionCatalogItem],
    summary="List central global permission catalogue",
)
async def list_permissions(
    _: Annotated[AuthorizedPrincipal, Depends(require_permissions("administration.role.read"))],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[PermissionCatalogItem]:
    return await RbacGovernanceService.list_permissions(db)


@router.get(
    "/roles",
    response_model=list[RoleResponse],
    summary="List roles and granted permissions for active organisation",
)
async def list_roles(
    authorized: Annotated[
        AuthorizedPrincipal,
        Depends(require_permissions("administration.role.read")),
    ],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[RoleResponse]:
    return await RbacGovernanceService.list_roles(db, authorized=authorized)


@router.post(
    "/roles",
    response_model=RoleResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(enforce_csrf_for_cookie_auth)],
    summary="Create custom role within active organisation",
)
async def create_role(
    request: Request,
    payload: RoleCreateRequest,
    authorized: Annotated[
        AuthorizedPrincipal,
        Depends(require_permissions("administration.role.manage")),
    ],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> RoleResponse:
    try:
        return await RbacGovernanceService.create_role(
            db,
            authorized=authorized,
            payload=payload,
            audit_ctx=_build_audit_context(request),
        )
    except GovernanceError as exc:
        raise _raise_http_for_governance_error(exc) from exc


@router.patch(
    "/roles/{role_id}",
    response_model=RoleResponse,
    dependencies=[Depends(enforce_csrf_for_cookie_auth)],
    summary="Update role metadata or activation state within active organisation",
)
async def update_role(
    request: Request,
    role_id: uuid.UUID,
    payload: RoleUpdateRequest,
    authorized: Annotated[
        AuthorizedPrincipal,
        Depends(require_permissions("administration.role.manage")),
    ],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> RoleResponse:
    try:
        return await RbacGovernanceService.update_role(
            db,
            authorized=authorized,
            role_id=role_id,
            payload=payload,
            audit_ctx=_build_audit_context(request),
        )
    except GovernanceError as exc:
        raise _raise_http_for_governance_error(exc) from exc


@router.put(
    "/roles/{role_id}/permissions",
    response_model=RoleResponse,
    dependencies=[Depends(enforce_csrf_for_cookie_auth)],
    summary="Atomically replace granted permissions for a role in active organisation",
)
async def replace_role_permissions(
    request: Request,
    role_id: uuid.UUID,
    payload: RolePermissionsUpdateRequest,
    authorized: Annotated[
        AuthorizedPrincipal,
        Depends(require_permissions("administration.role.manage")),
    ],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> RoleResponse:
    try:
        return await RbacGovernanceService.replace_role_permissions(
            db,
            authorized=authorized,
            role_id=role_id,
            payload=payload,
            audit_ctx=_build_audit_context(request),
        )
    except GovernanceError as exc:
        raise _raise_http_for_governance_error(exc) from exc


@router.get(
    "/memberships",
    response_model=list[MembershipAdminResponse],
    summary="List memberships and assigned roles for active organisation",
)
async def list_memberships(
    authorized: Annotated[
        AuthorizedPrincipal,
        Depends(require_permissions("administration.membership.read")),
    ],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[MembershipAdminResponse]:
    return await RbacGovernanceService.list_memberships(db, authorized=authorized)


@router.post(
    "/memberships/{membership_id}/roles",
    response_model=MembershipRoleAssignmentResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(enforce_csrf_for_cookie_auth)],
    summary="Assign an active tenant role to an organisation membership",
)
async def assign_role_to_membership(
    request: Request,
    membership_id: uuid.UUID,
    payload: AssignRoleRequest,
    authorized: Annotated[
        AuthorizedPrincipal,
        Depends(require_permissions("administration.membership.manage")),
    ],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> MembershipRoleAssignmentResponse:
    try:
        return await RbacGovernanceService.assign_role_to_membership(
            db,
            authorized=authorized,
            membership_id=membership_id,
            payload=payload,
            audit_ctx=_build_audit_context(request),
        )
    except GovernanceError as exc:
        raise _raise_http_for_governance_error(exc) from exc


@router.delete(
    "/memberships/{membership_id}/roles/{role_id}",
    response_model=MembershipRoleRemovalResponse,
    dependencies=[Depends(enforce_csrf_for_cookie_auth)],
    summary="Remove a role assignment from an organisation membership",
)
async def remove_role_from_membership(
    request: Request,
    membership_id: uuid.UUID,
    role_id: uuid.UUID,
    authorized: Annotated[
        AuthorizedPrincipal,
        Depends(require_permissions("administration.membership.manage")),
    ],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> MembershipRoleRemovalResponse:
    try:
        return await RbacGovernanceService.remove_role_from_membership(
            db,
            authorized=authorized,
            membership_id=membership_id,
            role_id=role_id,
            audit_ctx=_build_audit_context(request),
        )
    except GovernanceError as exc:
        raise _raise_http_for_governance_error(exc) from exc


@router.patch(
    "/memberships/{membership_id}/status",
    response_model=MembershipAdminResponse,
    dependencies=[Depends(enforce_csrf_for_cookie_auth)],
    summary="Transition membership lifecycle status within active organisation",
)
async def update_membership_status(
    request: Request,
    membership_id: uuid.UUID,
    payload: MembershipStatusUpdateRequest,
    authorized: Annotated[
        AuthorizedPrincipal,
        Depends(require_permissions("administration.membership.manage")),
    ],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> MembershipAdminResponse:
    try:
        return await RbacGovernanceService.update_membership_status(
            db,
            authorized=authorized,
            membership_id=membership_id,
            payload=payload,
            audit_ctx=_build_audit_context(request),
        )
    except GovernanceError as exc:
        raise _raise_http_for_governance_error(exc) from exc


def _raise_http_for_audit_error(exc: AuditLogServiceError) -> HTTPException:
    if isinstance(exc, AuditLogValidationError):
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=exc.detail)
    if isinstance(exc, AuditLogNotFoundError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=exc.detail)
    if isinstance(exc, AuditLogAccessAuditError):
        return HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error.",
        )
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=exc.detail)


@router.get(
    "/audit-logs",
    response_model=AuditLogListResponse,
    summary="List read-only audit log entries for active organisation",
)
async def list_audit_logs(
    authorized: Annotated[
        AuthorizedPrincipal,
        Depends(require_permissions("administration.audit_log.read")),
    ],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
    actor_membership_id: uuid.UUID | None = Query(default=None),
    actor_type: Literal["user", "system", "worker"] | None = Query(default=None),
    action: str | None = Query(default=None, min_length=1, max_length=120),
    entity_type: str | None = Query(default=None, min_length=1, max_length=80),
    entity_id: str | None = Query(default=None, min_length=1, max_length=64),
    request_id: uuid.UUID | None = Query(default=None),
    limit: int | None = Query(default=None, ge=1, le=500),
    offset: int = Query(default=0, ge=0, le=1_000_000),
) -> AuditLogListResponse:
    try:
        return await AuditLogService.list_audit_logs(
            db,
            authorized=authorized,
            filters=AuditLogQueryFilters(
                date_from=date_from,
                date_to=date_to,
                actor_membership_id=actor_membership_id,
                actor_type=actor_type,
                action=action,
                entity_type=entity_type,
                entity_id=entity_id,
                request_id=request_id,
                limit=limit,
                offset=offset,
            ),
            settings=settings,
        )
    except AuditLogServiceError as exc:
        raise _raise_http_for_audit_error(exc) from exc


@router.get(
    "/audit-logs/{audit_id}",
    response_model=AuditLogItemResponse,
    summary="Inspect a single audit log entry within active organisation",
)
async def get_audit_log_detail(
    request: Request,
    audit_id: uuid.UUID,
    authorized: Annotated[
        AuthorizedPrincipal,
        Depends(require_permissions("administration.audit_log.read")),
    ],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> AuditLogItemResponse:
    try:
        return await AuditLogService.get_audit_log_detail(
            db,
            authorized=authorized,
            audit_id=audit_id,
            audit_ctx=_build_audit_context(request),
        )
    except AuditLogServiceError as exc:
        raise _raise_http_for_audit_error(exc) from exc
