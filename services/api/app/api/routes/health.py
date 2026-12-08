"""Health check endpoint."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Service health check",
    description="Returns service identity, API version, and operational status.",
)
async def get_health(
    settings: Annotated[Settings, Depends(get_settings)],
) -> HealthResponse:
    """Return basic service health metadata."""
    return HealthResponse(
        status="ok",
        service=settings.SERVICE_NAME,
        version=settings.API_VERSION,
        environment=settings.ENVIRONMENT,
    )
