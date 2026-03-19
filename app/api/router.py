"""API router configuration."""

from fastapi import APIRouter

from app.api.audio import router as audio_router
from app.api.channels import router as channels_router
from app.api.dashboard import router as dashboard_router
from app.api.export import router as export_router
from app.api.healthcheck import router as healthcheck_router
from app.api.interactions import router as interactions_router
from app.api.projects import router as projects_router
from app.api.quality_control import router as quality_control_router

api_router = APIRouter()
api_router.include_router(healthcheck_router, tags=["Health"])
api_router.include_router(projects_router)
api_router.include_router(channels_router)
api_router.include_router(export_router)
api_router.include_router(interactions_router)
api_router.include_router(dashboard_router)
api_router.include_router(quality_control_router)
api_router.include_router(audio_router)
