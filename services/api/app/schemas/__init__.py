"""Shared Pydantic response and request schemas."""

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Health check response payload."""

    status: str
    service: str
    version: str
    environment: str


__all__ = ["HealthResponse"]
