"""API layer - FastAPI routes and dependencies."""

from fastapi import APIRouter

from app.api.healthcheck import router as healthcheck_router

# Main API router
api_router = APIRouter()
api_router.include_router(healthcheck_router, tags=["Health"])

__all__ = ["api_router"]
