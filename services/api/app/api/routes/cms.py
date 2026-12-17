"""Authenticated CMS administration endpoints for portfolio, insights, and SEO."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    _parse_request_id,
    enforce_csrf_for_cookie_auth,
    extract_client_ip,
    require_permissions,
)
from app.db.session import get_db_session
from app.schemas.cms import (
    CmsInsightResponse,
    CmsInsightUpsertRequest,
    CmsProjectResponse,
    CmsProjectUpsertRequest,
    CmsServiceOverrideResponse,
    CmsServiceOverrideUpsertRequest,
)
from app.services.cms import CmsService
from app.services.rbac import AuthorizedPrincipal
from app.services.rbac_governance import AuditRequestContext

router = APIRouter(prefix="/cms", tags=["cms"])


def _audit_ctx(request: Request) -> AuditRequestContext:
    return AuditRequestContext(
        method=request.method,
        path=request.url.path,
        request_id=_parse_request_id(request),
        ip_address=extract_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
    )


@router.get(
    "/projects",
    response_model=list[CmsProjectResponse],
    summary="List all CMS portfolio projects",
)
async def list_cms_projects(
    authorized: Annotated[
        AuthorizedPrincipal,
        Depends(require_permissions("administration.organisation.read")),
    ],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[CmsProjectResponse]:
    rows = await CmsService.list_admin_projects(db, authorized=authorized)
    return [CmsProjectResponse.model_validate(r) for r in rows]


@router.put(
    "/projects",
    response_model=CmsProjectResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(enforce_csrf_for_cookie_auth)],
    summary="Create or update a CMS portfolio project",
)
async def upsert_cms_project(
    request: Request,
    payload: CmsProjectUpsertRequest,
    authorized: Annotated[
        AuthorizedPrincipal,
        Depends(require_permissions("administration.organisation.update")),
    ],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> CmsProjectResponse:
    row = await CmsService.upsert_project(
        db,
        authorized=authorized,
        payload=payload,
        audit_ctx=_audit_ctx(request),
    )
    return CmsProjectResponse.model_validate(row)


@router.get(
    "/insights",
    response_model=list[CmsInsightResponse],
    summary="List all CMS technical insights",
)
async def list_cms_insights(
    authorized: Annotated[
        AuthorizedPrincipal,
        Depends(require_permissions("administration.organisation.read")),
    ],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[CmsInsightResponse]:
    rows = await CmsService.list_admin_insights(db, authorized=authorized)
    return [CmsInsightResponse.model_validate(r) for r in rows]


@router.put(
    "/insights",
    response_model=CmsInsightResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(enforce_csrf_for_cookie_auth)],
    summary="Create or update a CMS technical insight",
)
async def upsert_cms_insight(
    request: Request,
    payload: CmsInsightUpsertRequest,
    authorized: Annotated[
        AuthorizedPrincipal,
        Depends(require_permissions("administration.organisation.update")),
    ],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> CmsInsightResponse:
    row = await CmsService.upsert_insight(
        db,
        authorized=authorized,
        payload=payload,
        audit_ctx=_audit_ctx(request),
    )
    return CmsInsightResponse.model_validate(row)


@router.get(
    "/services",
    response_model=list[CmsServiceOverrideResponse],
    summary="List CMS service SEO metadata overrides",
)
async def list_cms_services(
    authorized: Annotated[
        AuthorizedPrincipal,
        Depends(require_permissions("administration.organisation.read")),
    ],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[CmsServiceOverrideResponse]:
    rows = await CmsService.list_admin_services(db, authorized=authorized)
    return [CmsServiceOverrideResponse.model_validate(r) for r in rows]


@router.put(
    "/services",
    response_model=CmsServiceOverrideResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(enforce_csrf_for_cookie_auth)],
    summary="Create or update CMS service SEO metadata override",
)
async def upsert_cms_service(
    request: Request,
    payload: CmsServiceOverrideUpsertRequest,
    authorized: Annotated[
        AuthorizedPrincipal,
        Depends(require_permissions("administration.organisation.update")),
    ],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> CmsServiceOverrideResponse:
    row = await CmsService.upsert_service_override(
        db,
        authorized=authorized,
        payload=payload,
        audit_ctx=_audit_ctx(request),
    )
    return CmsServiceOverrideResponse.model_validate(row)
