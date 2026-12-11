"""FastAPI application factory and ASGI entry point."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.api.router import api_router
from app.core.config import get_settings
from app.core.logging import RequestCorrelationMiddleware, configure_logging
from app.db.session import dispose_engine

logger = logging.getLogger("app.api")


class SecurityHeadersMiddleware:
    """Pure ASGI middleware adding strict security and auth cache-control headers."""

    def __init__(self, app: ASGIApp, *, auth_prefix: str) -> None:
        self.app = app
        self._auth_prefix_bytes = auth_prefix.encode("ascii")

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = str(scope.get("path", "")).encode("utf-8")
        is_auth_route = path == self._auth_prefix_bytes or path.startswith(
            self._auth_prefix_bytes + b"/"
        )

        async def send_wrapper(message: Message) -> None:
            if message["type"] == "http.response.start":
                raw_headers = list(message.get("headers") or [])
                present = {k.lower() for k, _ in raw_headers}
                if b"x-content-type-options" not in present:
                    raw_headers.append((b"x-content-type-options", b"nosniff"))
                if b"x-frame-options" not in present:
                    raw_headers.append((b"x-frame-options", b"DENY"))
                if b"referrer-policy" not in present:
                    raw_headers.append(
                        (b"referrer-policy", b"strict-origin-when-cross-origin")
                    )
                if b"permissions-policy" not in present:
                    raw_headers.append(
                        (b"permissions-policy", b"geolocation=(), microphone=(), camera=()")
                    )
                if is_auth_route:
                    raw_headers = [
                        (k, v)
                        for k, v in raw_headers
                        if k.lower() not in {b"cache-control", b"pragma"}
                    ]
                    raw_headers.append((b"cache-control", b"no-store"))
                    raw_headers.append((b"pragma", b"no-cache"))
                message = {**message, "headers": raw_headers}
            await send(message)

        await self.app(scope, receive, send_wrapper)


class UnhandledExceptionMiddleware:
    """Pure ASGI middleware catching unexpected exceptions inside correlation & security layers."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        response_started = False

        async def send_tracking(message: Message) -> None:
            nonlocal response_started
            if message["type"] == "http.response.start":
                response_started = True
            await send(message)

        try:
            await self.app(scope, receive, send_tracking)
        except Exception as exc:
            logger.error(
                "http.request.unhandled_exception",
                extra={
                    "event": "http.request.unhandled_exception",
                    "exception_type": type(exc).__name__,
                    "path": str(scope.get("path", "")),
                },
            )
            if response_started:
                raise
            response = JSONResponse(
                status_code=500,
                content={"detail": "Internal server error."},
            )
            await response(scope, receive, send)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Manage application lifecycle; dispose any open DB pool on shutdown."""
    yield
    await dispose_engine()


def create_app() -> FastAPI:
    """Create and configure the ADX OS FastAPI application."""
    settings = get_settings()
    configure_logging(level=settings.LOG_LEVEL, log_format=settings.LOG_FORMAT)

    expose_docs = settings.ENABLE_API_DOCS and settings.ENVIRONMENT != "production"

    application = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.API_VERSION,
        debug=settings.DEBUG,
        lifespan=lifespan,
        openapi_url=f"{settings.API_V1_PREFIX}/openapi.json" if expose_docs else None,
        docs_url=f"{settings.API_V1_PREFIX}/docs" if expose_docs else None,
        redoc_url=f"{settings.API_V1_PREFIX}/redoc" if expose_docs else None,
    )

    @application.exception_handler(SQLAlchemyError)
    async def handle_database_error(
        request: Request,
        exc: SQLAlchemyError,
    ) -> JSONResponse:
        logger.error(
            "db.operation.failed",
            extra={
                "event": "db.operation.failed",
                "exception_type": type(exc).__name__,
                "path": request.url.path,
            },
        )
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error."},
        )

    if settings.CORS_ORIGINS:
        application.add_middleware(
            CORSMiddleware,
            allow_origins=settings.CORS_ORIGINS,
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
            allow_headers=[
                "Authorization",
                "Content-Type",
                "X-Organisation-ID",
                settings.CSRF_HEADER_NAME,
                "X-Request-ID",
            ],
        )

    application.add_middleware(UnhandledExceptionMiddleware)
    application.add_middleware(
        SecurityHeadersMiddleware,
        auth_prefix=f"{settings.API_V1_PREFIX}/auth",
    )
    # Outermost user middleware so every response (including CORS/errors) gets X-Request-ID
    application.add_middleware(RequestCorrelationMiddleware)

    application.include_router(api_router, prefix=settings.API_V1_PREFIX)
    return application


app = create_app()
