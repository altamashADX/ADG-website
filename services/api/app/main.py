"""FastAPI application factory and ASGI entry point."""

from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import get_settings
from app.db.session import dispose_engine


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Manage application lifecycle; dispose any open DB pool on shutdown."""
    yield
    await dispose_engine()


def create_app() -> FastAPI:
    """Create and configure the ADX OS FastAPI application."""
    settings = get_settings()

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

    @application.middleware("http")
    async def add_security_headers(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault(
            "Referrer-Policy",
            "strict-origin-when-cross-origin",
        )
        response.headers.setdefault(
            "Permissions-Policy",
            "geolocation=(), microphone=(), camera=()",
        )
        if request.url.path.startswith(f"{settings.API_V1_PREFIX}/auth"):
            response.headers["Cache-Control"] = "no-store"
            response.headers["Pragma"] = "no-cache"
        return response

    application.include_router(api_router, prefix=settings.API_V1_PREFIX)
    return application


app = create_app()
