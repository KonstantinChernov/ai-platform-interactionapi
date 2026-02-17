"""FastAPI application entry point."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from minio import Minio

from app.api.errors import register_exception_handlers
from app.api.router import api_router
from app.config import settings
from app.infra.db.session import engine
from app.schemas.common import ErrorResponse


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager.

    Handles startup and shutdown events:
    - Startup: Initialize database connections, MinIO client
    - Shutdown: Dispose database engine and cleanup
    """
    # Startup
    app.state.minio_client = Minio(
        endpoint=settings.minio_endpoint,
        access_key=settings.minio_access_key,
        secret_key=settings.minio_secret_key,
        secure=settings.minio_secure,
    )

    yield

    # Shutdown
    await engine.dispose()


def create_app() -> FastAPI:
    """Application factory.

    Creates and configures the FastAPI application with:
    - OpenAPI documentation
    - Exception handlers
    - CORS middleware
    - API routes
    """
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Interaction API service for AI Platform",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
        responses={
            400: {"description": "Validation Error", "model": ErrorResponse},
            500: {"description": "Internal Server Error", "model": ErrorResponse},
        },
    )

    # Register exception handlers
    register_exception_handlers(app)

    # CORS middleware (configure as needed for production)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"] if settings.debug else [],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Include API routes
    app.include_router(api_router)

    return app


# Application instance
app = create_app()
