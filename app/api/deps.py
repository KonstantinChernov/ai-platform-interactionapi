"""FastAPI dependencies for dependency injection."""

from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends, Request
from minio import Minio
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db.session import get_async_session

# Type alias for DB session dependency
AsyncSessionDep = Annotated[AsyncSession, Depends(get_async_session)]


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Get database session dependency.

    This is a convenience wrapper that can be extended with
    additional logic (e.g., request-scoped caching).
    """
    async for session in get_async_session():
        yield session


# Reusable dependency type
DbSession = Annotated[AsyncSession, Depends(get_db_session)]


def get_minio_client(request: Request) -> Minio:
    """Get MinIO client from application state.

    The client is initialized during application lifespan startup.
    """
    return request.app.state.minio_client  # type: ignore[no-any-return]


MinioClientDep = Annotated[Minio, Depends(get_minio_client)]
