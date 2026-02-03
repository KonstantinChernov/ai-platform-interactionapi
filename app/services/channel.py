"""Channel service layer for business logic."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db.repositories.channel import ChannelRepository
from app.infra.db.repositories.project import ProjectRepository
from app.schemas.channel import ChannelCreate, ChannelListResponse, ChannelResponse, ChannelUpdate


class ChannelNotFoundError(Exception):
    """Raised when channel is not found."""

    def __init__(self, channel_id: UUID) -> None:
        self.channel_id = channel_id
        super().__init__(f"Channel with id {channel_id} not found")


class ProjectNotFoundForChannelError(Exception):
    """Raised when project for channel is not found."""

    def __init__(self, project_id: UUID) -> None:
        self.project_id = project_id
        super().__init__(f"Project with id {project_id} not found")


class ChannelService:
    """Service layer for channel operations."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._repo = ChannelRepository(session)
        self._project_repo = ProjectRepository(session)

    async def get_channel(self, channel_id: UUID) -> ChannelResponse:
        """Get a channel by ID."""
        channel = await self._repo.get_by_id(channel_id)
        if channel is None:
            raise ChannelNotFoundError(channel_id)
        return ChannelResponse.model_validate(channel)

    async def list_channels(
        self,
        offset: int = 0,
        limit: int = 20,
        project_id: UUID | None = None,
    ) -> ChannelListResponse:
        """Get paginated list of channels."""
        channels = await self._repo.get_list(offset=offset, limit=limit, project_id=project_id)
        total = await self._repo.get_total_count(project_id=project_id)
        return ChannelListResponse(
            items=[ChannelResponse.model_validate(c) for c in channels],
            total=total,
            offset=offset,
            limit=limit,
        )

    async def create_channel(self, data: ChannelCreate) -> ChannelResponse:
        """Create a new channel."""
        from app.infra.db.models.channel import Channel

        # Verify project exists
        project = await self._project_repo.get_by_id(data.project_id)
        if project is None:
            raise ProjectNotFoundForChannelError(data.project_id)

        channel: Channel = Channel(
            name=data.name,
            aiph_project=data.aiph_project,
            mapping=data.mapping,
            agent=data.agent,
            script=data.script,
            is_operator=data.is_operator,
            is_test=data.is_test,
            is_active=data.is_active,
            project_id=data.project_id,
        )
        channel = await self._repo.create(channel)
        await self._session.commit()
        return ChannelResponse.model_validate(channel)

    async def update_channel(self, channel_id: UUID, data: ChannelUpdate) -> ChannelResponse:
        """Update an existing channel."""
        channel = await self._repo.get_by_id(channel_id)
        if channel is None:
            raise ChannelNotFoundError(channel_id)

        update_data = data.model_dump(exclude_unset=True)

        # If updating project_id, verify project exists
        if "project_id" in update_data and update_data["project_id"] is not None:
            project = await self._project_repo.get_by_id(update_data["project_id"])
            if project is None:
                raise ProjectNotFoundForChannelError(update_data["project_id"])

        for field, value in update_data.items():
            setattr(channel, field, value)

        channel = await self._repo.update(channel)
        await self._session.commit()
        return ChannelResponse.model_validate(channel)

    async def delete_channel(self, channel_id: UUID) -> None:
        """Delete a channel."""
        channel = await self._repo.get_by_id(channel_id)
        if channel is None:
            raise ChannelNotFoundError(channel_id)
        await self._repo.delete(channel)
        await self._session.commit()
