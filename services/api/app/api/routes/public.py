"""Public website endpoints for enquiry submission and published CMS reads."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, status
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import _parse_request_id, extract_client_ip
from app.core.config import Settings, get_settings
from app.core.rate_limit import enquiry_rate_limiter
from app.db.session import get_db_session
from app.schemas.cms import CmsInsightResponse, CmsProjectResponse
from app.schemas.enquiry import PublicEnquiryCreate, PublicEnquiryResponse
from app.services.cms import CmsService
from app.services.enquiry import (
    EnquiryConfigError,
    EnquiryError,
    EnquiryService,
    EnquirySpamError,
    EnquiryValidationError,
)

router = APIRouter(prefix="/public", tags=["public"])


async def _parse_enquiry_request(
    request: Request,
    max_attachment_bytes: int,
) -> tuple[PublicEnquiryCreate, tuple[str, str | None, bytes] | None]:
    content_type = (request.headers.get("content-type") or "").lower()
    if "multipart/form-data" in content_type:
        form = await request.form()
        raw_data: dict[str, object] = {}
        attachment_tuple: tuple[str, str | None, bytes] | None = None
        for key, value in form.multi_items():
            if key == "attachment" and isinstance(value, UploadFile):
                if value.filename:
                    content = await value.read(max_attachment_bytes + 1)
                    if len(content) > max_attachment_bytes:
                        raise EnquiryValidationError(
                            f"Attachment exceeds maximum allowed size of {max_attachment_bytes // (1024 * 1024)} MB."
                        )
                    attachment_tuple = (
                        value.filename,
                        value.content_type,
                        content,
                    )
            elif isinstance(value, str):
                raw_data[key] = value
        if "form_rendered_at_ms" in raw_data and isinstance(raw_data["form_rendered_at_ms"], str):
            raw_val = raw_data["form_rendered_at_ms"].strip()
            raw_data["form_rendered_at_ms"] = int(raw_val) if raw_val.isdigit() else None
        payload = PublicEnquiryCreate.model_validate(raw_data)
        return payload, attachment_tuple

    body = await request.json()
    payload = PublicEnquiryCreate.model_validate(body)
    return payload, None


@router.post(
    "/enquiries",
    response_model=PublicEnquiryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit public website enquiry or quote request",
)
async def submit_public_enquiry(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> PublicEnquiryResponse:
    client_ip = extract_client_ip(request)
    allowed, retry_after = await enquiry_rate_limiter.check_and_record(
        [f"enquiry:ip:{client_ip or 'unknown'}"],
        max_attempts=settings.ENQUIRY_RATE_LIMIT_MAX_ATTEMPTS,
        window_seconds=settings.ENQUIRY_RATE_LIMIT_WINDOW_SECONDS,
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many enquiry submissions. Please call +91 98310 62459 or try again shortly.",
            headers={"Retry-After": str(retry_after)},
        )

    try:
        payload, attachment = await _parse_enquiry_request(
            request,
            settings.ENQUIRY_MAX_ATTACHMENT_BYTES,
        )
    except ValidationError as exc:
        first_err = exc.errors()[0] if exc.errors() else {"msg": "Invalid input."}
        loc = ".".join(str(p) for p in first_err.get("loc", ()))
        msg = first_err.get("msg", "Invalid input.")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"{loc}: {msg}" if loc else msg,
        ) from exc
    except EnquiryValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=exc.detail,
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Malformed enquiry payload.",
        ) from exc

    try:
        enquiry, dispatched = await EnquiryService.submit_public_enquiry(
            db,
            payload=payload,
            settings=settings,
            ip_address=client_ip,
            user_agent=request.headers.get("User-Agent"),
            request_id=_parse_request_id(request),
            attachment=attachment,
        )
    except (EnquirySpamError, EnquiryValidationError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=exc.detail,
        ) from exc
    except EnquiryConfigError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=exc.detail,
        ) from exc
    except EnquiryError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=exc.detail,
        ) from exc

    return PublicEnquiryResponse(
        id=enquiry.id,
        reference_code=enquiry.reference_code,
        status="new",
        submitted_at=enquiry.created_at,
        notification_dispatched=dispatched,
        message="Your project enquiry has been logged with AD Graphics & Company.",
    )


@router.get(
    "/projects",
    response_model=list[CmsProjectResponse],
    summary="List published portfolio case studies",
)
async def list_public_projects(
    db: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> list[CmsProjectResponse]:
    rows = await CmsService.list_public_projects(
        db,
        org_code=settings.PUBLIC_ENQUIRY_ORG_CODE,
    )
    return [CmsProjectResponse.model_validate(row) for row in rows]


@router.get(
    "/insights",
    response_model=list[CmsInsightResponse],
    summary="List published technical insights",
)
async def list_public_insights(
    db: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> list[CmsInsightResponse]:
    rows = await CmsService.list_public_insights(
        db,
        org_code=settings.PUBLIC_ENQUIRY_ORG_CODE,
    )
    return [CmsInsightResponse.model_validate(row) for row in rows]
