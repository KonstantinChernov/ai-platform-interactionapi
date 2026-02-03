"""Channel repository for database operations."""

from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

if TYPE_CHECKING:
    from app.infra.db.models.channel import Channel


class ChannelRepository:
    """Repository for Channel CRUD operations."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    def _get_model(self) -> type["Channel"]:
        """Lazy import to avoid circular imports."""
        from app.infra.db.models.channel import Channel

        return Channel

    async def get_by_id(self, channel_id: UUID) -> "Channel | None":
        """Get channel by ID."""
        model = self._get_model()
        result: Any = await self._session.execute(select(model).where(model.id == channel_id))
        row: Channel | None = result.scalar_one_or_none()
        return row

    async def get_list(
        self,
        offset: int = 0,
        limit: int = 20,
        project_id: UUID | None = None,
    ) -> "list[Channel]":
        """Get paginated list of channels, optionally filtered by project_id."""
        model = self._get_model()
        query: Any = select(model).order_by(model.created_at.desc())
        if project_id is not None:
            query = query.where(model.project_id == project_id)
        query = query.offset(offset).limit(limit)
        result: Any = await self._session.execute(query)
        return list(result.scalars().all())

    async def get_total_count(self, project_id: UUID | None = None) -> int:
        """Get total count of channels, optionally filtered by project_id."""
        model = self._get_model()
        query: Any = select(func.count()).select_from(model)
        if project_id is not None:
            query = query.where(model.project_id == project_id)
        result: Any = await self._session.execute(query)
        return int(result.scalar_one())

    async def create(self, channel: "Channel") -> "Channel":
        """Create a new channel."""
        self._session.add(channel)
        await self._session.flush()
        await self._session.refresh(channel)
        return channel

    async def update(self, channel: "Channel") -> "Channel":
        """Update an existing channel."""
        await self._session.flush()
        await self._session.refresh(channel)
        return channel

    async def delete(self, channel: "Channel") -> None:
        """Delete a channel."""
        await self._session.delete(channel)
        await self._session.flush()
