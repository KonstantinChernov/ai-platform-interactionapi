"""Tests for Channels API endpoints."""

from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db_session
from app.main import app
from app.schemas.channel import ChannelListResponse, ChannelResponse


@pytest.fixture
def mock_db_session() -> MagicMock:
    """Create a mock database session."""
    return MagicMock(spec=AsyncSession)


@pytest.fixture
def mock_channel_response() -> ChannelResponse:
    """Create a mock channel response."""
    return ChannelResponse(
        id=uuid4(),
        name="Test Channel",
        aiph_project=None,
        mapping=None,
        agent=None,
        script=None,
        is_operator=False,
        is_test=False,
        is_active=True,
        project_id=uuid4(),
        created_at="2024-01-01T00:00:00Z",  # type: ignore[arg-type]
        updated_at="2024-01-01T00:00:00Z",  # type: ignore[arg-type]
    )


@pytest.fixture
def mock_channel_list_response(mock_channel_response: ChannelResponse) -> ChannelListResponse:
    """Create a mock channel list response."""
    return ChannelListResponse(
        items=[mock_channel_response],
        total=1,
        offset=0,
        limit=20,
    )


@pytest.fixture
async def test_client(mock_db_session: MagicMock) -> AsyncGenerator[AsyncClient, None]:
    """Create test client with mocked DB session."""

    async def override_get_db_session() -> AsyncGenerator[AsyncSession, None]:
        yield mock_db_session  # type: ignore[misc]

    app.dependency_overrides[get_db_session] = override_get_db_session
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_list_channels_returns_200(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list channels endpoint returns HTTP 200."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_channels.return_value = ChannelListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.channels.ChannelService", lambda db: mock_service)

        response = await test_client.get("/channels/")

        assert response.status_code == 200


@pytest.mark.asyncio
async def test_list_channels_response_structure(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list channels response has correct structure."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_channels.return_value = ChannelListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.channels.ChannelService", lambda db: mock_service)

        response = await test_client.get("/channels/")
        data = response.json()

        assert "items" in data
        assert "total" in data
        assert "offset" in data
        assert "limit" in data


@pytest.mark.asyncio
async def test_list_channels_with_pagination(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list channels respects pagination parameters."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_channels.return_value = ChannelListResponse(
            items=[],
            total=0,
            offset=10,
            limit=5,
        )
        mp.setattr("app.api.channels.ChannelService", lambda db: mock_service)

        response = await test_client.get("/channels/?offset=10&limit=5")

        assert response.status_code == 200
        mock_service.list_channels.assert_called_once_with(offset=10, limit=5, project_id=None)


@pytest.mark.asyncio
async def test_list_channels_with_project_filter(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list channels respects project_id filter."""
    project_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_channels.return_value = ChannelListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.channels.ChannelService", lambda db: mock_service)

        response = await test_client.get(f"/channels/?project_id={project_id}")

        assert response.status_code == 200
        mock_service.list_channels.assert_called_once_with(offset=0, limit=20, project_id=project_id)


@pytest.mark.asyncio
async def test_get_channel_returns_200(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_channel_response: ChannelResponse,
) -> None:
    """Test that get channel endpoint returns HTTP 200."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_channel.return_value = mock_channel_response
        mp.setattr("app.api.channels.ChannelService", lambda db: mock_service)

        response = await test_client.get(f"/channels/{mock_channel_response.id}")

        assert response.status_code == 200


@pytest.mark.asyncio
async def test_get_channel_not_found_returns_404(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that get channel returns 404 when not found."""
    from app.services.channel import ChannelNotFoundError

    channel_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_channel.side_effect = ChannelNotFoundError(channel_id)
        mp.setattr("app.api.channels.ChannelService", lambda db: mock_service)

        response = await test_client.get(f"/channels/{channel_id}")

        assert response.status_code == 404


@pytest.mark.asyncio
async def test_create_channel_returns_201(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_channel_response: ChannelResponse,
) -> None:
    """Test that create channel endpoint returns HTTP 201."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.create_channel.return_value = mock_channel_response
        mp.setattr("app.api.channels.ChannelService", lambda db: mock_service)

        response = await test_client.post(
            "/channels/",
            json={"name": "New Channel", "project_id": str(mock_channel_response.project_id)},
        )

        assert response.status_code == 201


@pytest.mark.asyncio
async def test_create_channel_validation_error(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that create channel returns 400 for invalid data."""
    response = await test_client.post(
        "/channels/",
        json={"name": ""},  # Empty name and missing project_id should fail validation
    )

    # App uses custom validation handler that returns 400
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_create_channel_project_not_found(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that create channel returns 404 when project not found."""
    from app.services.channel import ProjectNotFoundForChannelError

    project_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.create_channel.side_effect = ProjectNotFoundForChannelError(project_id)
        mp.setattr("app.api.channels.ChannelService", lambda db: mock_service)

        response = await test_client.post(
            "/channels/",
            json={"name": "New Channel", "project_id": str(project_id)},
        )

        assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_channel_returns_200(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_channel_response: ChannelResponse,
) -> None:
    """Test that update channel endpoint returns HTTP 200."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.update_channel.return_value = mock_channel_response
        mp.setattr("app.api.channels.ChannelService", lambda db: mock_service)

        response = await test_client.put(
            f"/channels/{mock_channel_response.id}",
            json={"name": "Updated Channel"},
        )

        assert response.status_code == 200


@pytest.mark.asyncio
async def test_update_channel_not_found_returns_404(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that update channel returns 404 when not found."""
    from app.services.channel import ChannelNotFoundError

    channel_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.update_channel.side_effect = ChannelNotFoundError(channel_id)
        mp.setattr("app.api.channels.ChannelService", lambda db: mock_service)

        response = await test_client.put(
            f"/channels/{channel_id}",
            json={"name": "Updated Channel"},
        )

        assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_channel_returns_204(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that delete channel endpoint returns HTTP 204."""
    channel_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.delete_channel.return_value = None
        mp.setattr("app.api.channels.ChannelService", lambda db: mock_service)

        response = await test_client.delete(f"/channels/{channel_id}")

        assert response.status_code == 204


@pytest.mark.asyncio
async def test_delete_channel_not_found_returns_404(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that delete channel returns 404 when not found."""
    from app.services.channel import ChannelNotFoundError

    channel_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.delete_channel.side_effect = ChannelNotFoundError(channel_id)
        mp.setattr("app.api.channels.ChannelService", lambda db: mock_service)

        response = await test_client.delete(f"/channels/{channel_id}")

        assert response.status_code == 404
