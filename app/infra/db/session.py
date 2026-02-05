"""Async database session and engine configuration."""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import settings

# Import all models to register them with SQLAlchemy mapper
# This must happen before any database operations
from app.infra.db.models.project import Project as Project  # noqa: F401
from app.infra.db.models.channel import Channel as Channel  # noqa: F401
from app.infra.db.models.interaction import Interaction as Interaction  # noqa: F401
from app.infra.db.models.message import Message as Message  # noqa: F401
from app.infra.db.models.deltam_meta import DeltamMeta as DeltamMeta  # noqa: F401
from app.infra.db.models.genesys_meta import GenesysMeta as GenesysMeta  # noqa: F401
from app.infra.db.models.llm_meta import LlmMeta as LlmMeta  # noqa: F401
from app.infra.db.models.quality_control import InteractionQualityControl as InteractionQualityControl  # noqa: F401
from app.infra.db.models.rasa_meta import RasaMeta as RasaMeta  # noqa: F401

# Create async engine
engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
)

# Session factory
async_session_factory = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    """Dependency that yields an async database session.

    Usage in FastAPI:
        @router.get("/items")
        async def get_items(db: AsyncSession = Depends(get_async_session)):
            ...
    """
    async with async_session_factory() as session:
        try:
            yield session
        finally:
            await session.close()
