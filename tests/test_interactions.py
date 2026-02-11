"""Tests for Interactions API endpoints."""

from collections.abc import AsyncGenerator
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db_session
from app.infra.db.models.enums import DialogType, EntityType, SourceType, SpeakerRole
from app.main import app
from app.schemas.interaction import (
    ChannelShortResponse,
    DeltamMetaResponse,
    GenesysMetaResponse,
    InteractionListResponse,
    InteractionShortResponse,
    LlmInteractionDetailResponse,
    LlmMetaResponse,
    MessageResponse,
    ProjectShortResponse,
    RasaInteractionDetailResponse,
    RasaMetaResponse,
)


@pytest.fixture
def mock_db_session() -> MagicMock:
    """Create a mock database session."""
    return MagicMock(spec=AsyncSession)


@pytest.fixture
def mock_interaction_short_response() -> InteractionShortResponse:
    """Create a mock interaction short response."""
    return InteractionShortResponse(
        id=uuid4(),
        type=EntityType.VOICE,
        source=SourceType.ROBOT,
        status="completed",
        start_time=datetime(2024, 1, 1, 10, 0, 0),
        end_time=datetime(2024, 1, 1, 10, 5, 0),
        duration=300,
        phone_number="+1234567890",
        result_call="success",
        project_id=uuid4(),
        channel_id=uuid4(),
        created_at=datetime(2024, 1, 1, 10, 0, 0),
    )


@pytest.fixture
def mock_rasa_interaction_detail_response() -> RasaInteractionDetailResponse:
    """Create a mock RASA interaction detail response."""
    project_id = uuid4()
    channel_id = uuid4()
    return RasaInteractionDetailResponse(
        id=uuid4(),
        type=EntityType.VOICE,
        source=SourceType.ROBOT,
        dialog_type="RASA",
        crm_type=None,
        project_id=project_id,
        channel_id=channel_id,
        aiph_call_id="call-123",
        aiph_rps_id=None,
        aiph_rasa_id="rasa-123",
        aiph_scenario_path=None,
        aiph_channel=None,
        status="completed",
        meta_data=None,
        metric_steps=None,
        events=None,
        start_time=datetime(2024, 1, 1, 10, 0, 0),
        end_time=datetime(2024, 1, 1, 10, 5, 0),
        audio_url=None,
        hangup_reason=None,
        result_call="success",
        duration=300,
        phone_number="+1234567890",
        payload_name=None,
        is_interrupted=False,
        is_fallback=False,
        is_empty=False,
        is_problem=False,
        is_error=False,
        error_type=None,
        error_message=None,
        created_at=datetime(2024, 1, 1, 10, 0, 0),
        updated_at=datetime(2024, 1, 1, 10, 0, 0),
        rating=None,
        feedback=None,
        feedback_created_at=datetime(2024, 1, 1, 10, 0, 0),
        feedback_updated_at=datetime(2024, 1, 1, 10, 0, 0),
        messages=[],
        quality_control=None,
        project=ProjectShortResponse(id=project_id, name="Test Project"),
        channel=ChannelShortResponse(id=channel_id, name="Test Channel"),
        deltam_meta=None,
        genesys_meta=None,
        rasa_meta=RasaMetaResponse(
            id=1,
            rasa_steps={"step1": "value1"},
            created_at=datetime(2024, 1, 1, 10, 0, 0),
            updated_at=datetime(2024, 1, 1, 10, 0, 0),
        ),
    )


@pytest.fixture
def mock_rasa_interaction_with_deltam_meta() -> RasaInteractionDetailResponse:
    """Create a mock RASA interaction detail response with DeltaM CRM meta."""
    project_id = uuid4()
    channel_id = uuid4()
    return RasaInteractionDetailResponse(
        id=uuid4(),
        type=EntityType.VOICE,
        source=SourceType.ROBOT,
        dialog_type="RASA",
        crm_type="DELTAM",
        project_id=project_id,
        channel_id=channel_id,
        aiph_call_id="call-123",
        aiph_rps_id=None,
        aiph_rasa_id="rasa-123",
        aiph_scenario_path=None,
        aiph_channel=None,
        status="completed",
        meta_data=None,
        metric_steps=None,
        events=None,
        start_time=datetime(2024, 1, 1, 10, 0, 0),
        end_time=datetime(2024, 1, 1, 10, 5, 0),
        audio_url=None,
        hangup_reason=None,
        result_call="success",
        duration=300,
        phone_number="+1234567890",
        payload_name=None,
        is_interrupted=False,
        is_fallback=False,
        is_empty=False,
        is_problem=False,
        is_error=False,
        error_type=None,
        error_message=None,
        created_at=datetime(2024, 1, 1, 10, 0, 0),
        updated_at=datetime(2024, 1, 1, 10, 0, 0),
        rating=None,
        feedback=None,
        feedback_created_at=datetime(2024, 1, 1, 10, 0, 0),
        feedback_updated_at=datetime(2024, 1, 1, 10, 0, 0),
        messages=[],
        quality_control=None,
        project=ProjectShortResponse(id=project_id, name="Test Project"),
        channel=ChannelShortResponse(id=channel_id, name="Test Channel"),
        deltam_meta=DeltamMetaResponse(
            id=1,
            loan_id="LOAN-123",
            loan_name="Test Loan",
            loan_sum="10000",
            created_at=datetime(2024, 1, 1, 10, 0, 0),
            updated_at=datetime(2024, 1, 1, 10, 0, 0),
        ),
        genesys_meta=None,
        rasa_meta=RasaMetaResponse(
            id=1,
            rasa_steps={"step1": "value1"},
            created_at=datetime(2024, 1, 1, 10, 0, 0),
            updated_at=datetime(2024, 1, 1, 10, 0, 0),
        ),
    )


@pytest.fixture
def mock_llm_interaction_detail_response() -> LlmInteractionDetailResponse:
    """Create a mock LLM interaction detail response."""
    project_id = uuid4()
    channel_id = uuid4()
    return LlmInteractionDetailResponse(
        id=uuid4(),
        type=EntityType.CHAT,
        source=SourceType.ROBOT,
        dialog_type="LLM",
        crm_type=None,
        project_id=project_id,
        channel_id=channel_id,
        aiph_call_id="call-456",
        aiph_rps_id=None,
        aiph_rasa_id=None,
        aiph_scenario_path=None,
        aiph_channel=None,
        status="completed",
        meta_data=None,
        metric_steps=None,
        events=None,
        start_time=datetime(2024, 1, 1, 11, 0, 0),
        end_time=datetime(2024, 1, 1, 11, 10, 0),
        audio_url=None,
        hangup_reason=None,
        result_call="success",
        duration=600,
        phone_number="+0987654321",
        payload_name=None,
        is_interrupted=False,
        is_fallback=False,
        is_empty=False,
        is_problem=False,
        is_error=False,
        error_type=None,
        error_message=None,
        created_at=datetime(2024, 1, 1, 11, 0, 0),
        updated_at=datetime(2024, 1, 1, 11, 0, 0),
        rating=None,
        feedback=None,
        feedback_created_at=datetime(2024, 1, 1, 11, 0, 0),
        feedback_updated_at=datetime(2024, 1, 1, 11, 0, 0),
        messages=[],
        quality_control=None,
        project=ProjectShortResponse(id=project_id, name="Test Project"),
        channel=ChannelShortResponse(id=channel_id, name="Test Channel"),
        deltam_meta=None,
        genesys_meta=None,
        llm_meta=LlmMetaResponse(
            id=1,
            is_autoban=False,
            is_autocensor=True,
            created_at=datetime(2024, 1, 1, 11, 0, 0),
            updated_at=datetime(2024, 1, 1, 11, 0, 0),
        ),
    )


@pytest.fixture
def mock_llm_interaction_with_genesys_meta() -> LlmInteractionDetailResponse:
    """Create a mock LLM interaction detail response with Genesys CRM meta."""
    project_id = uuid4()
    channel_id = uuid4()
    return LlmInteractionDetailResponse(
        id=uuid4(),
        type=EntityType.CHAT,
        source=SourceType.ROBOT,
        dialog_type="LLM",
        crm_type="GENESYS",
        project_id=project_id,
        channel_id=channel_id,
        aiph_call_id="call-456",
        aiph_rps_id=None,
        aiph_rasa_id=None,
        aiph_scenario_path=None,
        aiph_channel=None,
        status="completed",
        meta_data=None,
        metric_steps=None,
        events=None,
        start_time=datetime(2024, 1, 1, 11, 0, 0),
        end_time=datetime(2024, 1, 1, 11, 10, 0),
        audio_url=None,
        hangup_reason=None,
        result_call="success",
        duration=600,
        phone_number="+0987654321",
        payload_name=None,
        is_interrupted=False,
        is_fallback=False,
        is_empty=False,
        is_problem=False,
        is_error=False,
        error_type=None,
        error_message=None,
        created_at=datetime(2024, 1, 1, 11, 0, 0),
        updated_at=datetime(2024, 1, 1, 11, 0, 0),
        rating=None,
        feedback=None,
        feedback_created_at=datetime(2024, 1, 1, 11, 0, 0),
        feedback_updated_at=datetime(2024, 1, 1, 11, 0, 0),
        messages=[],
        quality_control=None,
        project=ProjectShortResponse(id=project_id, name="Test Project"),
        channel=ChannelShortResponse(id=channel_id, name="Test Channel"),
        deltam_meta=None,
        genesys_meta=GenesysMetaResponse(
            id=1,
            genesys_id="GEN-123",
            genesys_name="Test Genesys",
            genesys_campaign="Campaign-1",
            genesys_call_uuid="uuid-123",
            created_at=datetime(2024, 1, 1, 11, 0, 0),
            updated_at=datetime(2024, 1, 1, 11, 0, 0),
        ),
        llm_meta=LlmMetaResponse(
            id=1,
            is_autoban=False,
            is_autocensor=True,
            created_at=datetime(2024, 1, 1, 11, 0, 0),
            updated_at=datetime(2024, 1, 1, 11, 0, 0),
        ),
    )


@pytest.fixture
def mock_interaction_list_response(
    mock_interaction_short_response: InteractionShortResponse,
) -> InteractionListResponse:
    """Create a mock interaction list response."""
    return InteractionListResponse(
        items=[mock_interaction_short_response],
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


# ==================== RASA Interactions Tests ====================


@pytest.mark.asyncio
async def test_list_rasa_interactions_returns_200(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list RASA interactions endpoint returns HTTP 200."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_rasa_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions/rasa")

        assert response.status_code == 200


@pytest.mark.asyncio
async def test_list_rasa_interactions_response_structure(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list RASA interactions response has correct structure."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_rasa_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions/rasa")
        data = response.json()

        assert "items" in data
        assert "total" in data
        assert "offset" in data
        assert "limit" in data


@pytest.mark.asyncio
async def test_list_rasa_interactions_with_pagination(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list RASA interactions respects pagination parameters."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_rasa_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=10,
            limit=5,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions/rasa?offset=10&limit=5")

        assert response.status_code == 200
        mock_service.list_rasa_interactions.assert_called_once()
        call_kwargs = mock_service.list_rasa_interactions.call_args.kwargs
        assert call_kwargs["offset"] == 10
        assert call_kwargs["limit"] == 5


@pytest.mark.asyncio
async def test_list_rasa_interactions_with_filters(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list RASA interactions respects filter parameters."""
    project_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_rasa_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/rasa?project_id={project_id}&status=completed&source=ROBOT")

        assert response.status_code == 200
        call_kwargs = mock_service.list_rasa_interactions.call_args.kwargs
        assert call_kwargs["project_id"] == project_id
        assert call_kwargs["status"] == "completed"
        assert call_kwargs["source"] == SourceType.ROBOT


@pytest.mark.asyncio
async def test_get_rasa_interaction_returns_200(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_rasa_interaction_detail_response: RasaInteractionDetailResponse,
) -> None:
    """Test that get RASA interaction endpoint returns HTTP 200."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_rasa_interaction.return_value = mock_rasa_interaction_detail_response
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/rasa/{mock_rasa_interaction_detail_response.id}")

        assert response.status_code == 200


@pytest.mark.asyncio
async def test_get_rasa_interaction_not_found_returns_404(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that get RASA interaction returns 404 when not found."""
    from app.services.interaction import InteractionNotFoundError

    interaction_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_rasa_interaction.side_effect = InteractionNotFoundError(interaction_id, DialogType.RASA)
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/rasa/{interaction_id}")

        assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_rasa_interaction_response_contains_rasa_meta(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_rasa_interaction_detail_response: RasaInteractionDetailResponse,
) -> None:
    """Test that get RASA interaction response contains rasa_meta."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_rasa_interaction.return_value = mock_rasa_interaction_detail_response
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/rasa/{mock_rasa_interaction_detail_response.id}")
        data = response.json()

        assert "rasa_meta" in data
        assert data["rasa_meta"] is not None


# ==================== LLM Interactions Tests ====================


@pytest.mark.asyncio
async def test_list_llm_interactions_returns_200(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list LLM interactions endpoint returns HTTP 200."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_llm_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions/llm")

        assert response.status_code == 200


@pytest.mark.asyncio
async def test_list_llm_interactions_response_structure(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list LLM interactions response has correct structure."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_llm_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions/llm")
        data = response.json()

        assert "items" in data
        assert "total" in data
        assert "offset" in data
        assert "limit" in data


@pytest.mark.asyncio
async def test_list_llm_interactions_with_pagination(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list LLM interactions respects pagination parameters."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_llm_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=10,
            limit=5,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions/llm?offset=10&limit=5")

        assert response.status_code == 200
        mock_service.list_llm_interactions.assert_called_once()
        call_kwargs = mock_service.list_llm_interactions.call_args.kwargs
        assert call_kwargs["offset"] == 10
        assert call_kwargs["limit"] == 5


@pytest.mark.asyncio
async def test_list_llm_interactions_with_llm_specific_filters(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list LLM interactions respects LLM-specific filter parameters."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_llm_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions/llm?is_autoban=true&is_autocensor=false")

        assert response.status_code == 200
        call_kwargs = mock_service.list_llm_interactions.call_args.kwargs
        assert call_kwargs["is_autoban"] is True
        assert call_kwargs["is_autocensor"] is False


@pytest.mark.asyncio
async def test_get_llm_interaction_returns_200(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_llm_interaction_detail_response: LlmInteractionDetailResponse,
) -> None:
    """Test that get LLM interaction endpoint returns HTTP 200."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_llm_interaction.return_value = mock_llm_interaction_detail_response
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/llm/{mock_llm_interaction_detail_response.id}")

        assert response.status_code == 200


@pytest.mark.asyncio
async def test_get_llm_interaction_not_found_returns_404(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that get LLM interaction returns 404 when not found."""
    from app.services.interaction import InteractionNotFoundError

    interaction_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_llm_interaction.side_effect = InteractionNotFoundError(interaction_id, DialogType.LLM)
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/llm/{interaction_id}")

        assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_llm_interaction_response_contains_llm_meta(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_llm_interaction_detail_response: LlmInteractionDetailResponse,
) -> None:
    """Test that get LLM interaction response contains llm_meta."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_llm_interaction.return_value = mock_llm_interaction_detail_response
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/llm/{mock_llm_interaction_detail_response.id}")
        data = response.json()

        assert "llm_meta" in data
        assert data["llm_meta"] is not None
        assert "is_autoban" in data["llm_meta"]
        assert "is_autocensor" in data["llm_meta"]


# ==================== CRM Meta Tests ====================


@pytest.mark.asyncio
async def test_get_rasa_interaction_response_contains_deltam_meta(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_rasa_interaction_with_deltam_meta: RasaInteractionDetailResponse,
) -> None:
    """Test that get RASA interaction response contains deltam_meta when project.crm is DELTAM."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_rasa_interaction.return_value = mock_rasa_interaction_with_deltam_meta
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/rasa/{mock_rasa_interaction_with_deltam_meta.id}")
        data = response.json()

        assert "deltam_meta" in data
        assert data["deltam_meta"] is not None
        assert "loan_id" in data["deltam_meta"]
        assert data["deltam_meta"]["loan_id"] == "LOAN-123"
        assert "genesys_meta" in data
        assert data["genesys_meta"] is None


@pytest.mark.asyncio
async def test_get_llm_interaction_response_contains_genesys_meta(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_llm_interaction_with_genesys_meta: LlmInteractionDetailResponse,
) -> None:
    """Test that get LLM interaction response contains genesys_meta when project.crm is GENESYS."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_llm_interaction.return_value = mock_llm_interaction_with_genesys_meta
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/llm/{mock_llm_interaction_with_genesys_meta.id}")
        data = response.json()

        assert "genesys_meta" in data
        assert data["genesys_meta"] is not None
        assert "genesys_id" in data["genesys_meta"]
        assert data["genesys_meta"]["genesys_id"] == "GEN-123"
        assert "deltam_meta" in data
        assert data["deltam_meta"] is None


@pytest.mark.asyncio
async def test_get_rasa_interaction_response_crm_meta_fields_present(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_rasa_interaction_detail_response: RasaInteractionDetailResponse,
) -> None:
    """Test that get RASA interaction response always includes CRM meta fields (even if null)."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_rasa_interaction.return_value = mock_rasa_interaction_detail_response
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/rasa/{mock_rasa_interaction_detail_response.id}")
        data = response.json()

        # Both CRM meta fields should be present in response schema
        assert "deltam_meta" in data
        assert "genesys_meta" in data


@pytest.mark.asyncio
async def test_get_llm_interaction_response_crm_meta_fields_present(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_llm_interaction_detail_response: LlmInteractionDetailResponse,
) -> None:
    """Test that get LLM interaction response always includes CRM meta fields (even if null)."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_llm_interaction.return_value = mock_llm_interaction_detail_response
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/llm/{mock_llm_interaction_detail_response.id}")
        data = response.json()

        # Both CRM meta fields should be present in response schema
        assert "deltam_meta" in data
        assert "genesys_meta" in data


# ==================== Message aiph_message_id Tests ====================


@pytest.mark.asyncio
async def test_get_rasa_interaction_response_includes_message_aiph_message_id(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_rasa_interaction_detail_response: RasaInteractionDetailResponse,
) -> None:
    """Test that message objects in interaction detail include aiph_message_id when present."""
    msg_uuid = uuid4()
    base_data = mock_rasa_interaction_detail_response.model_dump()
    base_data["messages"] = [
        MessageResponse(
            id=1,
            aiph_message_id=msg_uuid,
            message_time=datetime(2024, 1, 1, 10, 1, 0),
            role=SpeakerRole.USER,
            content="Hello",
            meta_data=None,
            feedback=None,
            rating=None,
        ).model_dump(),
    ]
    response_with_messages = RasaInteractionDetailResponse(**base_data)
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_rasa_interaction.return_value = response_with_messages
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/rasa/{response_with_messages.id}")
        data = response.json()

        assert response.status_code == 200
        assert "messages" in data
        assert len(data["messages"]) == 1
        assert data["messages"][0]["aiph_message_id"] == str(msg_uuid)
