"""Tests for Projects API endpoints."""

from collections.abc import AsyncGenerator
from typing import Any
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db_session
from app.main import app
from app.schemas.project import (
    INTERACTION_SHORT_RESPONSE_DEFAULT_COLUMNS,
    FilterType,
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


# ==================== Project filters & response_columns Tests (Task 027) ====================


@pytest.fixture
def mock_project_response_with_new_fields() -> ProjectResponse:
    """Create a mock project response with filters and response_columns."""
    from app.schemas.project import FilterConfigItem

    return ProjectResponse(
        id=uuid4(),
        name="Project With Filters",
        description="A project with dynamic filters",
        archived=False,
        parent_id=None,
        filters=[FilterConfigItem(field="status", type=FilterType.SINGLE_SELECT)],
        response_columns=["id", "status", "phone_number", "start_time"],
        created_at="2024-01-01T00:00:00Z",  # type: ignore[arg-type]
        updated_at="2024-01-01T00:00:00Z",  # type: ignore[arg-type]
    )


@pytest.mark.asyncio
async def test_get_project_response_includes_filters_and_response_columns(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_project_response_with_new_fields: ProjectResponse,
) -> None:
    """Test that project response includes filters and response_columns fields."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_project.return_value = mock_project_response_with_new_fields
        mp.setattr("app.api.projects.ProjectService", lambda db: mock_service)

        response = await test_client.get(f"/projects/{mock_project_response_with_new_fields.id}")
        data = response.json()

        assert response.status_code == 200
        assert "filters" in data
        assert data["filters"] is not None
        assert len(data["filters"]) == 1
        assert data["filters"][0] == {"field": "status", "type": "single-select"}
        assert "response_columns" in data
        assert data["response_columns"] == ["id", "status", "phone_number", "start_time"]


@pytest.mark.asyncio
async def test_get_project_response_null_filters_and_response_columns(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_project_response: ProjectResponse,
) -> None:
    """Test that project response has null filters and response_columns by default."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_project.return_value = mock_project_response
        mp.setattr("app.api.projects.ProjectService", lambda db: mock_service)

        response = await test_client.get(f"/projects/{mock_project_response.id}")
        data = response.json()

        assert response.status_code == 200
        assert "filters" in data
        assert data["filters"] is None
        assert "response_columns" in data
        assert data["response_columns"] is None


@pytest.mark.asyncio
async def test_create_project_with_filters_and_response_columns(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_project_response_with_new_fields: ProjectResponse,
) -> None:
    """Test creating a project with filters and response_columns."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.create_project.return_value = mock_project_response_with_new_fields
        mp.setattr("app.api.projects.ProjectService", lambda db: mock_service)

        response = await test_client.post(
            "/projects/",
            json={
                "name": "Project With Filters",
                "filters": [{"field": "status", "type": "single-select"}],
                "response_columns": ["id", "status", "phone_number", "start_time"],
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["filters"] is not None
        assert data["response_columns"] == ["id", "status", "phone_number", "start_time"]


@pytest.mark.asyncio
async def test_update_project_with_filters_and_response_columns(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_project_response_with_new_fields: ProjectResponse,
) -> None:
    """Test updating a project with filters and response_columns."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.update_project.return_value = mock_project_response_with_new_fields
        mp.setattr("app.api.projects.ProjectService", lambda db: mock_service)

        response = await test_client.put(
            f"/projects/{mock_project_response_with_new_fields.id}",
            json={
                "filters": [{"field": "language", "type": "single-select"}],
                "response_columns": ["id", "status"],
            },
        )

        assert response.status_code == 200


@pytest.mark.asyncio
async def test_list_projects_response_includes_filters_and_response_columns(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_project_response_with_new_fields: ProjectResponse,
) -> None:
    """Test that list projects response items include filters and response_columns."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_projects.return_value = ProjectListResponse(
            items=[mock_project_response_with_new_fields],
            total=1,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.projects.ProjectService", lambda db: mock_service)

        response = await test_client.get("/projects/")
        data = response.json()

        assert response.status_code == 200
        assert len(data["items"]) == 1
        item = data["items"][0]
        assert "filters" in item
        assert "response_columns" in item


# ==================== Project Schema Validation Tests (Task 027) ====================


class TestProjectSchemaFiltersValidation:
    """Tests for ProjectBase/ProjectCreate/ProjectUpdate filters field validation."""

    def test_filters_none_accepted(self) -> None:
        """filters=None is accepted (default)."""
        from app.schemas.project import ProjectCreate

        project = ProjectCreate(name="Test")
        assert project.filters is None

    def test_filters_list_of_dicts_accepted(self) -> None:
        """filters as a list of dicts is accepted."""
        from app.schemas.project import ProjectCreate

        filters_data: list[dict[str, Any]] = [
            {"field": "status", "type": "select", "options": ["completed"]},
        ]
        project = ProjectCreate(name="Test", filters=filters_data)
        assert project.filters == filters_data

    def test_filters_empty_list_accepted(self) -> None:
        """filters as an empty list is accepted."""
        from app.schemas.project import ProjectCreate

        project = ProjectCreate(name="Test", filters=[])
        assert project.filters == []

    def test_filters_string_rejected(self) -> None:
        """filters as a plain string is rejected."""
        from pydantic import ValidationError

        from app.schemas.project import ProjectCreate

        with pytest.raises(ValidationError):
            ProjectCreate(name="Test", filters="not a list")  # type: ignore[arg-type]

    def test_filters_int_rejected(self) -> None:
        """filters as an int is rejected."""
        from pydantic import ValidationError

        from app.schemas.project import ProjectCreate

        with pytest.raises(ValidationError):
            ProjectCreate(name="Test", filters=123)  # type: ignore[arg-type]

    def test_filters_dict_rejected(self) -> None:
        """filters as a plain dict (not a list) is rejected."""
        from pydantic import ValidationError

        from app.schemas.project import ProjectCreate

        with pytest.raises(ValidationError):
            ProjectCreate(name="Test", filters={"field": "status"})  # type: ignore[arg-type]

    def test_filters_list_of_non_dicts_rejected(self) -> None:
        """filters as a list of non-dict items is rejected."""
        from pydantic import ValidationError

        from app.schemas.project import ProjectCreate

        with pytest.raises(ValidationError):
            ProjectCreate.model_validate({"name": "Test", "filters": ["a", "b"]})


class TestProjectSchemaResponseColumnsValidation:
    """Tests for ProjectBase/ProjectCreate/ProjectUpdate response_columns field validation."""

    def test_response_columns_none_accepted(self) -> None:
        """response_columns=None is accepted (default)."""
        from app.schemas.project import ProjectCreate

        project = ProjectCreate(name="Test")
        assert project.response_columns is None

    def test_response_columns_list_of_strings_accepted(self) -> None:
        """response_columns as a list of strings is accepted."""
        from app.schemas.project import ProjectCreate

        cols = ["id", "status", "phone_number"]
        project = ProjectCreate(name="Test", response_columns=cols)
        assert project.response_columns == cols

    def test_response_columns_empty_list_accepted(self) -> None:
        """response_columns as an empty list is accepted."""
        from app.schemas.project import ProjectCreate

        project = ProjectCreate(name="Test", response_columns=[])
        assert project.response_columns == []

    def test_response_columns_string_rejected(self) -> None:
        """response_columns as a plain string is rejected."""
        from pydantic import ValidationError

        from app.schemas.project import ProjectCreate

        with pytest.raises(ValidationError):
            ProjectCreate(name="Test", response_columns="not a list")  # type: ignore[arg-type]

    def test_response_columns_int_rejected(self) -> None:
        """response_columns as an int is rejected."""
        from pydantic import ValidationError

        from app.schemas.project import ProjectCreate

        with pytest.raises(ValidationError):
            ProjectCreate(name="Test", response_columns=123)  # type: ignore[arg-type]

    def test_response_columns_list_of_ints_rejected(self) -> None:
        """response_columns as a list of ints is rejected."""
        from pydantic import ValidationError

        from app.schemas.project import ProjectCreate

        with pytest.raises(ValidationError):
            ProjectCreate.model_validate({"name": "Test", "response_columns": [1, 2, 3]})

    def test_response_columns_default_constant_matches_interaction_fields(self) -> None:
        """INTERACTION_SHORT_RESPONSE_DEFAULT_COLUMNS matches InteractionShortResponse fields."""
        from app.schemas.interaction import InteractionShortResponse

        model_fields = set(InteractionShortResponse.model_fields.keys())
        default_fields = set(INTERACTION_SHORT_RESPONSE_DEFAULT_COLUMNS)
        assert default_fields == model_fields


class TestProjectUpdateNewFields:
    """Tests for ProjectUpdate schema with filters and response_columns."""

    def test_update_filters_only(self) -> None:
        """Updating only filters is accepted."""
        from app.schemas.project import ProjectUpdate

        data = ProjectUpdate(filters=[{"field": "status", "type": "select"}])
        dump = data.model_dump(exclude_unset=True)
        assert "filters" in dump
        assert "response_columns" not in dump

    def test_update_response_columns_only(self) -> None:
        """Updating only response_columns is accepted."""
        from app.schemas.project import ProjectUpdate

        data = ProjectUpdate(response_columns=["id", "status"])
        dump = data.model_dump(exclude_unset=True)
        assert "response_columns" in dump
        assert "filters" not in dump

    def test_update_both_new_fields(self) -> None:
        """Updating both filters and response_columns is accepted."""
        from app.schemas.project import ProjectUpdate

        data = ProjectUpdate(
            filters=[{"field": "status", "type": "select"}],
            response_columns=["id", "status"],
        )
        dump = data.model_dump(exclude_unset=True)
        assert "filters" in dump
        assert "response_columns" in dump


# ==================== FilterConfigItem & ProjectResponse.filters Tests (Task 030) ====================


class TestFilterConfigItemSchema:
    """Tests for FilterConfigItem schema validation."""

    def test_valid_filter_config_item(self) -> None:
        from app.schemas.project import FilterConfigItem

        item = FilterConfigItem(field="Date", type=FilterType.DATE_RANGE)
        assert item.field == "Date"
        assert item.type == FilterType.DATE_RANGE

    def test_all_valid_types(self) -> None:
        from app.schemas.project import FilterConfigItem

        for t in FilterType:
            item = FilterConfigItem(field="x", type=t)
            assert item.type == t

    def test_invalid_type_rejected(self) -> None:
        from pydantic import ValidationError

        from app.schemas.project import FilterConfigItem

        with pytest.raises(ValidationError):
            FilterConfigItem(field="x", type="bad-type")  # type: ignore[arg-type]

    def test_missing_field_rejected(self) -> None:
        from pydantic import ValidationError

        from app.schemas.project import FilterConfigItem

        with pytest.raises(ValidationError):
            FilterConfigItem(type=FilterType.DATE)  # type: ignore[call-arg]

    def test_missing_type_rejected(self) -> None:
        from pydantic import ValidationError

        from app.schemas.project import FilterConfigItem

        with pytest.raises(ValidationError):
            FilterConfigItem(field="x")  # type: ignore[call-arg]


class TestProjectResponseFiltersTyped:
    """Tests for ProjectResponse.filters being typed as list[FilterConfigItem]."""

    def test_filters_extracts_field_and_type_only(self) -> None:
        """ProjectResponse.filters strips extra keys like 'source' from JSONB dicts."""
        resp = ProjectResponse.model_validate(
            {
                "id": uuid4(),
                "name": "Test",
                "archived": False,
                "filters": [
                    {"field": "Date", "type": "date-range", "source": "interaction.start_time"},
                    {"field": "Phone", "type": "multi-select", "source": "interaction.phone_number"},
                ],
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-01T00:00:00Z",
            }
        )
        assert resp.filters is not None
        assert len(resp.filters) == 2
        dumped = [f.model_dump() for f in resp.filters]
        assert dumped[0] == {"field": "Date", "type": "date-range"}
        assert dumped[1] == {"field": "Phone", "type": "multi-select"}

    def test_filters_none_stays_none(self) -> None:
        from app.schemas.project import ProjectResponse

        resp = ProjectResponse(
            id=uuid4(),
            name="Test",
            archived=False,
            created_at="2024-01-01T00:00:00Z",  # type: ignore[arg-type]
            updated_at="2024-01-01T00:00:00Z",  # type: ignore[arg-type]
        )
        assert resp.filters is None

    def test_filters_invalid_type_in_list_rejected(self) -> None:
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            ProjectResponse.model_validate(
                {
                    "id": uuid4(),
                    "name": "Test",
                    "archived": False,
                    "filters": [{"field": "x", "type": "invalid-type"}],
                    "created_at": "2024-01-01T00:00:00Z",
                    "updated_at": "2024-01-01T00:00:00Z",
                }
            )

    def test_filters_empty_list_accepted(self) -> None:
        from app.schemas.project import ProjectResponse

        resp = ProjectResponse(
            id=uuid4(),
            name="Test",
            archived=False,
            filters=[],
            created_at="2024-01-01T00:00:00Z",  # type: ignore[arg-type]
            updated_at="2024-01-01T00:00:00Z",  # type: ignore[arg-type]
        )
        assert resp.filters == []


@pytest.mark.asyncio
async def test_get_project_response_filters_typed(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that GET /projects/{id} returns typed filters (field + type only)."""
    from app.schemas.project import FilterConfigItem

    pid = uuid4()
    project_resp = ProjectResponse(
        id=pid,
        name="Typed Filters",
        archived=False,
        filters=[
            FilterConfigItem(field="Date", type=FilterType.DATE_RANGE),
            FilterConfigItem(field="Phone", type=FilterType.MULTI_SELECT),
        ],
        created_at="2024-01-01T00:00:00Z",  # type: ignore[arg-type]
        updated_at="2024-01-01T00:00:00Z",  # type: ignore[arg-type]
    )
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_project.return_value = project_resp
        mp.setattr("app.api.projects.ProjectService", lambda db: mock_service)

        response = await test_client.get(f"/projects/{pid}")
        data = response.json()

    assert response.status_code == 200
    assert data["filters"] is not None
    assert len(data["filters"]) == 2
    assert data["filters"][0] == {"field": "Date", "type": "date-range"}
    assert data["filters"][1] == {"field": "Phone", "type": "multi-select"}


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
