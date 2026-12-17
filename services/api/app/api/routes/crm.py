"""Authenticated CRM enquiry management endpoints."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    _parse_request_id,
    enforce_csrf_for_cookie_auth,
    extract_client_ip,
    require_permissions,
)
from app.db.session import get_db_session
from app.schemas.enquiry import (
    EnquiryAdminResponse,
    EnquiryAdminUpdateRequest,
    EnquiryListResponse,
    EnquiryStatus,
)
from app.services.enquiry import (
    EnquiryNotFoundError,
    EnquiryService,
    EnquiryValidationError,
)
from app.services.rbac import AuthorizedPrincipal
from app.services.rbac_governance import AuditRequestContext

router = APIRouter(prefix="/crm", tags=["crm"])


def _audit_ctx(request: Request) -> AuditRequestContext:
    return AuditRequestContext(
        method=request.method,
        path=request.url.path,
        request_id=_parse_request_id(request),
        ip_address=extract_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
    )


@router.get(
    "/enquiries",
    response_model=EnquiryListResponse,
    summary="List incoming website and commercial enquiries",
)
async def list_enquiries(
    authorized: Annotated[
        AuthorizedPrincipal,
        Depends(require_permissions("crm.enquiry.read")),
    ],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    status_filter: Annotated[EnquiryStatus | None, Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> EnquiryListResponse:
    rows, total = await EnquiryService.list_enquiries(
        db,
        authorized=authorized,
        status_filter=status_filter,
        limit=limit,
        offset=offset,
    )
    return EnquiryListResponse(
        items=[EnquiryAdminResponse.model_validate(row) for row in rows],
        total=total,
    )


@router.get(
    "/enquiries/{enquiry_id}",
    response_model=EnquiryAdminResponse,
    summary="Get single enquiry dossier",
)
async def get_enquiry(
    enquiry_id: uuid.UUID,
    authorized: Annotated[
        AuthorizedPrincipal,
        Depends(require_permissions("crm.enquiry.read")),
    ],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> EnquiryAdminResponse:
    try:
        row = await EnquiryService.get_enquiry(
            db,
            authorized=authorized,
            enquiry_id=enquiry_id,
        )
    except EnquiryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=exc.detail) from exc
    return EnquiryAdminResponse.model_validate(row)


@router.patch(
    "/enquiries/{enquiry_id}",
    response_model=EnquiryAdminResponse,
    dependencies=[Depends(enforce_csrf_for_cookie_auth)],
    summary="Update enquiry qualification status or notes",
)
async def update_enquiry(
    request: Request,
    enquiry_id: uuid.UUID,
    payload: EnquiryAdminUpdateRequest,
    authorized: Annotated[
        AuthorizedPrincipal,
        Depends(require_permissions("crm.enquiry.update")),
    ],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> EnquiryAdminResponse:
    try:
        row = await EnquiryService.update_enquiry(
            db,
            authorized=authorized,
            enquiry_id=enquiry_id,
            payload=payload,
            audit_ctx=_audit_ctx(request),
        )
    except EnquiryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=exc.detail) from exc
    except EnquiryValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=exc.detail) from exc
    return EnquiryAdminResponse.model_validate(row)
