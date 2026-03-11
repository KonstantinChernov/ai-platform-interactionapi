"""Tests for Projects API endpoints."""

from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db_session
from app.main import app
from app.schemas.project import (
    ProjectListResponse,
    ProjectResponse,
)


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
        yield mock_db_session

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


@pytest.mark.asyncio
async def test_get_project_response_no_filters_or_response_columns_in_schema(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_project_response: ProjectResponse,
) -> None:
    """Test that project response does not include filters or response_columns fields."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_project.return_value = mock_project_response
        mp.setattr("app.api.projects.ProjectService", lambda db: mock_service)

        response = await test_client.get(f"/projects/{mock_project_response.id}")
        data = response.json()

        assert response.status_code == 200
        assert "filters" not in data
        assert "response_columns" not in data


# ==================== Project Feature Flags Tests (Task 033 / AIPL-310) ====================


class TestIsCollectionProject:
    """Tests for ProjectService._is_collection_project static method."""

    def _make_channel(self, name: str) -> MagicMock:
        ch = MagicMock()
        ch.name = name
        return ch

    def test_no_channels_returns_false(self) -> None:
        from app.services.project import ProjectService

        assert ProjectService._is_collection_project([]) is False

    def test_none_channels_returns_false(self) -> None:
        from app.services.project import ProjectService

        assert ProjectService._is_collection_project(None) is False

    def test_channel_with_collection_returns_true(self) -> None:
        from app.services.project import ProjectService

        channels = [self._make_channel("my-collection-bot")]
        assert ProjectService._is_collection_project(channels) is True

    def test_channel_with_collection_uppercase_returns_true(self) -> None:
        from app.services.project import ProjectService

        channels = [self._make_channel("COLLECTION")]
        assert ProjectService._is_collection_project(channels) is True

    def test_channel_with_collection_mixed_case_returns_true(self) -> None:
        from app.services.project import ProjectService

        channels = [self._make_channel("Collection")]
        assert ProjectService._is_collection_project(channels) is True

    def test_channel_without_collection_returns_false(self) -> None:
        from app.services.project import ProjectService

        channels = [self._make_channel("main-bot"), self._make_channel("test-channel")]
        assert ProjectService._is_collection_project(channels) is False

    def test_mixed_channels_one_has_collection_returns_true(self) -> None:
        from app.services.project import ProjectService

        channels = [
            self._make_channel("main-bot"),
            self._make_channel("my-collection-channel"),
            self._make_channel("another-bot"),
        ]
        assert ProjectService._is_collection_project(channels) is True

    def test_collection_as_substring_returns_true(self) -> None:
        from app.services.project import ProjectService

        channels = [self._make_channel("precollection-data")]
        assert ProjectService._is_collection_project(channels) is True


class TestProjectResponseFeatureFlags:
    """Tests for has_quality_control and has_annotations in ProjectResponse."""

    def test_defaults_to_false(self) -> None:
        resp = ProjectResponse(
            id=uuid4(),
            name="Test",
            archived=False,
            created_at="2024-01-01T00:00:00Z",  # type: ignore[arg-type]
            updated_at="2024-01-01T00:00:00Z",  # type: ignore[arg-type]
        )
        assert resp.has_quality_control is False
        assert resp.has_annotations is False

    def test_can_set_to_true(self) -> None:
        resp = ProjectResponse(
            id=uuid4(),
            name="Test",
            archived=False,
            has_quality_control=True,
            has_annotations=True,
            created_at="2024-01-01T00:00:00Z",  # type: ignore[arg-type]
            updated_at="2024-01-01T00:00:00Z",  # type: ignore[arg-type]
        )
        assert resp.has_quality_control is True
        assert resp.has_annotations is True

    def test_flags_in_json_output(self) -> None:
        resp = ProjectResponse(
            id=uuid4(),
            name="Test",
            archived=False,
            has_quality_control=True,
            has_annotations=False,
            created_at="2024-01-01T00:00:00Z",  # type: ignore[arg-type]
            updated_at="2024-01-01T00:00:00Z",  # type: ignore[arg-type]
        )
        data = resp.model_dump()
        assert data["has_quality_control"] is True
        assert data["has_annotations"] is False


class TestProjectShortResponseFeatureFlags:
    """Tests for has_quality_control and has_annotations in ProjectShortResponse."""

    def test_defaults_to_false(self) -> None:
        from app.schemas.interaction import ProjectShortResponse

        resp = ProjectShortResponse(id=uuid4(), name="Test")
        assert resp.has_quality_control is False
        assert resp.has_annotations is False

    def test_can_set_to_true(self) -> None:
        from app.schemas.interaction import ProjectShortResponse

        resp = ProjectShortResponse(
            id=uuid4(),
            name="Test",
            has_quality_control=True,
            has_annotations=True,
        )
        assert resp.has_quality_control is True
        assert resp.has_annotations is True


@pytest.mark.asyncio
async def test_get_project_response_includes_feature_flags_false(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that project response includes has_quality_control and has_annotations as false."""
    resp = ProjectResponse(
        id=uuid4(),
        name="Non-Collection Project",
        archived=False,
        has_quality_control=False,
        has_annotations=False,
        created_at="2024-01-01T00:00:00Z",  # type: ignore[arg-type]
        updated_at="2024-01-01T00:00:00Z",  # type: ignore[arg-type]
    )
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_project.return_value = resp
        mp.setattr("app.api.projects.ProjectService", lambda db: mock_service)

        response = await test_client.get(f"/projects/{resp.id}")
        data = response.json()

    assert response.status_code == 200
    assert data["has_quality_control"] is False
    assert data["has_annotations"] is False


@pytest.mark.asyncio
async def test_get_project_response_includes_feature_flags_true(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that project response includes has_quality_control and has_annotations as true."""
    resp = ProjectResponse(
        id=uuid4(),
        name="Collection Project",
        archived=False,
        has_quality_control=True,
        has_annotations=True,
        created_at="2024-01-01T00:00:00Z",  # type: ignore[arg-type]
        updated_at="2024-01-01T00:00:00Z",  # type: ignore[arg-type]
    )
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_project.return_value = resp
        mp.setattr("app.api.projects.ProjectService", lambda db: mock_service)

        response = await test_client.get(f"/projects/{resp.id}")
        data = response.json()

    assert response.status_code == 200
    assert data["has_quality_control"] is True
    assert data["has_annotations"] is True


@pytest.mark.asyncio
async def test_list_projects_response_includes_feature_flags(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list projects response items include feature flags."""
    collection_resp = ProjectResponse(
        id=uuid4(),
        name="Collection Project",
        archived=False,
        has_quality_control=True,
        has_annotations=True,
        created_at="2024-01-01T00:00:00Z",  # type: ignore[arg-type]
        updated_at="2024-01-01T00:00:00Z",  # type: ignore[arg-type]
    )
    non_collection_resp = ProjectResponse(
        id=uuid4(),
        name="Regular Project",
        archived=False,
        has_quality_control=False,
        has_annotations=False,
        created_at="2024-01-01T00:00:00Z",  # type: ignore[arg-type]
        updated_at="2024-01-01T00:00:00Z",  # type: ignore[arg-type]
    )
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_projects.return_value = ProjectListResponse(
            items=[collection_resp, non_collection_resp],
            total=2,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.projects.ProjectService", lambda db: mock_service)

        response = await test_client.get("/projects/")
        data = response.json()

    assert response.status_code == 200
    assert len(data["items"]) == 2
    assert data["items"][0]["has_quality_control"] is True
    assert data["items"][0]["has_annotations"] is True
    assert data["items"][1]["has_quality_control"] is False
    assert data["items"][1]["has_annotations"] is False
