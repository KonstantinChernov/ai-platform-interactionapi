"""Health check endpoint."""

from fastapi import APIRouter

from app.config import settings
from app.schemas.common import ErrorResponse, HealthCheckResponse

router = APIRouter()


@router.get(
    "/healthcheck",
    response_model=HealthCheckResponse,
    responses={
        200: {
            "description": "Service is healthy",
            "model": HealthCheckResponse,
        },
        500: {
            "description": "Internal server error",
            "model": ErrorResponse,
        },
    },
    summary="Health Check",
    description="Returns the health status of the service.",
)
async def healthcheck() -> HealthCheckResponse:
    """Check service health.

    Returns basic service information including status, version, and service name.
    """
    return HealthCheckResponse(
        status="ok",
        version=settings.app_version,
        service="ai-platform-interactionapi",
    )
