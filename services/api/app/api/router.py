"""Version 1 API router aggregation."""

from fastapi import APIRouter

from app.api.routes import admin, auth, cms, crm, health, public

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(admin.router)
api_router.include_router(public.router)
api_router.include_router(crm.router)
api_router.include_router(cms.router)
