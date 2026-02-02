"""Tests for Projects API endpoints."""

from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db_session
from app.main import app
from app.schemas.project import ProjectListResponse, ProjectResponse


@pytest.fixture
def mock_db_session() -> MagicMock:
    """Create a mock database session."""
    return MagicMock(spec=AsyncSession)


@pytest.fixture
def mock_project_response() -> ProjectResponse:
    """Create a mock project response."""
    return ProjectResponse(
        id=uuid4(),
        name="Test Project",
        description="A test project",
        archived=False,
        parent_id=None,
        created_at="2024-01-01T00:00:00Z",  # type: ignore[arg-type]
        updated_at="2024-01-01T00:00:00Z",  # type: ignore[arg-type]
    )


@pytest.fixture
def mock_project_list_response(mock_project_response: ProjectResponse) -> ProjectListResponse:
    """Create a mock project list response."""
    return ProjectListResponse(
        items=[mock_project_response],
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
async def test_list_projects_returns_200(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list projects endpoint returns HTTP 200."""
    with (
        pytest.MonkeyPatch.context() as mp,
    ):
        mock_service = AsyncMock()
        mock_service.list_projects.return_value = ProjectListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.projects.ProjectService", lambda db: mock_service)

        response = await test_client.get("/projects/")

        assert response.status_code == 200


@pytest.mark.asyncio
async def test_list_projects_response_structure(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list projects response has correct structure."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_projects.return_value = ProjectListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.projects.ProjectService", lambda db: mock_service)

        response = await test_client.get("/projects/")
        data = response.json()

        assert "items" in data
        assert "total" in data
        assert "offset" in data
        assert "limit" in data


@pytest.mark.asyncio
async def test_list_projects_with_pagination(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list projects respects pagination parameters."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_projects.return_value = ProjectListResponse(
            items=[],
            total=0,
            offset=10,
            limit=5,
        )
        mp.setattr("app.api.projects.ProjectService", lambda db: mock_service)

        response = await test_client.get("/projects/?offset=10&limit=5")

        assert response.status_code == 200
        mock_service.list_projects.assert_called_once_with(offset=10, limit=5)


@pytest.mark.asyncio
async def test_get_project_returns_200(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_project_response: ProjectResponse,
) -> None:
    """Test that get project endpoint returns HTTP 200."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_project.return_value = mock_project_response
        mp.setattr("app.api.projects.ProjectService", lambda db: mock_service)

        response = await test_client.get(f"/projects/{mock_project_response.id}")

        assert response.status_code == 200


@pytest.mark.asyncio
async def test_get_project_not_found_returns_404(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that get project returns 404 when not found."""
    from app.services.project import ProjectNotFoundError

    project_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_project.side_effect = ProjectNotFoundError(project_id)
        mp.setattr("app.api.projects.ProjectService", lambda db: mock_service)

        response = await test_client.get(f"/projects/{project_id}")

        assert response.status_code == 404


@pytest.mark.asyncio
async def test_create_project_returns_201(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_project_response: ProjectResponse,
) -> None:
    """Test that create project endpoint returns HTTP 201."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.create_project.return_value = mock_project_response
        mp.setattr("app.api.projects.ProjectService", lambda db: mock_service)

        response = await test_client.post(
            "/projects/",
            json={"name": "New Project", "description": "A new project"},
        )

        assert response.status_code == 201


@pytest.mark.asyncio
async def test_create_project_validation_error(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that create project returns 400 for invalid data."""
    response = await test_client.post(
        "/projects/",
        json={"name": ""},  # Empty name should fail validation
    )

    # App uses custom validation handler that returns 400
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_update_project_returns_200(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_project_response: ProjectResponse,
) -> None:
    """Test that update project endpoint returns HTTP 200."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.update_project.return_value = mock_project_response
        mp.setattr("app.api.projects.ProjectService", lambda db: mock_service)

        response = await test_client.put(
            f"/projects/{mock_project_response.id}",
            json={"name": "Updated Project"},
        )

        assert response.status_code == 200


@pytest.mark.asyncio
async def test_update_project_not_found_returns_404(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that update project returns 404 when not found."""
    from app.services.project import ProjectNotFoundError

    project_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.update_project.side_effect = ProjectNotFoundError(project_id)
        mp.setattr("app.api.projects.ProjectService", lambda db: mock_service)

        response = await test_client.put(
            f"/projects/{project_id}",
            json={"name": "Updated Project"},
        )

        assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_project_returns_204(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that delete project endpoint returns HTTP 204."""
    project_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.delete_project.return_value = None
        mp.setattr("app.api.projects.ProjectService", lambda db: mock_service)

        response = await test_client.delete(f"/projects/{project_id}")

        assert response.status_code == 204


@pytest.mark.asyncio
async def test_delete_project_not_found_returns_404(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that delete project returns 404 when not found."""
    from app.services.project import ProjectNotFoundError

    project_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.delete_project.side_effect = ProjectNotFoundError(project_id)
        mp.setattr("app.api.projects.ProjectService", lambda db: mock_service)

        response = await test_client.delete(f"/projects/{project_id}")

        assert response.status_code == 404
