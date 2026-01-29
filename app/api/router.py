"""API router configuration."""

from fastapi import APIRouter

from app.api.healthcheck import router as healthcheck_router

api_router = APIRouter()
api_router.include_router(healthcheck_router, tags=["Health"])
