"""Tests for Interactions API endpoints."""

import json
from collections.abc import AsyncGenerator
from datetime import UTC, datetime
from typing import Any
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db_session
from app.infra.db.models.enums import DialogType, EntityType, LanguageType, SourceType, SpeakerRole
from app.main import app
from app.schemas.channel import ChannelResponse
from app.schemas.interaction import (
    DeltamMetaResponse,
    DurationInfo,
    GenesysMetaResponse,
    InteractionDetailResponse,
    InteractionListResponse,
    InteractionShortResponse,
    LlmMetaResponse,
    MessageResponse,
    ProjectShortResponse,
    RasaMetaResponse,
    ScoreInfo,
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
        dialog_length=0,
        phone_number="+1234567890",
        aiph_scenario_path="/scenario/test",
        hangup_reason="User",
        result_call="success",
        rating=None,
        feedback=None,
        is_empty=False,
        is_problem=False,
        is_error=False,
        is_transfered_to_operator=False,
        language=None,
        project_id=uuid4(),
        channel_id=uuid4(),
        created_at=datetime(2024, 1, 1, 10, 0, 0),
        duration_info=DurationInfo(phrase_count=0, duration_seconds=300),
        score=None,
        annotator_id=None,
    )


@pytest.fixture
def mock_rasa_interaction_detail_response() -> InteractionDetailResponse:
    """Create a mock RASA interaction detail response."""
    project_id = uuid4()
    channel_id = uuid4()
    return InteractionDetailResponse(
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
        duration_info=DurationInfo(phrase_count=0, duration_seconds=300),
        score=None,
        annotator_id=None,
        messages=[],
        quality_controls=[],
        project=ProjectShortResponse(id=project_id, name="Test Project"),
        channel=ChannelResponse(
            id=channel_id,
            name="Test Channel",
            project_id=project_id,
            created_at=datetime(2024, 1, 1, 10, 0, 0),
            updated_at=datetime(2024, 1, 1, 10, 0, 0),
        ),
        deltam_meta=None,
        genesys_meta=None,
        rasa_meta=RasaMetaResponse(
            id=1,
            rasa_steps={"step1": "value1"},
            created_at=datetime(2024, 1, 1, 10, 0, 0),
            updated_at=datetime(2024, 1, 1, 10, 0, 0),
        ),
        llm_meta=None,
    )


@pytest.fixture
def mock_rasa_interaction_with_deltam_meta() -> InteractionDetailResponse:
    """Create a mock RASA interaction detail response with DeltaM CRM meta."""
    project_id = uuid4()
    channel_id = uuid4()
    return InteractionDetailResponse(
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
        duration_info=DurationInfo(phrase_count=0, duration_seconds=300),
        score=None,
        annotator_id=None,
        messages=[],
        quality_controls=[],
        project=ProjectShortResponse(id=project_id, name="Test Project"),
        channel=ChannelResponse(
            id=channel_id,
            name="Test Channel",
            project_id=project_id,
            created_at=datetime(2024, 1, 1, 10, 0, 0),
            updated_at=datetime(2024, 1, 1, 10, 0, 0),
        ),
        deltam_meta=DeltamMetaResponse(
            id=1,
            loan_id="LOAN-123",
            loan_name="Test Loan",
            loan_sum="10000",
            meta_data={"key": "value", "nested": {"a": 1}},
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
        llm_meta=None,
    )


@pytest.fixture
def mock_llm_interaction_detail_response() -> InteractionDetailResponse:
    """Create a mock LLM interaction detail response."""
    project_id = uuid4()
    channel_id = uuid4()
    return InteractionDetailResponse(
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
        duration_info=DurationInfo(phrase_count=0, duration_seconds=600),
        score=None,
        annotator_id=None,
        messages=[],
        quality_controls=[],
        project=ProjectShortResponse(id=project_id, name="Test Project"),
        channel=ChannelResponse(
            id=channel_id,
            name="Test Channel",
            project_id=project_id,
            created_at=datetime(2024, 1, 1, 11, 0, 0),
            updated_at=datetime(2024, 1, 1, 11, 0, 0),
        ),
        deltam_meta=None,
        genesys_meta=None,
        rasa_meta=None,
        llm_meta=LlmMetaResponse(
            id=1,
            is_autoban=False,
            is_autocensor=True,
            is_rag=False,
            created_at=datetime(2024, 1, 1, 11, 0, 0),
            updated_at=datetime(2024, 1, 1, 11, 0, 0),
        ),
    )


@pytest.fixture
def mock_llm_interaction_with_genesys_meta() -> InteractionDetailResponse:
    """Create a mock LLM interaction detail response with Genesys CRM meta."""
    project_id = uuid4()
    channel_id = uuid4()
    return InteractionDetailResponse(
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
        duration_info=DurationInfo(phrase_count=0, duration_seconds=600),
        score=None,
        annotator_id=None,
        messages=[],
        quality_controls=[],
        project=ProjectShortResponse(id=project_id, name="Test Project"),
        channel=ChannelResponse(
            id=channel_id,
            name="Test Channel",
            project_id=project_id,
            created_at=datetime(2024, 1, 1, 11, 0, 0),
            updated_at=datetime(2024, 1, 1, 11, 0, 0),
        ),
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
        rasa_meta=None,
        llm_meta=LlmMetaResponse(
            id=1,
            is_autoban=False,
            is_autocensor=True,
            is_rag=False,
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


# ==================== List Interactions Tests ====================


@pytest.mark.asyncio
async def test_list_interactions_returns_200(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list interactions endpoint returns HTTP 200."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions")

        assert response.status_code == 200


@pytest.mark.asyncio
async def test_list_interactions_response_structure(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list interactions response has correct structure."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions")
        data = response.json()

        assert "items" in data
        assert "total" in data
        assert "offset" in data
        assert "limit" in data


@pytest.mark.asyncio
async def test_list_interactions_with_pagination(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list interactions respects pagination parameters."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=10,
            limit=5,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions?offset=10&limit=5")

        assert response.status_code == 200
        mock_service.list_interactions.assert_called_once()
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["offset"] == 10
        assert call_kwargs["limit"] == 5


@pytest.mark.asyncio
async def test_list_interactions_with_filters(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list interactions respects filter parameters."""
    project_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(
            f"/interactions?project_id={project_id}&status=completed&source=ROBOT&dialog_type=RASA"
        )

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["project_id"] == project_id
        assert call_kwargs["status"] == "completed"
        assert call_kwargs["source"] == SourceType.ROBOT
        assert call_kwargs["dialog_type"] == DialogType.RASA


@pytest.mark.asyncio
async def test_list_interactions_with_tz_aware_date_filters(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list interactions accepts timezone-aware ISO 8601 date filters (Z suffix).

    Regression test for: asyncpg.DataError 'can't subtract offset-naive and offset-aware datetimes'.
    """
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(
            "/interactions?start_date=2026-01-13T20:00:00.000Z&end_date=2026-01-14T20:00:00.000Z"
        )

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["start_date"] == datetime(2026, 1, 13, 20, 0, 0, tzinfo=UTC)
        assert call_kwargs["end_date"] == datetime(2026, 1, 14, 20, 0, 0, tzinfo=UTC)


@pytest.mark.asyncio
async def test_list_interactions_all_filters_forwarded(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that ALL filter parameters are correctly parsed and forwarded to service."""
    project_id = uuid4()
    channel_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(
            "/interactions"
            f"?project_id={project_id}"
            f"&channel_id={channel_id}"
            "&dialog_type=RASA"
            "&start_date=2026-01-13T20:00:00.000Z"
            "&end_date=2026-01-14T20:00:00.000Z"
            "&phone_number=%2B1234567890"
            "&status=completed"
            "&source=ROBOT"
            "&result_call=success"
            "&is_empty=true"
            "&offset=5"
            "&limit=10"
        )

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["project_id"] == project_id
        assert call_kwargs["channel_id"] == channel_id
        assert call_kwargs["dialog_type"] == DialogType.RASA
        assert call_kwargs["start_date"] == datetime(2026, 1, 13, 20, 0, 0, tzinfo=UTC)
        assert call_kwargs["end_date"] == datetime(2026, 1, 14, 20, 0, 0, tzinfo=UTC)
        assert call_kwargs["phone_number"] == "+1234567890"
        assert call_kwargs["status"] == "completed"
        assert call_kwargs["source"] == SourceType.ROBOT
        assert call_kwargs["result_call"] == ["success"]
        assert call_kwargs["is_empty"] is True
        assert call_kwargs["offset"] == 5
        assert call_kwargs["limit"] == 10


@pytest.mark.asyncio
async def test_list_interactions_phone_number_1111_returns_200(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that filtering by phone_number=1111 returns 200, not 500.

    Regression test for 500 error when phone_number filter value is '1111'.
    """
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions", params={"phone_number": "1111"})

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["phone_number"] == "1111"


@pytest.mark.asyncio
async def test_list_interactions_phone_number_1111_forwarded_as_string(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that phone_number=1111 is forwarded to service as string, not int."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        await test_client.get("/interactions?phone_number=1111")

        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["phone_number"] == "1111"
        assert isinstance(call_kwargs["phone_number"], str)


@pytest.mark.asyncio
async def test_list_interactions_filter_by_phone_number_returns_matching_items(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that filtering by phone_number returns only items with that phone number."""
    project_id = uuid4()
    channel_id = uuid4()
    item_with_phone = InteractionShortResponse(
        id=uuid4(),
        type=EntityType.VOICE,
        source=SourceType.ROBOT,
        status="completed",
        start_time=datetime(2024, 1, 1, 10, 0, 0),
        end_time=datetime(2024, 1, 1, 10, 5, 0),
        duration=300,
        dialog_length=0,
        phone_number="1111",
        result_call="success",
        rating=None,
        feedback=None,
        is_empty=False,
        is_problem=False,
        is_error=False,
        project_id=project_id,
        channel_id=channel_id,
        created_at=datetime(2024, 1, 1, 10, 0, 0),
        duration_info=DurationInfo(phrase_count=0, duration_seconds=300),
    )
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[item_with_phone],
            total=1,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions", params={"phone_number": "1111"})

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert len(data["items"]) == 1
        assert data["items"][0]["phone_number"] == "1111"
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["phone_number"] == "1111"


@pytest.mark.asyncio
async def test_list_interactions_with_llm_specific_filters(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list interactions respects LLM-specific filter parameters."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions?is_autoban=true&is_autocensor=false")

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["is_autoban"] is True
        assert call_kwargs["is_autocensor"] is False


# ==================== Get Interaction Tests ====================


@pytest.mark.asyncio
async def test_get_interaction_returns_200_rasa(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_rasa_interaction_detail_response: InteractionDetailResponse,
) -> None:
    """Test that get interaction endpoint returns HTTP 200 for RASA interaction."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_interaction.return_value = mock_rasa_interaction_detail_response
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/{mock_rasa_interaction_detail_response.id}")

        assert response.status_code == 200


@pytest.mark.asyncio
async def test_get_interaction_returns_200_llm(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_llm_interaction_detail_response: InteractionDetailResponse,
) -> None:
    """Test that get interaction endpoint returns HTTP 200 for LLM interaction."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_interaction.return_value = mock_llm_interaction_detail_response
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/{mock_llm_interaction_detail_response.id}")

        assert response.status_code == 200


@pytest.mark.asyncio
async def test_get_interaction_invalid_uuid_1111_returns_400(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that GET /interactions/1111 returns 400 (invalid UUID), not 500.

    Regression: path param '1111' is not a valid UUID; should be validation error.
    """
    response = await test_client.get("/interactions/1111")
    assert response.status_code == 400
    data = response.json()
    assert "error" in data
    assert data["error"].get("code") == "VALIDATION_ERROR"


@pytest.mark.asyncio
async def test_get_interaction_not_found_returns_404(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that get interaction returns 404 when not found."""
    from app.services.interaction import InteractionNotFoundError

    interaction_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_interaction.side_effect = InteractionNotFoundError(interaction_id)
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/{interaction_id}")

        assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_interaction_response_contains_rasa_meta(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_rasa_interaction_detail_response: InteractionDetailResponse,
) -> None:
    """Test that get interaction response contains rasa_meta for RASA interaction."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_interaction.return_value = mock_rasa_interaction_detail_response
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/{mock_rasa_interaction_detail_response.id}")
        data = response.json()

        assert "rasa_meta" in data
        assert data["rasa_meta"] is not None


@pytest.mark.asyncio
async def test_get_interaction_response_contains_llm_meta(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_llm_interaction_detail_response: InteractionDetailResponse,
) -> None:
    """Test that get interaction response contains llm_meta for LLM interaction."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_interaction.return_value = mock_llm_interaction_detail_response
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/{mock_llm_interaction_detail_response.id}")
        data = response.json()

        assert "llm_meta" in data
        assert data["llm_meta"] is not None
        assert "is_autoban" in data["llm_meta"]
        assert "is_autocensor" in data["llm_meta"]


# ==================== CRM Meta Tests ====================


@pytest.mark.asyncio
async def test_get_interaction_response_contains_deltam_meta(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_rasa_interaction_with_deltam_meta: InteractionDetailResponse,
) -> None:
    """Test that get interaction response contains deltam_meta when project.crm is DELTAM."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_interaction.return_value = mock_rasa_interaction_with_deltam_meta
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/{mock_rasa_interaction_with_deltam_meta.id}")
        data = response.json()

        assert "deltam_meta" in data
        assert data["deltam_meta"] is not None
        assert "loan_id" in data["deltam_meta"]
        assert data["deltam_meta"]["loan_id"] == "LOAN-123"
        assert "genesys_meta" in data
        assert data["genesys_meta"] is None


@pytest.mark.asyncio
async def test_get_interaction_response_contains_genesys_meta(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_llm_interaction_with_genesys_meta: InteractionDetailResponse,
) -> None:
    """Test that get interaction response contains genesys_meta when project.crm is GENESYS."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_interaction.return_value = mock_llm_interaction_with_genesys_meta
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/{mock_llm_interaction_with_genesys_meta.id}")
        data = response.json()

        assert "genesys_meta" in data
        assert data["genesys_meta"] is not None
        assert "genesys_id" in data["genesys_meta"]
        assert data["genesys_meta"]["genesys_id"] == "GEN-123"
        assert "deltam_meta" in data
        assert data["deltam_meta"] is None


@pytest.mark.asyncio
async def test_get_interaction_response_crm_meta_fields_present_rasa(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_rasa_interaction_detail_response: InteractionDetailResponse,
) -> None:
    """Test that get interaction response always includes CRM meta fields (even if null)."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_interaction.return_value = mock_rasa_interaction_detail_response
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/{mock_rasa_interaction_detail_response.id}")
        data = response.json()

        assert "deltam_meta" in data
        assert "genesys_meta" in data
        assert "rasa_meta" in data
        assert "llm_meta" in data


@pytest.mark.asyncio
async def test_get_interaction_response_crm_meta_fields_present_llm(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_llm_interaction_detail_response: InteractionDetailResponse,
) -> None:
    """Test that get LLM interaction response always includes CRM meta fields (even if null)."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_interaction.return_value = mock_llm_interaction_detail_response
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/{mock_llm_interaction_detail_response.id}")
        data = response.json()

        assert "deltam_meta" in data
        assert "genesys_meta" in data
        assert "rasa_meta" in data
        assert "llm_meta" in data


# ==================== Message aiph_message_id Tests ====================


@pytest.mark.asyncio
async def test_get_interaction_response_includes_message_aiph_message_id(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_rasa_interaction_detail_response: InteractionDetailResponse,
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
    response_with_messages = InteractionDetailResponse(**base_data)
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_interaction.return_value = response_with_messages
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/{response_with_messages.id}")
        data = response.json()

        assert response.status_code == 200
        assert "messages" in data
        assert len(data["messages"]) == 1
        assert data["messages"][0]["aiph_message_id"] == str(msg_uuid)


# ==================== dialog_length Tests ====================


@pytest.mark.asyncio
async def test_get_interaction_response_includes_dialog_length(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_rasa_interaction_detail_response: InteractionDetailResponse,
) -> None:
    """Test that get interaction response includes dialog_length field."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_interaction.return_value = mock_rasa_interaction_detail_response
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/{mock_rasa_interaction_detail_response.id}")
        data = response.json()

        assert response.status_code == 200
        assert "dialog_length" in data
        assert data["dialog_length"] == 0


@pytest.mark.asyncio
async def test_list_interactions_response_includes_dialog_length(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_interaction_list_response: InteractionListResponse,
) -> None:
    """Test that list interactions response includes dialog_length in items."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = mock_interaction_list_response
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions")
        data = response.json()

        assert response.status_code == 200
        assert "items" in data
        assert len(data["items"]) >= 1
        assert "dialog_length" in data["items"][0]
        assert data["items"][0]["dialog_length"] == 0


# ==================== MessageResponse meta_data Validation Tests ====================


class TestMessageResponseMetaDataValidation:
    """Tests for MessageResponse.meta_data field validation (dict, list[dict], None)."""

    def _build_message(self, meta_data: Any) -> MessageResponse:
        return MessageResponse(
            id=1,
            aiph_message_id=None,
            message_time=datetime(2024, 1, 1, 10, 0, 0),
            role=SpeakerRole.USER,
            content="Hello",
            meta_data=meta_data,
            feedback=None,
            rating=None,
        )

    # --- positive cases ---

    def test_meta_data_none(self) -> None:
        """meta_data=None is accepted."""
        msg = self._build_message(None)
        assert msg.meta_data is None

    def test_meta_data_dict(self) -> None:
        """meta_data as a plain dict is accepted."""
        data: dict[str, Any] = {"key": "value", "nested": {"a": 1}}
        msg = self._build_message(data)
        assert msg.meta_data == data

    def test_meta_data_list_of_dicts(self) -> None:
        """meta_data as a list of dicts is accepted."""
        data: list[dict[str, Any]] = [{"key": "value"}]
        msg = self._build_message(data)
        assert msg.meta_data == data

    def test_meta_data_list_of_dicts_multiple(self) -> None:
        """meta_data as a list with multiple dicts is accepted."""
        data: list[dict[str, Any]] = [{"a": 1}, {"b": 2}]
        msg = self._build_message(data)
        assert msg.meta_data == data

    def test_meta_data_empty_dict(self) -> None:
        """meta_data as an empty dict is accepted."""
        msg = self._build_message({})
        assert msg.meta_data == {}

    def test_meta_data_empty_list(self) -> None:
        """meta_data as an empty list is accepted."""
        msg = self._build_message([])
        assert msg.meta_data == []

    # --- negative cases ---

    def test_meta_data_string_rejected(self) -> None:
        """meta_data as a plain string is rejected."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            self._build_message("not a dict")

    def test_meta_data_int_rejected(self) -> None:
        """meta_data as an int is rejected."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            self._build_message(123)

    def test_meta_data_list_of_non_dicts_rejected(self) -> None:
        """meta_data as a list of non-dict items is rejected."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            self._build_message([1, 2, 3])

    def test_meta_data_bool_rejected(self) -> None:
        """meta_data as a boolean is rejected."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            self._build_message(True)


class TestMessageResponseMessageTimeMilliseconds:
    """Tests that MessageResponse.message_time is serialized with millisecond precision."""

    def _build_message(self, message_time: datetime) -> MessageResponse:
        return MessageResponse(
            id=1,
            aiph_message_id=None,
            message_time=message_time,
            role=SpeakerRole.USER,
            content="Hello",
            meta_data=None,
            feedback=None,
            rating=None,
        )

    def test_message_time_includes_milliseconds_when_zero(self) -> None:
        """message_time with zero microseconds still includes .000 in serialized output."""
        msg = self._build_message(datetime(2024, 1, 1, 10, 0, 0, tzinfo=UTC))
        data = msg.model_dump(mode="json")
        assert data["message_time"] == "2024-01-01T10:00:00.000+00:00"

    def test_message_time_includes_milliseconds_when_nonzero(self) -> None:
        """message_time with non-zero microseconds is truncated to milliseconds."""
        msg = self._build_message(datetime(2024, 1, 1, 10, 0, 0, 123456, tzinfo=UTC))
        data = msg.model_dump(mode="json")
        assert data["message_time"] == "2024-01-01T10:00:00.123+00:00"

    def test_message_time_naive_datetime(self) -> None:
        """message_time without timezone still includes milliseconds."""
        msg = self._build_message(datetime(2024, 1, 1, 10, 0, 0))
        data = msg.model_dump(mode="json")
        assert data["message_time"] == "2024-01-01T10:00:00.000"

    def test_message_time_millisecond_precision(self) -> None:
        """message_time preserves millisecond precision (3 decimal places)."""
        msg = self._build_message(datetime(2024, 6, 15, 14, 30, 45, 500000, tzinfo=UTC))
        data = msg.model_dump(mode="json")
        assert data["message_time"] == "2024-06-15T14:30:45.500+00:00"


@pytest.mark.asyncio
async def test_list_interactions_response_includes_rating_feedback_and_flags(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_interaction_list_response: InteractionListResponse,
) -> None:
    """Test that list interactions response includes rating, feedback, is_empty, is_problem, is_error in items."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = mock_interaction_list_response
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions")
        data = response.json()

        assert response.status_code == 200
        assert "items" in data
        assert len(data["items"]) >= 1
        item = data["items"][0]
        assert "rating" in item
        assert item["rating"] is None
        assert "feedback" in item
        assert item["feedback"] is None
        assert "is_empty" in item
        assert item["is_empty"] is False
        assert "is_problem" in item
        assert item["is_problem"] is False
        assert "is_error" in item
        assert item["is_error"] is False


@pytest.mark.asyncio
async def test_get_interaction_response_includes_rating_feedback_and_flags(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_rasa_interaction_detail_response: InteractionDetailResponse,
) -> None:
    """Test that get interaction response includes rating, feedback, is_empty, is_problem, is_error."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_interaction.return_value = mock_rasa_interaction_detail_response
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/{mock_rasa_interaction_detail_response.id}")
        data = response.json()

        assert response.status_code == 200
        assert "rating" in data
        assert data["rating"] is None
        assert "feedback" in data
        assert data["feedback"] is None
        assert "is_empty" in data
        assert data["is_empty"] is False
        assert "is_problem" in data
        assert data["is_problem"] is False
        assert "is_error" in data
        assert data["is_error"] is False


# ==================== New Filtration Fields Tests (Task 020) ====================


@pytest.mark.asyncio
async def test_list_interactions_with_language_filter(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list interactions accepts language filter parameter."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions?language=RU")

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["language"] == LanguageType.RU


@pytest.mark.asyncio
async def test_list_interactions_with_language_uz_filter(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list interactions accepts language=UZ filter parameter."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions?language=UZ")

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["language"] == LanguageType.UZ


@pytest.mark.asyncio
async def test_list_interactions_with_invalid_language_returns_400(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list interactions rejects invalid language enum value."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(items=[], total=0, offset=0, limit=20)
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions?language=INVALID")

        assert response.status_code == 400


@pytest.mark.asyncio
async def test_list_interactions_with_dialog_length_filter(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list interactions accepts dialog_length filter parameter."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions?dialog_length=5")

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["dialog_length"] == 5


@pytest.mark.asyncio
async def test_list_interactions_with_negative_dialog_length_returns_400(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list interactions rejects negative dialog_length."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(items=[], total=0, offset=0, limit=20)
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions?dialog_length=-1")

        assert response.status_code == 400


@pytest.mark.asyncio
async def test_list_interactions_with_non_integer_dialog_length_returns_400(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list interactions rejects non-integer dialog_length."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(items=[], total=0, offset=0, limit=20)
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions?dialog_length=abc")

        assert response.status_code == 400


@pytest.mark.asyncio
async def test_list_interactions_with_is_rag_filter(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list interactions accepts is_rag filter parameter."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions?is_rag=true")

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["is_rag"] is True


@pytest.mark.asyncio
async def test_list_interactions_with_is_rag_false_filter(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list interactions accepts is_rag=false filter parameter."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions?is_rag=false")

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["is_rag"] is False


@pytest.mark.asyncio
async def test_list_interactions_with_is_transfered_to_operator_filter(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list interactions accepts is_transfered_to_operator filter parameter."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions?is_transfered_to_operator=true")

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["is_transfered_to_operator"] is True


@pytest.mark.asyncio
async def test_list_interactions_with_all_new_filters(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that all new filter parameters are correctly forwarded to the service."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(
            "/interactions?language=RU&dialog_length=3&is_rag=true&is_transfered_to_operator=false"
        )

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["language"] == LanguageType.RU
        assert call_kwargs["dialog_length"] == 3
        assert call_kwargs["is_rag"] is True
        assert call_kwargs["is_transfered_to_operator"] is False


@pytest.mark.asyncio
async def test_list_interactions_new_filters_default_none(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that new filter parameters default to None when not provided."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions")

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["language"] is None
        assert call_kwargs["dialog_length"] is None
        assert call_kwargs["is_rag"] is None
        assert call_kwargs["is_transfered_to_operator"] is None


@pytest.mark.asyncio
async def test_list_interactions_response_includes_language_field(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list interactions response items include language field."""
    item = InteractionShortResponse(
        id=uuid4(),
        type=EntityType.VOICE,
        source=SourceType.ROBOT,
        status="completed",
        start_time=datetime(2024, 1, 1, 10, 0, 0),
        end_time=datetime(2024, 1, 1, 10, 5, 0),
        duration=300,
        dialog_length=5,
        phone_number="+1234567890",
        result_call="success",
        rating=None,
        feedback=None,
        is_empty=False,
        is_problem=False,
        is_error=False,
        is_transfered_to_operator=False,
        language=LanguageType.RU,
        project_id=uuid4(),
        channel_id=uuid4(),
        created_at=datetime(2024, 1, 1, 10, 0, 0),
        duration_info=DurationInfo(phrase_count=5, duration_seconds=300),
    )
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[item],
            total=1,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions")
        data = response.json()

        assert response.status_code == 200
        assert "language" in data["items"][0]
        assert data["items"][0]["language"] == "RU"


@pytest.mark.asyncio
async def test_list_interactions_response_includes_is_transfered_to_operator_field(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list interactions response items include is_transfered_to_operator field."""
    item = InteractionShortResponse(
        id=uuid4(),
        type=EntityType.VOICE,
        source=SourceType.ROBOT,
        status="completed",
        start_time=datetime(2024, 1, 1, 10, 0, 0),
        end_time=datetime(2024, 1, 1, 10, 5, 0),
        duration=300,
        dialog_length=5,
        phone_number="+1234567890",
        result_call="success",
        rating=None,
        feedback=None,
        is_empty=False,
        is_problem=False,
        is_error=False,
        is_transfered_to_operator=True,
        language=None,
        project_id=uuid4(),
        channel_id=uuid4(),
        created_at=datetime(2024, 1, 1, 10, 0, 0),
        duration_info=DurationInfo(phrase_count=5, duration_seconds=300),
    )
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[item],
            total=1,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions")
        data = response.json()

        assert response.status_code == 200
        assert "is_transfered_to_operator" in data["items"][0]
        assert data["items"][0]["is_transfered_to_operator"] is True


@pytest.mark.asyncio
async def test_get_interaction_response_includes_is_transfered_to_operator(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_rasa_interaction_detail_response: InteractionDetailResponse,
) -> None:
    """Test that get interaction response includes is_transfered_to_operator field."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_interaction.return_value = mock_rasa_interaction_detail_response
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/{mock_rasa_interaction_detail_response.id}")
        data = response.json()

        assert response.status_code == 200
        assert "is_transfered_to_operator" in data
        assert data["is_transfered_to_operator"] is False


@pytest.mark.asyncio
async def test_get_interaction_response_includes_language(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_rasa_interaction_detail_response: InteractionDetailResponse,
) -> None:
    """Test that get interaction response includes language field."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_interaction.return_value = mock_rasa_interaction_detail_response
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/{mock_rasa_interaction_detail_response.id}")
        data = response.json()

        assert response.status_code == 200
        assert "language" in data


@pytest.mark.asyncio
async def test_get_interaction_llm_meta_includes_is_rag(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_llm_interaction_detail_response: InteractionDetailResponse,
) -> None:
    """Test that get interaction LLM meta includes is_rag field."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_interaction.return_value = mock_llm_interaction_detail_response
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/{mock_llm_interaction_detail_response.id}")
        data = response.json()

        assert response.status_code == 200
        assert "llm_meta" in data
        assert data["llm_meta"] is not None
        assert "is_rag" in data["llm_meta"]


# ==================== Schema Validation Tests (Task 020) ====================


class TestInteractionShortResponseNewFields:
    """Tests for InteractionShortResponse new field validation."""

    def _build_short(self, **overrides: Any) -> InteractionShortResponse:
        defaults: dict[str, Any] = {
            "id": uuid4(),
            "type": EntityType.VOICE,
            "source": SourceType.ROBOT,
            "status": "completed",
            "start_time": datetime(2024, 1, 1, 10, 0, 0),
            "end_time": datetime(2024, 1, 1, 10, 5, 0),
            "duration": 300,
            "dialog_length": 0,
            "phone_number": "+1234567890",
            "result_call": "success",
            "rating": None,
            "feedback": None,
            "is_empty": False,
            "is_problem": False,
            "is_error": False,
            "is_transfered_to_operator": False,
            "language": None,
            "project_id": uuid4(),
            "channel_id": uuid4(),
            "created_at": datetime(2024, 1, 1, 10, 0, 0),
            "duration_info": DurationInfo(phrase_count=0, duration_seconds=300),
        }
        defaults.update(overrides)
        return InteractionShortResponse(**defaults)

    def test_language_ru(self) -> None:
        """language=RU is accepted."""
        resp = self._build_short(language=LanguageType.RU)
        assert resp.language == LanguageType.RU

    def test_language_uz(self) -> None:
        """language=UZ is accepted."""
        resp = self._build_short(language=LanguageType.UZ)
        assert resp.language == LanguageType.UZ

    def test_language_none(self) -> None:
        """language=None (nullable) is accepted."""
        resp = self._build_short(language=None)
        assert resp.language is None

    def test_is_transfered_to_operator_true(self) -> None:
        """is_transfered_to_operator=True is accepted."""
        resp = self._build_short(is_transfered_to_operator=True)
        assert resp.is_transfered_to_operator is True

    def test_is_transfered_to_operator_false(self) -> None:
        """is_transfered_to_operator=False is the default."""
        resp = self._build_short()
        assert resp.is_transfered_to_operator is False

    def test_language_invalid_string_rejected(self) -> None:
        """Invalid language string is rejected."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            self._build_short(language="INVALID")

    def test_is_transfered_to_operator_wrong_type_rejected(self) -> None:
        """Non-boolean is_transfered_to_operator is rejected (string)."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            self._build_short(is_transfered_to_operator="not_a_bool")


# ==================== message_content_search Filter Tests (Task 021) ====================


@pytest.mark.asyncio
async def test_list_interactions_with_message_content_search_filter(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list interactions accepts message_content_search filter parameter."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions?message_content_search=hello")

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["message_content_search"] == "hello"


@pytest.mark.asyncio
async def test_list_interactions_message_content_search_defaults_to_none(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that message_content_search defaults to None when not provided."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions")

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["message_content_search"] is None


@pytest.mark.asyncio
async def test_list_interactions_message_content_search_called_once_for_service(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that message_content_search triggers exactly one service call with correct param."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions?message_content_search=hello")

        assert response.status_code == 200
        mock_service.list_interactions.assert_called_once()
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["message_content_search"] == "hello"


@pytest.mark.asyncio
async def test_list_interactions_message_content_search_no_matches(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that filtering by message_content_search returns empty when no matches."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions?message_content_search=nonexistent")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0
        assert len(data["items"]) == 0
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["message_content_search"] == "nonexistent"


@pytest.mark.asyncio
async def test_list_interactions_message_content_search_empty_string(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that message_content_search with empty string is accepted."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions?message_content_search=")

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["message_content_search"] == ""


@pytest.mark.asyncio
async def test_list_interactions_message_content_search_special_characters(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that message_content_search handles special characters."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions?message_content_search=%25special%25")

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["message_content_search"] == "%special%"


@pytest.mark.asyncio
async def test_list_interactions_message_content_search_case_insensitive_forwarding(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that message_content_search preserves original case (case-insensitivity is handled in DB)."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions?message_content_search=HeLLo")

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["message_content_search"] == "HeLLo"


@pytest.mark.asyncio
async def test_list_interactions_message_content_search_combined_with_other_filters(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that message_content_search works together with other filter parameters."""
    project_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(
            f"/interactions?project_id={project_id}&status=completed&message_content_search=hello"
        )

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["project_id"] == project_id
        assert call_kwargs["status"] == "completed"
        assert call_kwargs["message_content_search"] == "hello"


# ==================== API: channel_name, tools_used, feedback Filter Tests (Task 041) ====================


@pytest.mark.asyncio
async def test_list_interactions_forwards_channel_name_filter(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that channel_name filter is forwarded to service."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions?channel_name=support&channel_name=sales")

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["channel_name"] == ["support", "sales"]


@pytest.mark.asyncio
async def test_list_interactions_forwards_tools_used_filter(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that tools_used filter is forwarded to service."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions?tools_used=rag_tool&tools_used=search")

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["tools_used"] == ["rag_tool", "search"]


@pytest.mark.asyncio
async def test_list_interactions_forwards_feedback_filter(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that feedback filter is forwarded to service."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions?feedback=positive&feedback=negative")

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["feedback"] == ["positive", "negative"]


@pytest.mark.asyncio
async def test_list_interactions_new_filters_default_to_none(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that new filters default to None when not provided."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions")

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["channel_name"] is None
        assert call_kwargs["tools_used"] is None
        assert call_kwargs["feedback"] is None
        assert call_kwargs["feedback_other"] is False


@pytest.mark.asyncio
async def test_list_interactions_forwards_feedback_other(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """feedback_other is forwarded to the service (default false)."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions?feedback_other=true")

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["feedback_other"] is True


@pytest.mark.asyncio
async def test_list_interactions_new_filters_combined_with_existing(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that new filters work together with existing filters."""
    project_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(
            f"/interactions?project_id={project_id}&status=completed"
            "&channel_name=support&tools_used=rag_tool&feedback=positive"
        )

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["project_id"] == project_id
        assert call_kwargs["status"] == "completed"
        assert call_kwargs["channel_name"] == ["support"]
        assert call_kwargs["tools_used"] == ["rag_tool"]
        assert call_kwargs["feedback"] == ["positive"]


# ==================== Repository & Service: message_content_search Query Tests (Task 021) ====================


class TestInteractionRepositoryMessageContentSearch:
    """Tests that InteractionRepository builds correct SQL when message_content_search is used."""

    @staticmethod
    def _make_repo(mock_session: AsyncMock) -> Any:
        from app.infra.db.repositories.interaction import InteractionRepository

        return InteractionRepository(mock_session)

    @staticmethod
    def _setup_mock_session() -> AsyncMock:
        mock_session = AsyncMock(spec=AsyncSession)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_result.scalar_one.return_value = 0
        mock_session.execute.return_value = mock_result
        return mock_session

    @staticmethod
    def _extract_sql(mock_session: AsyncMock) -> str:
        """Extract the compiled SQL string from the first execute() call."""
        query = mock_session.execute.call_args[0][0]
        return str(query.compile(compile_kwargs={"literal_binds": True}))

    @pytest.mark.asyncio
    async def test_get_list_with_search_builds_exists_subquery(self) -> None:
        """get_list with message_content_search produces EXISTS subquery in SQL."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(message_content_search="hello")

        sql = self._extract_sql(mock_session)
        assert "EXISTS" in sql.upper()

    @pytest.mark.asyncio
    async def test_get_list_with_search_uses_case_insensitive_like(self) -> None:
        """get_list with message_content_search uses case-insensitive matching (ILIKE / lower+LIKE)."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(message_content_search="hello")

        sql = self._extract_sql(mock_session)
        sql_upper = sql.upper()
        has_ilike = "ILIKE" in sql_upper
        has_lower_like = "LOWER" in sql_upper and "LIKE" in sql_upper
        assert has_ilike or has_lower_like, f"Expected ILIKE or lower()+LIKE in SQL: {sql}"

    @pytest.mark.asyncio
    async def test_get_list_with_search_wraps_pattern_in_percent(self) -> None:
        """get_list with message_content_search wraps value in %...% for partial match."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(message_content_search="hello")

        sql = self._extract_sql(mock_session)
        assert "%hello%" in sql

    @pytest.mark.asyncio
    async def test_get_list_without_search_no_exists(self) -> None:
        """get_list without message_content_search does NOT produce EXISTS subquery."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(message_content_search=None)

        sql = self._extract_sql(mock_session)
        assert "EXISTS" not in sql.upper()

    @pytest.mark.asyncio
    async def test_get_list_with_search_joins_message_table(self) -> None:
        """get_list with message_content_search references the message table."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(message_content_search="test")

        sql = self._extract_sql(mock_session)
        assert "message" in sql.lower()

    @pytest.mark.asyncio
    async def test_get_total_count_with_search_builds_exists_subquery(self) -> None:
        """get_total_count with message_content_search produces EXISTS subquery in SQL."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_total_count(message_content_search="hello")

        sql = self._extract_sql(mock_session)
        sql_upper = sql.upper()
        assert "EXISTS" in sql_upper
        has_ilike = "ILIKE" in sql_upper
        has_lower_like = "LOWER" in sql_upper and "LIKE" in sql_upper
        assert has_ilike or has_lower_like, f"Expected ILIKE or lower()+LIKE in SQL: {sql}"
        assert "%hello%" in sql

    @pytest.mark.asyncio
    async def test_get_total_count_without_search_no_exists(self) -> None:
        """get_total_count without message_content_search does NOT produce EXISTS subquery."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_total_count(message_content_search=None)

        sql = self._extract_sql(mock_session)
        assert "EXISTS" not in sql.upper()

    @pytest.mark.asyncio
    async def test_get_list_search_special_chars_escaped(self) -> None:
        """get_list escapes LIKE metacharacters in message_content_search."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(message_content_search="say%hello")

        sql = self._extract_sql(mock_session)
        assert r"say\%hello" in sql


class TestInteractionServiceMessageContentSearch:
    """Tests that InteractionService correctly forwards message_content_search to repository."""

    @pytest.mark.asyncio
    async def test_service_forwards_search_to_repo_get_list(self) -> None:
        """Service.list_interactions passes message_content_search to repo.get_list."""
        from app.services.interaction import InteractionService

        mock_session = AsyncMock(spec=AsyncSession)
        service = InteractionService(mock_session)

        mock_repo = AsyncMock()
        mock_repo.get_list.return_value = []
        mock_repo.get_total_count.return_value = 0
        service._repo = mock_repo

        await service.list_interactions(message_content_search="hello world")

        call_kwargs = mock_repo.get_list.call_args.kwargs
        assert call_kwargs["message_content_search"] == "hello world"

    @pytest.mark.asyncio
    async def test_service_forwards_search_to_repo_get_total_count(self) -> None:
        """Service.list_interactions passes message_content_search to repo.get_total_count."""
        from app.services.interaction import InteractionService

        mock_session = AsyncMock(spec=AsyncSession)
        service = InteractionService(mock_session)

        mock_repo = AsyncMock()
        mock_repo.get_list.return_value = []
        mock_repo.get_total_count.return_value = 0
        service._repo = mock_repo

        await service.list_interactions(message_content_search="test query")

        call_kwargs = mock_repo.get_total_count.call_args.kwargs
        assert call_kwargs["message_content_search"] == "test query"

    @pytest.mark.asyncio
    async def test_service_forwards_none_when_search_not_provided(self) -> None:
        """Service.list_interactions passes message_content_search=None when not provided."""
        from app.services.interaction import InteractionService

        mock_session = AsyncMock(spec=AsyncSession)
        service = InteractionService(mock_session)

        mock_repo = AsyncMock()
        mock_repo.get_list.return_value = []
        mock_repo.get_total_count.return_value = 0
        service._repo = mock_repo

        await service.list_interactions()

        list_kwargs = mock_repo.get_list.call_args.kwargs
        count_kwargs = mock_repo.get_total_count.call_args.kwargs
        assert list_kwargs["message_content_search"] is None
        assert count_kwargs["message_content_search"] is None


# ==================== InteractionFilterParamsFull Schema Tests (Task 021) ====================


class TestInteractionFilterParamsFullMessageContentSearch:
    """Tests for InteractionFilterParamsFull.message_content_search field validation."""

    def test_message_content_search_string_accepted(self) -> None:
        """message_content_search as a string is accepted."""
        from app.schemas.interaction import InteractionFilterParamsFull

        params = InteractionFilterParamsFull(message_content_search="hello")
        assert params.message_content_search == "hello"

    def test_message_content_search_none_default(self) -> None:
        """message_content_search defaults to None."""
        from app.schemas.interaction import InteractionFilterParamsFull

        params = InteractionFilterParamsFull()
        assert params.message_content_search is None

    def test_message_content_search_empty_string_accepted(self) -> None:
        """message_content_search as empty string is accepted."""
        from app.schemas.interaction import InteractionFilterParamsFull

        params = InteractionFilterParamsFull(message_content_search="")
        assert params.message_content_search == ""

    def test_message_content_search_long_string_accepted(self) -> None:
        """message_content_search as a long string is accepted."""
        from app.schemas.interaction import InteractionFilterParamsFull

        long_text = "a" * 500
        params = InteractionFilterParamsFull(message_content_search=long_text)
        assert params.message_content_search == long_text

    def test_message_content_search_wrong_type_rejected(self) -> None:
        """Non-string (int) message_content_search is rejected by Pydantic."""
        from pydantic import ValidationError

        from app.schemas.interaction import InteractionFilterParamsFull

        with pytest.raises(ValidationError):
            InteractionFilterParamsFull.model_validate({"message_content_search": 123})


class TestLlmMetaResponseIsRag:
    """Tests for LlmMetaResponse.is_rag field validation."""

    def _build_llm_meta(self, **overrides: Any) -> LlmMetaResponse:
        defaults: dict[str, Any] = {
            "id": 1,
            "is_autoban": False,
            "is_autocensor": False,
            "is_rag": False,
            "created_at": datetime(2024, 1, 1, 10, 0, 0),
            "updated_at": datetime(2024, 1, 1, 10, 0, 0),
        }
        defaults.update(overrides)
        return LlmMetaResponse(**defaults)

    def test_is_rag_true(self) -> None:
        """is_rag=True is accepted."""
        meta = self._build_llm_meta(is_rag=True)
        assert meta.is_rag is True

    def test_is_rag_false(self) -> None:
        """is_rag=False is accepted (default)."""
        meta = self._build_llm_meta()
        assert meta.is_rag is False

    def test_is_rag_wrong_type_rejected(self) -> None:
        """Non-boolean is_rag is rejected."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            self._build_llm_meta(is_rag="not_a_bool")


# ==================== DeltamMetaResponse.meta_data Tests (Task 026) ====================


class TestDeltamMetaResponseMetaData:
    """Tests for DeltamMetaResponse.meta_data field validation."""

    def _build_deltam_meta(self, **overrides: Any) -> DeltamMetaResponse:
        defaults: dict[str, Any] = {
            "id": 1,
            "loan_id": "LOAN-123",
            "loan_name": "Test Loan",
            "loan_sum": "10000",
            "meta_data": None,
            "created_at": datetime(2024, 1, 1, 10, 0, 0),
            "updated_at": datetime(2024, 1, 1, 10, 0, 0),
        }
        defaults.update(overrides)
        return DeltamMetaResponse(**defaults)

    def test_meta_data_none(self) -> None:
        """meta_data=None is accepted (nullable)."""
        meta = self._build_deltam_meta(meta_data=None)
        assert meta.meta_data is None

    def test_meta_data_dict(self) -> None:
        """meta_data as a plain dict is accepted."""
        data: dict[str, Any] = {"key": "value", "nested": {"a": 1}}
        meta = self._build_deltam_meta(meta_data=data)
        assert meta.meta_data == data

    def test_meta_data_empty_dict(self) -> None:
        """meta_data as an empty dict is accepted."""
        meta = self._build_deltam_meta(meta_data={})
        assert meta.meta_data == {}

    def test_meta_data_complex_nested(self) -> None:
        """meta_data with deeply nested structure is accepted."""
        data: dict[str, Any] = {
            "level1": {"level2": {"level3": [1, 2, 3]}},
            "array": [{"a": 1}, {"b": 2}],
        }
        meta = self._build_deltam_meta(meta_data=data)
        assert meta.meta_data == data

    def test_meta_data_string_rejected(self) -> None:
        """meta_data as a plain string is rejected."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            self._build_deltam_meta(meta_data="not a dict")

    def test_meta_data_int_rejected(self) -> None:
        """meta_data as an int is rejected."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            self._build_deltam_meta(meta_data=123)

    def test_meta_data_bool_rejected(self) -> None:
        """meta_data as a boolean is rejected."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            self._build_deltam_meta(meta_data=True)

    def test_meta_data_list_rejected(self) -> None:
        """meta_data as a list is rejected (must be dict or None)."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            self._build_deltam_meta(meta_data=[{"a": 1}])


@pytest.mark.asyncio
async def test_get_interaction_response_deltam_meta_includes_meta_data(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_rasa_interaction_with_deltam_meta: InteractionDetailResponse,
) -> None:
    """Test that deltam_meta in interaction response includes meta_data field."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_interaction.return_value = mock_rasa_interaction_with_deltam_meta
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/{mock_rasa_interaction_with_deltam_meta.id}")
        data = response.json()

        assert response.status_code == 200
        assert "deltam_meta" in data
        assert data["deltam_meta"] is not None
        assert "meta_data" in data["deltam_meta"]
        assert data["deltam_meta"]["meta_data"] == {"key": "value", "nested": {"a": 1}}


@pytest.mark.asyncio
async def test_get_interaction_response_deltam_meta_meta_data_null(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that deltam_meta.meta_data is null when not set."""
    project_id = uuid4()
    channel_id = uuid4()
    detail = InteractionDetailResponse(
        id=uuid4(),
        type=EntityType.VOICE,
        source=SourceType.ROBOT,
        dialog_type="RASA",
        crm_type="DELTAM",
        project_id=project_id,
        channel_id=channel_id,
        aiph_call_id="call-123",
        aiph_rps_id=None,
        aiph_rasa_id=None,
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
        duration_info=DurationInfo(phrase_count=0, duration_seconds=300),
        score=None,
        annotator_id=None,
        messages=[],
        quality_controls=[],
        project=ProjectShortResponse(id=project_id, name="Test Project"),
        channel=ChannelResponse(
            id=channel_id,
            name="Test Channel",
            project_id=project_id,
            created_at=datetime(2024, 1, 1, 10, 0, 0),
            updated_at=datetime(2024, 1, 1, 10, 0, 0),
        ),
        deltam_meta=DeltamMetaResponse(
            id=1,
            loan_id="LOAN-456",
            loan_name="Test Loan",
            loan_sum="5000",
            meta_data=None,
            created_at=datetime(2024, 1, 1, 10, 0, 0),
            updated_at=datetime(2024, 1, 1, 10, 0, 0),
        ),
        genesys_meta=None,
        rasa_meta=None,
        llm_meta=None,
    )
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_interaction.return_value = detail
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/{detail.id}")
        data = response.json()

        assert response.status_code == 200
        assert data["deltam_meta"]["meta_data"] is None


# ==================== Task 028: Figma-Aligned Response Fields Tests ====================


class TestDurationInfoSchema:
    """Tests for DurationInfo schema validation."""

    def test_valid_duration_info(self) -> None:
        """DurationInfo with both fields is accepted."""
        d = DurationInfo(phrase_count=5, duration_seconds=300)
        assert d.phrase_count == 5
        assert d.duration_seconds == 300

    def test_duration_seconds_nullable(self) -> None:
        """DurationInfo with null duration_seconds is accepted."""
        d = DurationInfo(phrase_count=5, duration_seconds=None)
        assert d.phrase_count == 5
        assert d.duration_seconds is None

    def test_phrase_count_required(self) -> None:
        """DurationInfo without phrase_count is rejected."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            DurationInfo(duration_seconds=300)  # type: ignore[call-arg]

    def test_phrase_count_wrong_type_rejected(self) -> None:
        """DurationInfo with non-int phrase_count is rejected."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            DurationInfo(phrase_count="not_int", duration_seconds=300)  # type: ignore[arg-type]

    def test_duration_seconds_wrong_type_rejected(self) -> None:
        """DurationInfo with non-int duration_seconds is rejected."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            DurationInfo(phrase_count=5, duration_seconds="not_int")  # type: ignore[arg-type]


class TestScoreInfoSchema:
    """Tests for ScoreInfo schema validation."""

    def test_all_scores_present(self) -> None:
        """ScoreInfo with all scores set."""
        s = ScoreInfo(tts=4.5, asr=3.0, script=5.0)
        assert s.tts == 4.5
        assert s.asr == 3.0
        assert s.script == 5.0

    def test_all_scores_null(self) -> None:
        """ScoreInfo with all scores null."""
        s = ScoreInfo(tts=None, asr=None, script=None)
        assert s.tts is None
        assert s.asr is None
        assert s.script is None

    def test_partial_scores(self) -> None:
        """ScoreInfo with some scores null and others set."""
        s = ScoreInfo(tts=4.5, asr=None, script=3.0)
        assert s.tts == 4.5
        assert s.asr is None
        assert s.script == 3.0

    def test_defaults_are_none(self) -> None:
        """ScoreInfo defaults all scores to None."""
        s = ScoreInfo()
        assert s.tts is None
        assert s.asr is None
        assert s.script is None

    def test_score_wrong_type_rejected(self) -> None:
        """ScoreInfo with non-numeric score is rejected."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            ScoreInfo(tts="not_a_number")  # type: ignore[arg-type]


class TestInteractionShortResponseFigmaFields:
    """Tests for new Figma-aligned fields on InteractionShortResponse."""

    def _build_short(self, **overrides: Any) -> InteractionShortResponse:
        defaults: dict[str, Any] = {
            "id": uuid4(),
            "type": EntityType.VOICE,
            "source": SourceType.ROBOT,
            "status": "completed",
            "start_time": datetime(2024, 1, 1, 10, 0, 0),
            "end_time": datetime(2024, 1, 1, 10, 5, 0),
            "duration": 300,
            "dialog_length": 5,
            "phone_number": "+1234567890",
            "aiph_scenario_path": "/scenario/path",
            "hangup_reason": "User",
            "result_call": "success",
            "rating": None,
            "feedback": None,
            "is_empty": False,
            "is_problem": False,
            "is_error": False,
            "is_transfered_to_operator": False,
            "language": None,
            "project_id": uuid4(),
            "channel_id": uuid4(),
            "created_at": datetime(2024, 1, 1, 10, 0, 0),
            "duration_info": DurationInfo(phrase_count=5, duration_seconds=300),
            "score": None,
            "annotator_id": None,
        }
        defaults.update(overrides)
        return InteractionShortResponse(**defaults)

    def test_aiph_scenario_path_present(self) -> None:
        """aiph_scenario_path is present in response."""
        resp = self._build_short(aiph_scenario_path="/scenario/test")
        assert resp.aiph_scenario_path == "/scenario/test"

    def test_aiph_scenario_path_nullable(self) -> None:
        """aiph_scenario_path can be None."""
        resp = self._build_short(aiph_scenario_path=None)
        assert resp.aiph_scenario_path is None

    def test_hangup_reason_user(self) -> None:
        """hangup_reason='User' is accepted."""
        resp = self._build_short(hangup_reason="User")
        assert resp.hangup_reason == "User"

    def test_hangup_reason_robot(self) -> None:
        """hangup_reason='Robot' is accepted."""
        resp = self._build_short(hangup_reason="Robot")
        assert resp.hangup_reason == "Robot"

    def test_hangup_reason_nullable(self) -> None:
        """hangup_reason can be None."""
        resp = self._build_short(hangup_reason=None)
        assert resp.hangup_reason is None

    def test_duration_info_present(self) -> None:
        """duration_info is a DurationInfo object."""
        resp = self._build_short()
        assert isinstance(resp.duration_info, DurationInfo)
        assert resp.duration_info.phrase_count == 5
        assert resp.duration_info.duration_seconds == 300

    def test_score_with_values(self) -> None:
        """score field contains ScoreInfo with values."""
        score = ScoreInfo(tts=4.5, asr=3.0, script=5.0)
        resp = self._build_short(score=score)
        assert resp.score is not None
        assert resp.score.tts == 4.5
        assert resp.score.asr == 3.0
        assert resp.score.script == 5.0

    def test_score_nullable(self) -> None:
        """score is None when no QC record exists."""
        resp = self._build_short(score=None)
        assert resp.score is None

    def test_annotator_id_with_value(self) -> None:
        """annotator_id is a UUID when QC record has reviewer_id."""
        reviewer = uuid4()
        resp = self._build_short(annotator_id=reviewer)
        assert resp.annotator_id == reviewer

    def test_annotator_id_nullable(self) -> None:
        """annotator_id is None when no QC record exists."""
        resp = self._build_short(annotator_id=None)
        assert resp.annotator_id is None

    def test_annotator_id_wrong_type_rejected(self) -> None:
        """annotator_id with non-UUID string is rejected."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            self._build_short(annotator_id="not-a-uuid")

    def test_duration_info_required(self) -> None:
        """duration_info is required (no default)."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            InteractionShortResponse(
                id=uuid4(),
                type=EntityType.VOICE,
                source=SourceType.ROBOT,
                project_id=uuid4(),
                created_at=datetime(2024, 1, 1, 10, 0, 0),
            )  # type: ignore[call-arg]


@pytest.mark.asyncio
async def test_list_interactions_response_includes_figma_fields(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list interactions response includes all Figma-aligned fields."""
    reviewer_id = uuid4()
    item = InteractionShortResponse(
        id=uuid4(),
        type=EntityType.VOICE,
        source=SourceType.ROBOT,
        status="completed",
        start_time=datetime(2024, 1, 1, 10, 0, 0),
        end_time=datetime(2024, 1, 1, 10, 5, 0),
        duration=300,
        dialog_length=5,
        phone_number="+1234567890",
        aiph_scenario_path="/scenario/test",
        hangup_reason="User",
        result_call="success",
        rating=None,
        feedback=None,
        is_empty=False,
        is_problem=False,
        is_error=False,
        is_transfered_to_operator=False,
        language=None,
        project_id=uuid4(),
        channel_id=uuid4(),
        created_at=datetime(2024, 1, 1, 10, 0, 0),
        duration_info=DurationInfo(phrase_count=5, duration_seconds=300),
        score=ScoreInfo(tts=4.5, asr=3.0, script=5.0),
        annotator_id=reviewer_id,
    )
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[item],
            total=1,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions")
        data = response.json()

        assert response.status_code == 200
        resp_item = data["items"][0]
        assert resp_item["aiph_scenario_path"] == "/scenario/test"
        assert resp_item["hangup_reason"] == "User"
        assert resp_item["duration_info"]["phrase_count"] == 5
        assert resp_item["duration_info"]["duration_seconds"] == 300
        assert resp_item["score"]["tts"] == 4.5
        assert resp_item["score"]["asr"] == 3.0
        assert resp_item["score"]["script"] == 5.0
        assert resp_item["annotator_id"] == str(reviewer_id)


@pytest.mark.asyncio
async def test_list_interactions_response_figma_fields_null_when_no_qc(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_interaction_short_response: InteractionShortResponse,
) -> None:
    """Test that score and annotator_id are null when no QC record exists."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[mock_interaction_short_response],
            total=1,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions")
        data = response.json()

        assert response.status_code == 200
        resp_item = data["items"][0]
        assert resp_item["score"] is None
        assert resp_item["annotator_id"] is None
        assert "duration_info" in resp_item
        assert resp_item["duration_info"]["phrase_count"] == 0
        assert resp_item["duration_info"]["duration_seconds"] == 300


@pytest.mark.asyncio
async def test_get_interaction_response_includes_figma_fields(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that get interaction detail includes Figma-aligned fields with QC data."""
    project_id = uuid4()
    channel_id = uuid4()
    reviewer_id = uuid4()
    detail = InteractionDetailResponse(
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
        aiph_scenario_path="/scenario/prod",
        aiph_channel=None,
        status="completed",
        meta_data=None,
        metric_steps=None,
        events=None,
        start_time=datetime(2024, 1, 1, 10, 0, 0),
        end_time=datetime(2024, 1, 1, 10, 5, 0),
        audio_url=None,
        hangup_reason="Robot",
        result_call="success",
        duration=300,
        dialog_length=10,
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
        duration_info=DurationInfo(phrase_count=10, duration_seconds=300),
        score=ScoreInfo(tts=4.0, asr=3.5, script=5.0),
        annotator_id=reviewer_id,
        messages=[],
        quality_controls=[],
        project=ProjectShortResponse(id=project_id, name="Test Project"),
        channel=ChannelResponse(
            id=channel_id,
            name="Test Channel",
            project_id=project_id,
            created_at=datetime(2024, 1, 1, 10, 0, 0),
            updated_at=datetime(2024, 1, 1, 10, 0, 0),
        ),
        deltam_meta=None,
        genesys_meta=None,
        rasa_meta=None,
        llm_meta=None,
    )
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_interaction.return_value = detail
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/{detail.id}")
        data = response.json()

        assert response.status_code == 200
        assert data["hangup_reason"] == "Robot"
        assert data["duration_info"]["phrase_count"] == 10
        assert data["duration_info"]["duration_seconds"] == 300
        assert data["score"]["tts"] == 4.0
        assert data["score"]["asr"] == 3.5
        assert data["score"]["script"] == 5.0
        assert data["annotator_id"] == str(reviewer_id)


@pytest.mark.asyncio
async def test_get_interaction_response_figma_fields_null_without_qc(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_rasa_interaction_detail_response: InteractionDetailResponse,
) -> None:
    """Test that detail score/annotator are null when no QC record."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_interaction.return_value = mock_rasa_interaction_detail_response
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/{mock_rasa_interaction_detail_response.id}")
        data = response.json()

        assert response.status_code == 200
        assert data["score"] is None
        assert data["annotator_id"] is None
        assert data["duration_info"]["phrase_count"] == 0
        assert data["duration_info"]["duration_seconds"] == 300


class TestInteractionServiceExtractScoreAndAnnotator:
    """Tests for InteractionService._extract_score_and_annotator."""

    def test_empty_qc_list_returns_none(self) -> None:
        """Empty quality_controls list returns (None, None)."""
        from app.services.interaction import InteractionService

        score, annotator_id = InteractionService._extract_score_and_annotator([])
        assert score is None
        assert annotator_id is None

    def test_qc_with_all_scores(self) -> None:
        """QC record with all scores produces ScoreInfo with values."""
        from app.services.interaction import InteractionService

        qc = MagicMock()
        qc.tts_score = 4.5
        qc.asr_score = 3.0
        qc.script_score = 5.0
        qc.reviewer_id = uuid4()

        score, annotator_id = InteractionService._extract_score_and_annotator([qc])
        assert score is not None
        assert score.tts == 4.5
        assert score.asr == 3.0
        assert score.script == 5.0
        assert annotator_id == qc.reviewer_id

    def test_qc_with_null_scores(self) -> None:
        """QC record with null scores produces ScoreInfo with None values."""
        from app.services.interaction import InteractionService

        qc = MagicMock()
        qc.tts_score = None
        qc.asr_score = None
        qc.script_score = None
        qc.reviewer_id = None

        score, annotator_id = InteractionService._extract_score_and_annotator([qc])
        assert score is not None
        assert score.tts is None
        assert score.asr is None
        assert score.script is None
        assert annotator_id is None

    def test_qc_with_partial_scores(self) -> None:
        """QC record with some scores null."""
        from app.services.interaction import InteractionService

        qc = MagicMock()
        qc.tts_score = 4.5
        qc.asr_score = None
        qc.script_score = 3.0
        qc.reviewer_id = uuid4()

        score, annotator_id = InteractionService._extract_score_and_annotator([qc])
        assert score is not None
        assert score.tts == 4.5
        assert score.asr is None
        assert score.script == 3.0

    def test_multiple_qc_records_uses_first(self) -> None:
        """When multiple QC records exist, uses the first one."""
        from app.services.interaction import InteractionService

        qc1 = MagicMock()
        qc1.tts_score = 4.5
        qc1.asr_score = 3.0
        qc1.script_score = 5.0
        qc1.reviewer_id = uuid4()

        qc2 = MagicMock()
        qc2.tts_score = 1.0
        qc2.asr_score = 1.0
        qc2.script_score = 1.0
        qc2.reviewer_id = uuid4()

        score, annotator_id = InteractionService._extract_score_and_annotator([qc1, qc2])
        assert score is not None
        assert score.tts == 4.5
        assert annotator_id == qc1.reviewer_id


# ==================== RASA Filter Tests (Task 029) ====================


class TestRasaFilterRepositoryScenarioPath:
    """Tests for aiph_scenario_path filter in InteractionRepository."""

    @staticmethod
    def _setup_mock_session() -> AsyncMock:
        mock_session = AsyncMock(spec=AsyncSession)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_result.scalar_one.return_value = 0
        mock_session.execute.return_value = mock_result
        return mock_session

    @staticmethod
    def _make_repo(mock_session: AsyncMock) -> Any:
        from app.infra.db.repositories.interaction import InteractionRepository

        return InteractionRepository(mock_session)

    @staticmethod
    def _extract_sql(mock_session: AsyncMock) -> str:
        query = mock_session.execute.call_args[0][0]
        return str(query.compile(compile_kwargs={"literal_binds": True}))

    @pytest.mark.asyncio
    async def test_get_list_with_scenario_path_filter(self) -> None:
        """get_list with aiph_scenario_path produces WHERE clause."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(aiph_scenario_path="/scenario/test")

        sql = self._extract_sql(mock_session)
        assert "aiph_scenario_path" in sql.lower()

    @pytest.mark.asyncio
    async def test_get_list_without_scenario_path_no_filter(self) -> None:
        """get_list without aiph_scenario_path does not add WHERE clause for it."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list()

        sql = self._extract_sql(mock_session)
        where_idx = sql.upper().find("WHERE")
        if where_idx != -1:
            where_clause = sql.lower()[where_idx:]
            assert "aiph_scenario_path" not in where_clause
        # Column appears in SELECT list, but no WHERE filter

    @pytest.mark.asyncio
    async def test_get_total_count_with_scenario_path(self) -> None:
        """get_total_count with aiph_scenario_path produces WHERE clause."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_total_count(aiph_scenario_path="/scenario/test")

        sql = self._extract_sql(mock_session)
        assert "aiph_scenario_path" in sql.lower()


class TestRasaFilterRepositoryHangupReason:
    """Tests for hangup_reason filter in InteractionRepository."""

    @staticmethod
    def _setup_mock_session() -> AsyncMock:
        mock_session = AsyncMock(spec=AsyncSession)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_result.scalar_one.return_value = 0
        mock_session.execute.return_value = mock_result
        return mock_session

    @staticmethod
    def _make_repo(mock_session: AsyncMock) -> Any:
        from app.infra.db.repositories.interaction import InteractionRepository

        return InteractionRepository(mock_session)

    @staticmethod
    def _extract_sql(mock_session: AsyncMock) -> str:
        query = mock_session.execute.call_args[0][0]
        return str(query.compile(compile_kwargs={"literal_binds": True}))

    @pytest.mark.asyncio
    async def test_get_list_with_hangup_reason_filter(self) -> None:
        """get_list with hangup_reason produces WHERE clause."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(hangup_reason="User")

        sql = self._extract_sql(mock_session)
        assert "hangup_reason" in sql.lower()

    @pytest.mark.asyncio
    async def test_get_list_without_hangup_reason_no_filter(self) -> None:
        """get_list without hangup_reason does not filter by it."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list()

        sql = self._extract_sql(mock_session)
        where_idx = sql.lower().find("where")
        if where_idx != -1:
            where_clause = sql.lower()[where_idx:]
            assert "hangup_reason" not in where_clause

    @pytest.mark.asyncio
    async def test_get_total_count_with_hangup_reason(self) -> None:
        """get_total_count with hangup_reason produces WHERE clause."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_total_count(hangup_reason="Robot")

        sql = self._extract_sql(mock_session)
        assert "hangup_reason" in sql.lower()


class TestRasaFilterRepositoryInteractionRating:
    """Tests for interaction.rating filter (exact match, not IN)."""

    @staticmethod
    def _setup_mock_session() -> AsyncMock:
        mock_session = AsyncMock(spec=AsyncSession)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_result.scalar_one.return_value = 0
        mock_session.execute.return_value = mock_result
        return mock_session

    @staticmethod
    def _make_repo(mock_session: AsyncMock) -> Any:
        from app.infra.db.repositories.interaction import InteractionRepository

        return InteractionRepository(mock_session)

    @staticmethod
    def _extract_sql(mock_session: AsyncMock) -> str:
        query = mock_session.execute.call_args[0][0]
        return str(query.compile(compile_kwargs={"literal_binds": True}))

    @pytest.mark.asyncio
    async def test_get_list_with_rating_uses_equality_not_in(self) -> None:
        """get_list with rating uses = predicate, not IN."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(rating="good")

        sql = self._extract_sql(mock_session).lower()
        assert "rating" in sql
        assert "rating in (" not in sql
        assert "= 'good'" in sql or "= 'good'" in sql.replace(" ", "")

    @pytest.mark.asyncio
    async def test_get_list_without_rating_no_filter(self) -> None:
        """get_list without rating does not filter by interaction.rating."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list()

        sql = self._extract_sql(mock_session).lower()
        where_idx = sql.find("where")
        if where_idx != -1:
            where_clause = sql[where_idx:]
            assert "rating" not in where_clause


class TestRasaFilterRepositoryDialogLengthRange:
    """Tests for dialog_length range filter (min/max) in InteractionRepository."""

    @staticmethod
    def _setup_mock_session() -> AsyncMock:
        mock_session = AsyncMock(spec=AsyncSession)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_result.scalar_one.return_value = 0
        mock_session.execute.return_value = mock_result
        return mock_session

    @staticmethod
    def _make_repo(mock_session: AsyncMock) -> Any:
        from app.infra.db.repositories.interaction import InteractionRepository

        return InteractionRepository(mock_session)

    @staticmethod
    def _extract_sql(mock_session: AsyncMock) -> str:
        query = mock_session.execute.call_args[0][0]
        return str(query.compile(compile_kwargs={"literal_binds": True}))

    @pytest.mark.asyncio
    async def test_get_list_with_dialog_length_min(self) -> None:
        """get_list with dialog_length_min produces >= filter."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(dialog_length_min=5)

        sql = self._extract_sql(mock_session)
        assert "dialog_length" in sql.lower()
        assert ">=" in sql

    @pytest.mark.asyncio
    async def test_get_list_with_dialog_length_max(self) -> None:
        """get_list with dialog_length_max produces <= filter."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(dialog_length_max=20)

        sql = self._extract_sql(mock_session)
        assert "dialog_length" in sql.lower()
        assert "<=" in sql

    @pytest.mark.asyncio
    async def test_get_list_with_both_dialog_length_min_and_max(self) -> None:
        """get_list with both min and max produces range filter."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(dialog_length_min=5, dialog_length_max=20)

        sql = self._extract_sql(mock_session)
        assert ">=" in sql
        assert "<=" in sql

    @pytest.mark.asyncio
    async def test_get_list_without_dialog_length_range_no_filter(self) -> None:
        """get_list without dialog_length range params does not add range filters."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list()

        sql = self._extract_sql(mock_session)
        where_idx = sql.upper().find("WHERE")
        if where_idx != -1:
            where_clause = sql[where_idx:]
            assert ">=" not in where_clause or "dialog_length" not in where_clause.lower()

    @pytest.mark.asyncio
    async def test_get_total_count_with_dialog_length_range(self) -> None:
        """get_total_count with dialog_length range produces correct filters."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_total_count(dialog_length_min=3, dialog_length_max=10)

        sql = self._extract_sql(mock_session)
        assert ">=" in sql
        assert "<=" in sql


class TestRasaFilterRepositoryDurationRange:
    """Tests for duration range filter (min/max seconds) in InteractionRepository."""

    @staticmethod
    def _setup_mock_session() -> AsyncMock:
        mock_session = AsyncMock(spec=AsyncSession)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_result.scalar_one.return_value = 0
        mock_session.execute.return_value = mock_result
        return mock_session

    @staticmethod
    def _make_repo(mock_session: AsyncMock) -> Any:
        from app.infra.db.repositories.interaction import InteractionRepository

        return InteractionRepository(mock_session)

    @staticmethod
    def _extract_sql(mock_session: AsyncMock) -> str:
        query = mock_session.execute.call_args[0][0]
        return str(query.compile(compile_kwargs={"literal_binds": True}))

    @pytest.mark.asyncio
    async def test_list_interactions_filter_duration_min(self) -> None:
        """get_list with duration_min produces >= filter on duration."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(duration_min=30)

        sql = self._extract_sql(mock_session).lower()
        assert "duration" in sql
        assert ">=" in sql

    @pytest.mark.asyncio
    async def test_list_interactions_filter_duration_max(self) -> None:
        """get_list with duration_max produces <= filter on duration."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(duration_max=120)

        sql = self._extract_sql(mock_session).lower()
        assert "duration" in sql
        assert "<=" in sql

    @pytest.mark.asyncio
    async def test_list_interactions_filter_duration_range(self) -> None:
        """get_list with duration_min and duration_max produces range filter."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(duration_min=30, duration_max=120)

        sql = self._extract_sql(mock_session)
        assert ">=" in sql
        assert "<=" in sql
        assert "duration" in sql.lower()


class TestRasaFilterRepositoryResultCallMultiSelect:
    """Tests for result_call multi-select filter in InteractionRepository."""

    @staticmethod
    def _setup_mock_session() -> AsyncMock:
        mock_session = AsyncMock(spec=AsyncSession)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_result.scalar_one.return_value = 0
        mock_session.execute.return_value = mock_result
        return mock_session

    @staticmethod
    def _make_repo(mock_session: AsyncMock) -> Any:
        from app.infra.db.repositories.interaction import InteractionRepository

        return InteractionRepository(mock_session)

    @staticmethod
    def _extract_sql(mock_session: AsyncMock) -> str:
        query = mock_session.execute.call_args[0][0]
        return str(query.compile(compile_kwargs={"literal_binds": True}))

    @pytest.mark.asyncio
    async def test_get_list_with_single_result_call(self) -> None:
        """get_list with single result_call uses IN clause."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(result_call=["success"])

        sql = self._extract_sql(mock_session)
        assert "result_call" in sql.lower()
        assert "IN" in sql.upper()

    @pytest.mark.asyncio
    async def test_get_list_with_multiple_result_call(self) -> None:
        """get_list with multiple result_call values uses IN clause."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(result_call=["success", "failure", "timeout"])

        sql = self._extract_sql(mock_session)
        sql_upper = sql.upper()
        assert "IN" in sql_upper
        assert "success" in sql
        assert "failure" in sql
        assert "timeout" in sql

    @pytest.mark.asyncio
    async def test_get_list_without_result_call_no_in(self) -> None:
        """get_list without result_call does not produce IN clause for result_call."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list()

        sql = self._extract_sql(mock_session)
        where_idx = sql.upper().find("WHERE")
        if where_idx != -1:
            where_clause = sql[where_idx:]
            assert "result_call" not in where_clause.lower()

    @pytest.mark.asyncio
    async def test_get_total_count_with_result_call_multi(self) -> None:
        """get_total_count with result_call uses IN clause."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_total_count(result_call=["success", "noanswer"])

        sql = self._extract_sql(mock_session)
        assert "IN" in sql.upper()


class TestRasaFilterRepositoryScoreFilters:
    """Tests for score filters (tts/asr/script/ai) in InteractionRepository."""

    @staticmethod
    def _setup_mock_session() -> AsyncMock:
        mock_session = AsyncMock(spec=AsyncSession)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_result.scalar_one.return_value = 0
        mock_session.execute.return_value = mock_result
        return mock_session

    @staticmethod
    def _make_repo(mock_session: AsyncMock) -> Any:
        from app.infra.db.repositories.interaction import InteractionRepository

        return InteractionRepository(mock_session)

    @staticmethod
    def _extract_sql(mock_session: AsyncMock) -> str:
        query = mock_session.execute.call_args[0][0]
        return str(query.compile(compile_kwargs={"literal_binds": True}))

    @pytest.mark.asyncio
    async def test_get_list_with_tts_score_builds_exists(self) -> None:
        """get_list with tts_score produces EXISTS subquery on quality_control."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(tts_score=[3])

        sql = self._extract_sql(mock_session)
        assert "EXISTS" in sql.upper()
        assert "interaction_quality_control" in sql.lower()
        assert "tts_score" in sql.lower()

    @pytest.mark.asyncio
    async def test_get_list_with_asr_score_builds_exists(self) -> None:
        """get_list with asr_score produces EXISTS subquery."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(asr_score=[1, 2])

        sql = self._extract_sql(mock_session)
        assert "EXISTS" in sql.upper()
        assert "asr_score" in sql.lower()

    @pytest.mark.asyncio
    async def test_get_list_with_script_score_builds_exists(self) -> None:
        """get_list with script_score produces EXISTS subquery."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(script_score=[2, 3])

        sql = self._extract_sql(mock_session)
        assert "EXISTS" in sql.upper()
        assert "script_score" in sql.lower()

    @pytest.mark.asyncio
    async def test_get_list_with_ai_score_builds_exists(self) -> None:
        """get_list with ai_score produces EXISTS subquery."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(ai_score=[1])

        sql = self._extract_sql(mock_session)
        assert "EXISTS" in sql.upper()
        assert "ai_score" in sql.lower()

    @pytest.mark.asyncio
    async def test_get_list_with_multiple_scores_combined(self) -> None:
        """get_list with multiple score filters combines them in one EXISTS."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(tts_score=[3], asr_score=[2, 3])

        sql = self._extract_sql(mock_session)
        assert "EXISTS" in sql.upper()
        assert "tts_score" in sql.lower()
        assert "asr_score" in sql.lower()

    @pytest.mark.asyncio
    async def test_get_list_without_scores_no_exists_for_qc(self) -> None:
        """get_list without score filters does not produce EXISTS on quality_control."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list()

        sql = self._extract_sql(mock_session)
        assert "interaction_quality_control" not in sql.lower()

    @pytest.mark.asyncio
    async def test_get_total_count_with_score_builds_exists(self) -> None:
        """get_total_count with score filters produces EXISTS subquery."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_total_count(tts_score=[1, 3])

        sql = self._extract_sql(mock_session)
        assert "EXISTS" in sql.upper()
        assert "tts_score" in sql.lower()


class TestRasaFilterRepositoryReviewerId:
    """Tests for reviewer_id (annotator) filter in InteractionRepository."""

    @staticmethod
    def _setup_mock_session() -> AsyncMock:
        mock_session = AsyncMock(spec=AsyncSession)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_result.scalar_one.return_value = 0
        mock_session.execute.return_value = mock_result
        return mock_session

    @staticmethod
    def _make_repo(mock_session: AsyncMock) -> Any:
        from app.infra.db.repositories.interaction import InteractionRepository

        return InteractionRepository(mock_session)

    @staticmethod
    def _extract_sql(mock_session: AsyncMock) -> str:
        query = mock_session.execute.call_args[0][0]
        return str(query.compile(compile_kwargs={"literal_binds": True}))

    @pytest.mark.asyncio
    async def test_get_list_with_reviewer_id_builds_exists(self) -> None:
        """get_list with reviewer_id produces EXISTS subquery on quality_control."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        rid = uuid4()
        await repo.get_list(reviewer_id=rid)

        sql = self._extract_sql(mock_session)
        assert "EXISTS" in sql.upper()
        assert "reviewer_id" in sql.lower()

    @pytest.mark.asyncio
    async def test_get_list_without_reviewer_id_no_qc_exists(self) -> None:
        """get_list without reviewer_id does not produce EXISTS on quality_control."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list()

        sql = self._extract_sql(mock_session)
        assert "reviewer_id" not in sql.lower()

    @pytest.mark.asyncio
    async def test_get_total_count_with_reviewer_id(self) -> None:
        """get_total_count with reviewer_id produces EXISTS subquery."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        rid = uuid4()
        await repo.get_total_count(reviewer_id=rid)

        sql = self._extract_sql(mock_session)
        assert "EXISTS" in sql.upper()
        assert "reviewer_id" in sql.lower()


class TestRasaFilterServiceForwarding:
    """Tests that InteractionService correctly forwards new RASA filter params to repository."""

    @pytest.mark.asyncio
    async def test_service_forwards_scenario_path(self) -> None:
        """Service.list_interactions passes aiph_scenario_path to repo."""
        from app.services.interaction import InteractionService

        mock_session = AsyncMock(spec=AsyncSession)
        service = InteractionService(mock_session)
        mock_repo = AsyncMock()
        mock_repo.get_list.return_value = []
        mock_repo.get_total_count.return_value = 0
        service._repo = mock_repo

        await service.list_interactions(aiph_scenario_path="/scenario/test")

        assert mock_repo.get_list.call_args.kwargs["aiph_scenario_path"] == "/scenario/test"
        assert mock_repo.get_total_count.call_args.kwargs["aiph_scenario_path"] == "/scenario/test"

    @pytest.mark.asyncio
    async def test_service_forwards_hangup_reason(self) -> None:
        """Service.list_interactions passes hangup_reason to repo."""
        from app.services.interaction import InteractionService

        mock_session = AsyncMock(spec=AsyncSession)
        service = InteractionService(mock_session)
        mock_repo = AsyncMock()
        mock_repo.get_list.return_value = []
        mock_repo.get_total_count.return_value = 0
        service._repo = mock_repo

        await service.list_interactions(hangup_reason="User")

        assert mock_repo.get_list.call_args.kwargs["hangup_reason"] == "User"
        assert mock_repo.get_total_count.call_args.kwargs["hangup_reason"] == "User"

    @pytest.mark.asyncio
    async def test_service_forwards_rating(self) -> None:
        """Service.list_interactions passes rating to repo."""
        from app.services.interaction import InteractionService

        mock_session = AsyncMock(spec=AsyncSession)
        service = InteractionService(mock_session)
        mock_repo = AsyncMock()
        mock_repo.get_list.return_value = []
        mock_repo.get_total_count.return_value = 0
        service._repo = mock_repo

        await service.list_interactions(rating="top")

        assert mock_repo.get_list.call_args.kwargs["rating"] == "top"
        assert mock_repo.get_total_count.call_args.kwargs["rating"] == "top"

    @pytest.mark.asyncio
    async def test_service_forwards_dialog_length_range(self) -> None:
        """Service.list_interactions passes dialog_length_min/max to repo."""
        from app.services.interaction import InteractionService

        mock_session = AsyncMock(spec=AsyncSession)
        service = InteractionService(mock_session)
        mock_repo = AsyncMock()
        mock_repo.get_list.return_value = []
        mock_repo.get_total_count.return_value = 0
        service._repo = mock_repo

        await service.list_interactions(dialog_length_min=5, dialog_length_max=20)

        list_kw = mock_repo.get_list.call_args.kwargs
        count_kw = mock_repo.get_total_count.call_args.kwargs
        assert list_kw["dialog_length_min"] == 5
        assert list_kw["dialog_length_max"] == 20
        assert count_kw["dialog_length_min"] == 5
        assert count_kw["dialog_length_max"] == 20

    @pytest.mark.asyncio
    async def test_service_forwards_duration_range(self) -> None:
        """Service.list_interactions passes duration_min/max to repo."""
        from app.services.interaction import InteractionService

        mock_session = AsyncMock(spec=AsyncSession)
        service = InteractionService(mock_session)
        mock_repo = AsyncMock()
        mock_repo.get_list.return_value = []
        mock_repo.get_total_count.return_value = 0
        service._repo = mock_repo

        await service.list_interactions(duration_min=30, duration_max=120)

        list_kw = mock_repo.get_list.call_args.kwargs
        count_kw = mock_repo.get_total_count.call_args.kwargs
        assert list_kw["duration_min"] == 30
        assert list_kw["duration_max"] == 120
        assert count_kw["duration_min"] == 30
        assert count_kw["duration_max"] == 120

    @pytest.mark.asyncio
    async def test_service_forwards_result_call_list(self) -> None:
        """Service.list_interactions passes result_call as list to repo."""
        from app.services.interaction import InteractionService

        mock_session = AsyncMock(spec=AsyncSession)
        service = InteractionService(mock_session)
        mock_repo = AsyncMock()
        mock_repo.get_list.return_value = []
        mock_repo.get_total_count.return_value = 0
        service._repo = mock_repo

        await service.list_interactions(result_call=["success", "failure"])

        assert mock_repo.get_list.call_args.kwargs["result_call"] == ["success", "failure"]
        assert mock_repo.get_total_count.call_args.kwargs["result_call"] == ["success", "failure"]

    @pytest.mark.asyncio
    async def test_service_forwards_score_filters(self) -> None:
        """Service.list_interactions passes score filters to repo."""
        from app.services.interaction import InteractionService

        mock_session = AsyncMock(spec=AsyncSession)
        service = InteractionService(mock_session)
        mock_repo = AsyncMock()
        mock_repo.get_list.return_value = []
        mock_repo.get_total_count.return_value = 0
        service._repo = mock_repo

        await service.list_interactions(tts_score=[3], asr_score=[1, 2], script_score=[2], ai_score=[1, 3])

        list_kw = mock_repo.get_list.call_args.kwargs
        assert list_kw["tts_score"] == [3]
        assert list_kw["asr_score"] == [1, 2]
        assert list_kw["script_score"] == [2]
        assert list_kw["ai_score"] == [1, 3]

    @pytest.mark.asyncio
    async def test_service_forwards_reviewer_id(self) -> None:
        """Service.list_interactions passes reviewer_id to repo."""
        from app.services.interaction import InteractionService

        mock_session = AsyncMock(spec=AsyncSession)
        service = InteractionService(mock_session)
        mock_repo = AsyncMock()
        mock_repo.get_list.return_value = []
        mock_repo.get_total_count.return_value = 0
        service._repo = mock_repo

        rid = uuid4()
        await service.list_interactions(reviewer_id=rid)

        assert mock_repo.get_list.call_args.kwargs["reviewer_id"] == rid
        assert mock_repo.get_total_count.call_args.kwargs["reviewer_id"] == rid

    @pytest.mark.asyncio
    async def test_service_new_params_default_none(self) -> None:
        """Service.list_interactions passes None for all new params when not provided."""
        from app.services.interaction import InteractionService

        mock_session = AsyncMock(spec=AsyncSession)
        service = InteractionService(mock_session)
        mock_repo = AsyncMock()
        mock_repo.get_list.return_value = []
        mock_repo.get_total_count.return_value = 0
        service._repo = mock_repo

        await service.list_interactions()

        list_kw = mock_repo.get_list.call_args.kwargs
        assert list_kw["aiph_scenario_path"] is None
        assert list_kw["hangup_reason"] is None
        assert list_kw["dialog_length_min"] is None
        assert list_kw["dialog_length_max"] is None
        assert list_kw["duration_min"] is None
        assert list_kw["duration_max"] is None
        assert list_kw["tts_score"] is None
        assert list_kw["asr_score"] is None
        assert list_kw["script_score"] is None
        assert list_kw["ai_score"] is None
        assert list_kw["reviewer_id"] is None


class TestRasaFilterAPIEndpoint:
    """Tests for new RASA filter query parameters on GET /interactions."""

    @pytest.fixture
    def mock_db_session(self) -> MagicMock:
        return MagicMock(spec=AsyncSession)

    @pytest.fixture
    async def test_client(self, mock_db_session: MagicMock) -> AsyncGenerator[AsyncClient, None]:
        from app.api.deps import get_db_session

        async def override() -> AsyncGenerator[AsyncSession, None]:
            yield mock_db_session

        app.dependency_overrides[get_db_session] = override
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            yield ac
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_scenario_path_forwarded(self, test_client: AsyncClient) -> None:
        """aiph_scenario_path query param is forwarded to service."""
        with pytest.MonkeyPatch.context() as mp:
            mock_svc = AsyncMock()
            mock_svc.list_interactions.return_value = InteractionListResponse(items=[], total=0, offset=0, limit=20)
            mp.setattr("app.api.interactions.InteractionService", lambda db: mock_svc)

            response = await test_client.get("/interactions?aiph_scenario_path=/scenario/test")

            assert response.status_code == 200
            assert mock_svc.list_interactions.call_args.kwargs["aiph_scenario_path"] == "/scenario/test"

    @pytest.mark.asyncio
    async def test_hangup_reason_forwarded(self, test_client: AsyncClient) -> None:
        """hangup_reason query param is forwarded to service."""
        with pytest.MonkeyPatch.context() as mp:
            mock_svc = AsyncMock()
            mock_svc.list_interactions.return_value = InteractionListResponse(items=[], total=0, offset=0, limit=20)
            mp.setattr("app.api.interactions.InteractionService", lambda db: mock_svc)

            response = await test_client.get("/interactions?hangup_reason=User")

            assert response.status_code == 200
            assert mock_svc.list_interactions.call_args.kwargs["hangup_reason"] == "User"

    @pytest.mark.asyncio
    async def test_dialog_length_range_forwarded(self, test_client: AsyncClient) -> None:
        """dialog_length_min and dialog_length_max query params are forwarded."""
        with pytest.MonkeyPatch.context() as mp:
            mock_svc = AsyncMock()
            mock_svc.list_interactions.return_value = InteractionListResponse(items=[], total=0, offset=0, limit=20)
            mp.setattr("app.api.interactions.InteractionService", lambda db: mock_svc)

            response = await test_client.get("/interactions?dialog_length_min=5&dialog_length_max=20")

            assert response.status_code == 200
            kw = mock_svc.list_interactions.call_args.kwargs
            assert kw["dialog_length_min"] == 5
            assert kw["dialog_length_max"] == 20

    @pytest.mark.asyncio
    async def test_duration_range_forwarded(self, test_client: AsyncClient) -> None:
        """duration_min and duration_max query params are forwarded."""
        with pytest.MonkeyPatch.context() as mp:
            mock_svc = AsyncMock()
            mock_svc.list_interactions.return_value = InteractionListResponse(items=[], total=0, offset=0, limit=20)
            mp.setattr("app.api.interactions.InteractionService", lambda db: mock_svc)

            response = await test_client.get("/interactions?duration_min=30&duration_max=120")

            assert response.status_code == 200
            kw = mock_svc.list_interactions.call_args.kwargs
            assert kw["duration_min"] == 30
            assert kw["duration_max"] == 120

    @pytest.mark.asyncio
    async def test_result_call_multi_select_forwarded(self, test_client: AsyncClient) -> None:
        """result_call multi-select query params are forwarded as list."""
        with pytest.MonkeyPatch.context() as mp:
            mock_svc = AsyncMock()
            mock_svc.list_interactions.return_value = InteractionListResponse(items=[], total=0, offset=0, limit=20)
            mp.setattr("app.api.interactions.InteractionService", lambda db: mock_svc)

            response = await test_client.get("/interactions?result_call=success&result_call=failure")

            assert response.status_code == 200
            assert mock_svc.list_interactions.call_args.kwargs["result_call"] == ["success", "failure"]

    @pytest.mark.asyncio
    async def test_tts_score_multi_select_forwarded(self, test_client: AsyncClient) -> None:
        """tts_score multi-select query params are forwarded as list of int."""
        with pytest.MonkeyPatch.context() as mp:
            mock_svc = AsyncMock()
            mock_svc.list_interactions.return_value = InteractionListResponse(items=[], total=0, offset=0, limit=20)
            mp.setattr("app.api.interactions.InteractionService", lambda db: mock_svc)

            response = await test_client.get("/interactions?tts_score=1&tts_score=3")

            assert response.status_code == 200
            assert mock_svc.list_interactions.call_args.kwargs["tts_score"] == [1, 3]

    @pytest.mark.asyncio
    async def test_asr_score_forwarded(self, test_client: AsyncClient) -> None:
        """asr_score query param forwarded."""
        with pytest.MonkeyPatch.context() as mp:
            mock_svc = AsyncMock()
            mock_svc.list_interactions.return_value = InteractionListResponse(items=[], total=0, offset=0, limit=20)
            mp.setattr("app.api.interactions.InteractionService", lambda db: mock_svc)

            response = await test_client.get("/interactions?asr_score=2")

            assert response.status_code == 200
            assert mock_svc.list_interactions.call_args.kwargs["asr_score"] == [2]

    @pytest.mark.asyncio
    async def test_script_score_forwarded(self, test_client: AsyncClient) -> None:
        """script_score query param forwarded."""
        with pytest.MonkeyPatch.context() as mp:
            mock_svc = AsyncMock()
            mock_svc.list_interactions.return_value = InteractionListResponse(items=[], total=0, offset=0, limit=20)
            mp.setattr("app.api.interactions.InteractionService", lambda db: mock_svc)

            response = await test_client.get("/interactions?script_score=1&script_score=2&script_score=3")

            assert response.status_code == 200
            assert mock_svc.list_interactions.call_args.kwargs["script_score"] == [1, 2, 3]

    @pytest.mark.asyncio
    async def test_ai_score_forwarded(self, test_client: AsyncClient) -> None:
        """ai_score query param forwarded."""
        with pytest.MonkeyPatch.context() as mp:
            mock_svc = AsyncMock()
            mock_svc.list_interactions.return_value = InteractionListResponse(items=[], total=0, offset=0, limit=20)
            mp.setattr("app.api.interactions.InteractionService", lambda db: mock_svc)

            response = await test_client.get("/interactions?ai_score=3")

            assert response.status_code == 200
            assert mock_svc.list_interactions.call_args.kwargs["ai_score"] == [3]

    @pytest.mark.asyncio
    async def test_reviewer_id_forwarded(self, test_client: AsyncClient) -> None:
        """reviewer_id query param forwarded as UUID."""
        with pytest.MonkeyPatch.context() as mp:
            mock_svc = AsyncMock()
            mock_svc.list_interactions.return_value = InteractionListResponse(items=[], total=0, offset=0, limit=20)
            mp.setattr("app.api.interactions.InteractionService", lambda db: mock_svc)

            rid = uuid4()
            response = await test_client.get(f"/interactions?reviewer_id={rid}")

            assert response.status_code == 200
            assert mock_svc.list_interactions.call_args.kwargs["reviewer_id"] == rid

    @pytest.mark.asyncio
    async def test_all_new_filters_default_none(self, test_client: AsyncClient) -> None:
        """New filter params default to None when not provided."""
        with pytest.MonkeyPatch.context() as mp:
            mock_svc = AsyncMock()
            mock_svc.list_interactions.return_value = InteractionListResponse(items=[], total=0, offset=0, limit=20)
            mp.setattr("app.api.interactions.InteractionService", lambda db: mock_svc)

            response = await test_client.get("/interactions")

            assert response.status_code == 200
            kw = mock_svc.list_interactions.call_args.kwargs
            assert kw["aiph_scenario_path"] is None
            assert kw["hangup_reason"] is None
            assert kw["dialog_length_min"] is None
            assert kw["dialog_length_max"] is None
            assert kw["duration_min"] is None
            assert kw["duration_max"] is None
            assert kw["tts_score"] is None
            assert kw["asr_score"] is None
            assert kw["script_score"] is None
            assert kw["ai_score"] is None
            assert kw["reviewer_id"] is None

    @pytest.mark.asyncio
    async def test_combined_filters(self, test_client: AsyncClient) -> None:
        """All new filters can be combined with existing ones."""
        pid = uuid4()
        rid = uuid4()
        with pytest.MonkeyPatch.context() as mp:
            mock_svc = AsyncMock()
            mock_svc.list_interactions.return_value = InteractionListResponse(items=[], total=0, offset=0, limit=20)
            mp.setattr("app.api.interactions.InteractionService", lambda db: mock_svc)

            response = await test_client.get(
                f"/interactions?project_id={pid}"
                "&start_date=2026-01-01T00:00:00Z"
                "&end_date=2026-12-31T23:59:59Z"
                "&phone_number=1234"
                "&aiph_scenario_path=/scenario/a"
                "&hangup_reason=Robot"
                "&dialog_length_min=2"
                "&dialog_length_max=50"
                "&result_call=success&result_call=noanswer"
                "&tts_score=3&asr_score=1&asr_score=2"
                f"&reviewer_id={rid}"
            )

            assert response.status_code == 200
            kw = mock_svc.list_interactions.call_args.kwargs
            assert kw["project_id"] == pid
            assert kw["phone_number"] == "1234"
            assert kw["aiph_scenario_path"] == "/scenario/a"
            assert kw["hangup_reason"] == "Robot"
            assert kw["dialog_length_min"] == 2
            assert kw["dialog_length_max"] == 50
            assert kw["result_call"] == ["success", "noanswer"]
            assert kw["tts_score"] == [3]
            assert kw["asr_score"] == [1, 2]
            assert kw["reviewer_id"] == rid

    @pytest.mark.asyncio
    async def test_invalid_dialog_length_min_negative(self, test_client: AsyncClient) -> None:
        """dialog_length_min with negative value returns 400."""
        response = await test_client.get("/interactions?dialog_length_min=-1")
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_invalid_dialog_length_max_negative(self, test_client: AsyncClient) -> None:
        """dialog_length_max with negative value returns 400."""
        response = await test_client.get("/interactions?dialog_length_max=-5")
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_invalid_duration_min_negative(self, test_client: AsyncClient) -> None:
        """duration_min with negative value returns 400."""
        response = await test_client.get("/interactions?duration_min=-1")
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_invalid_duration_max_negative(self, test_client: AsyncClient) -> None:
        """duration_max with negative value returns 400."""
        response = await test_client.get("/interactions?duration_max=-1")
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_invalid_duration_non_integer(self, test_client: AsyncClient) -> None:
        """duration_min with non-integer value returns 400."""
        response = await test_client.get("/interactions?duration_min=abc")
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_invalid_reviewer_id_format(self, test_client: AsyncClient) -> None:
        """reviewer_id with invalid UUID format returns 400."""
        response = await test_client.get("/interactions?reviewer_id=not-a-uuid")
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_invalid_tts_score_non_int(self, test_client: AsyncClient) -> None:
        """tts_score with non-integer value returns 400."""
        response = await test_client.get("/interactions?tts_score=abc")
        assert response.status_code == 400


class TestRasaFilterSchemaValidation:
    """Tests for InteractionFilterParams schema validation of new fields."""

    def test_aiph_scenario_path_accepted(self) -> None:
        from app.schemas.interaction import InteractionFilterParams

        params = InteractionFilterParams(aiph_scenario_path="/scenario/x")
        assert params.aiph_scenario_path == "/scenario/x"

    def test_aiph_scenario_path_too_long_rejected(self) -> None:
        from pydantic import ValidationError

        from app.schemas.interaction import InteractionFilterParams

        with pytest.raises(ValidationError):
            InteractionFilterParams(aiph_scenario_path="x" * 501)

    def test_hangup_reason_accepted(self) -> None:
        from app.schemas.interaction import InteractionFilterParams

        params = InteractionFilterParams(hangup_reason="User")
        assert params.hangup_reason == "User"

    def test_hangup_reason_too_long_rejected(self) -> None:
        from pydantic import ValidationError

        from app.schemas.interaction import InteractionFilterParams

        with pytest.raises(ValidationError):
            InteractionFilterParams(hangup_reason="x" * 101)

    def test_dialog_length_min_accepted(self) -> None:
        from app.schemas.interaction import InteractionFilterParams

        params = InteractionFilterParams(dialog_length_min=0)
        assert params.dialog_length_min == 0

    def test_dialog_length_min_negative_rejected(self) -> None:
        from pydantic import ValidationError

        from app.schemas.interaction import InteractionFilterParams

        with pytest.raises(ValidationError):
            InteractionFilterParams(dialog_length_min=-1)

    def test_dialog_length_max_accepted(self) -> None:
        from app.schemas.interaction import InteractionFilterParams

        params = InteractionFilterParams(dialog_length_max=100)
        assert params.dialog_length_max == 100

    def test_dialog_length_max_negative_rejected(self) -> None:
        from pydantic import ValidationError

        from app.schemas.interaction import InteractionFilterParams

        with pytest.raises(ValidationError):
            InteractionFilterParams(dialog_length_max=-1)

    def test_duration_min_accepted(self) -> None:
        from app.schemas.interaction import InteractionFilterParams

        params = InteractionFilterParams(duration_min=0)
        assert params.duration_min == 0

    def test_duration_min_negative_rejected(self) -> None:
        from pydantic import ValidationError

        from app.schemas.interaction import InteractionFilterParams

        with pytest.raises(ValidationError):
            InteractionFilterParams(duration_min=-1)

    def test_duration_max_negative_rejected(self) -> None:
        from pydantic import ValidationError

        from app.schemas.interaction import InteractionFilterParams

        with pytest.raises(ValidationError):
            InteractionFilterParams(duration_max=-1)

    def test_result_call_list_accepted(self) -> None:
        from app.schemas.interaction import InteractionFilterParams

        params = InteractionFilterParams(result_call=["success", "failure"])
        assert params.result_call == ["success", "failure"]

    def test_result_call_none_default(self) -> None:
        from app.schemas.interaction import InteractionFilterParams

        params = InteractionFilterParams()
        assert params.result_call is None

    def test_tts_score_list_accepted(self) -> None:
        from app.schemas.interaction import InteractionFilterParams

        params = InteractionFilterParams(tts_score=[1, 2, 3])
        assert params.tts_score == [1, 2, 3]

    def test_asr_score_list_accepted(self) -> None:
        from app.schemas.interaction import InteractionFilterParams

        params = InteractionFilterParams(asr_score=[1])
        assert params.asr_score == [1]

    def test_script_score_list_accepted(self) -> None:
        from app.schemas.interaction import InteractionFilterParams

        params = InteractionFilterParams(script_score=[2, 3])
        assert params.script_score == [2, 3]

    def test_ai_score_list_accepted(self) -> None:
        from app.schemas.interaction import InteractionFilterParams

        params = InteractionFilterParams(ai_score=[3])
        assert params.ai_score == [3]

    def test_reviewer_id_accepted(self) -> None:
        from app.schemas.interaction import InteractionFilterParams

        rid = uuid4()
        params = InteractionFilterParams(reviewer_id=rid)
        assert params.reviewer_id == rid

    def test_reviewer_id_invalid_rejected(self) -> None:
        from pydantic import ValidationError

        from app.schemas.interaction import InteractionFilterParams

        with pytest.raises(ValidationError):
            InteractionFilterParams(reviewer_id="not-a-uuid")  # type: ignore[arg-type]

    def test_all_new_fields_default_none(self) -> None:
        from app.schemas.interaction import InteractionFilterParams

        params = InteractionFilterParams()
        assert params.aiph_scenario_path is None
        assert params.hangup_reason is None
        assert params.dialog_length_min is None
        assert params.dialog_length_max is None
        assert params.result_call is None
        assert params.tts_score is None
        assert params.asr_score is None
        assert params.script_score is None
        assert params.ai_score is None
        assert params.reviewer_id is None


# ==================== InteractionListResponse filter field Tests (Task 038) ====================


class TestInteractionListResponseNoFilterField:
    """Tests that InteractionListResponse no longer contains a filter field."""

    def test_no_filter_field_in_schema(self) -> None:
        resp = InteractionListResponse(items=[], total=0, offset=0, limit=20)
        dumped = resp.model_dump(mode="json")
        assert "filter" not in dumped

    def test_response_only_has_items_total_offset_limit(self) -> None:
        resp = InteractionListResponse(items=[], total=0, offset=0, limit=20)
        assert set(resp.model_dump().keys()) == {"items", "total", "offset", "limit"}


# ==================== Hardcoded filter options Tests (Task 038) ====================


EXPECTED_FILTER_KEYS = {
    "status",
    "source",
    "result_call",
    "language",
    "aiph_scenario_path",
    "hangup_reason",
    "rating",
    "channel_id",
    "start_date",
    "dialog_length",
    "duration",
    "tts_score",
    "asr_score",
    "script_score",
    "ai_score",
    "reviewer_id",
    "channel_name",
    "tools_used",
    "feedback",
    "type",
}


@pytest.mark.asyncio
async def test_list_interactions_response_has_no_filter_field(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """List response must NOT contain a 'filter' key; filters are on /filter-options."""
    list_resp = InteractionListResponse(items=[], total=0, offset=0, limit=20)
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = list_resp
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions")

    assert response.status_code == 200
    data = response.json()
    assert "filter" not in data


@pytest.mark.asyncio
async def test_filter_options_endpoint_returns_all_keys(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """GET /interactions/filter-options returns all expected filter keys."""
    filter_opts: dict[str, Any] = {k: [] for k in EXPECTED_FILTER_KEYS}
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_filter_options.return_value = filter_opts
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions/filter-options")

    assert response.status_code == 200
    data = response.json()
    assert set(data.keys()) == EXPECTED_FILTER_KEYS


@pytest.mark.asyncio
async def test_filter_options_endpoint_without_project_id(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """GET /interactions/filter-options works without project_id (global scope)."""
    filter_opts: dict[str, Any] = {k: [] for k in EXPECTED_FILTER_KEYS}
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_filter_options.return_value = filter_opts
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions/filter-options")

    assert response.status_code == 200
    assert response.json() is not None


@pytest.mark.asyncio
async def test_filter_options_endpoint_with_project_id(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """GET /interactions/filter-options scoped by project_id returns correct values."""
    project_id = uuid4()
    filter_opts: dict[str, Any] = {k: [] for k in EXPECTED_FILTER_KEYS}
    filter_opts["status"] = ["completed", "failed"]
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_filter_options.return_value = filter_opts
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/filter-options?project_id={project_id}")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == ["completed", "failed"]


@pytest.mark.asyncio
async def test_filter_options_endpoint_forwards_filters_to_service(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """GET /interactions/filter-options forwards query params to service.get_filter_options."""
    project_id = uuid4()
    filter_opts: dict[str, Any] = {k: [] for k in EXPECTED_FILTER_KEYS}
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_filter_options.return_value = filter_opts
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        await test_client.get(f"/interactions/filter-options?project_id={project_id}&status=completed&language=RU")

    kw = mock_service.get_filter_options.call_args.kwargs
    assert kw["project_id"] == project_id
    assert kw["status"] == "completed"
    assert kw["language"] == LanguageType.RU


@pytest.mark.asyncio
async def test_filter_options_includes_duration_with_duration_filter(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """GET /interactions/filter-options with duration_min forwards it so duration range is scoped."""
    project_id = uuid4()
    filter_opts: dict[str, Any] = {k: [] for k in EXPECTED_FILTER_KEYS}
    filter_opts["duration"] = {"from": 30, "to": 600}
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_filter_options.return_value = filter_opts
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/filter-options?project_id={project_id}&duration_min=30")

    assert response.status_code == 200
    kw = mock_service.get_filter_options.call_args.kwargs
    assert kw["duration_min"] == 30
    assert kw["project_id"] == project_id
    data = response.json()
    assert data["duration"] == {"from": 30, "to": 600}


@pytest.mark.asyncio
async def test_filter_options_forwards_rating_param(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """GET /interactions/filter-options with rating forwards it to scope filter-options."""
    project_id = uuid4()
    filter_opts: dict[str, Any] = {k: [] for k in EXPECTED_FILTER_KEYS}
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_filter_options.return_value = filter_opts
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/filter-options?project_id={project_id}&rating=good")

    assert response.status_code == 200
    kw = mock_service.get_filter_options.call_args.kwargs
    assert kw["rating"] == "good"
    assert kw["project_id"] == project_id


@pytest.mark.asyncio
async def test_filter_options_endpoint_range_format(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """GET /interactions/filter-options returns from/to dicts for range fields."""
    filter_opts: dict[str, Any] = {k: [] for k in EXPECTED_FILTER_KEYS}
    filter_opts["start_date"] = {"from": "2024-01-01", "to": "2024-12-31"}
    filter_opts["dialog_length"] = {"from": 0, "to": 100}
    filter_opts["duration"] = {"from": 10, "to": 600}
    filter_opts["tts_score"] = {"from": 1.0, "to": 3.0}
    filter_opts["asr_score"] = {"from": 1.0, "to": 3.0}
    filter_opts["script_score"] = {"from": 1.0, "to": 3.0}
    filter_opts["ai_score"] = {"from": 1.0, "to": 3.0}
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_filter_options.return_value = filter_opts
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions/filter-options")

    assert response.status_code == 200
    data = response.json()
    for key in ("start_date", "dialog_length", "duration", "tts_score", "asr_score", "script_score", "ai_score"):
        assert isinstance(data[key], dict), f"{key} should be a range dict"
        assert "from" in data[key]
        assert "to" in data[key]


# ==================== Repository get_filter_options Tests (Task 038) ====================


class TestInteractionRepositoryGetFilterOptionsHardcoded:
    """Tests for the hardcoded get_filter_options implementation."""

    @staticmethod
    def _make_repo(mock_session: AsyncMock) -> "Any":
        from app.infra.db.repositories.interaction import InteractionRepository

        return InteractionRepository(mock_session)

    @pytest.mark.asyncio
    async def test_get_filter_options_returns_all_keys(self) -> None:
        """get_filter_options returns all expected hardcoded keys."""
        mock_session = AsyncMock(spec=AsyncSession)
        mock_result_distinct = MagicMock()
        mock_result_distinct.all.return_value = []
        mock_result_range = MagicMock()
        mock_result_range.one.return_value = (None, None)
        mock_session.execute.return_value = mock_result_distinct
        mock_session.execute.side_effect = self._multi_execute_side_effect()
        repo = self._make_repo(mock_session)
        result = await repo.get_filter_options(project_id=uuid4())
        assert set(result.keys()) == EXPECTED_FILTER_KEYS

    @pytest.mark.asyncio
    async def test_get_filter_options_global_scope(self) -> None:
        """get_filter_options works with project_id=None (global)."""
        mock_session = AsyncMock(spec=AsyncSession)
        mock_session.execute.side_effect = self._multi_execute_side_effect()
        repo = self._make_repo(mock_session)
        result = await repo.get_filter_options()
        assert set(result.keys()) == EXPECTED_FILTER_KEYS

    @pytest.mark.asyncio
    async def test_get_filter_options_multi_select_returns_lists(self) -> None:
        """Multi-select filters return lists of distinct values."""
        mock_session = AsyncMock(spec=AsyncSession)
        statuses = [("completed",), ("failed",)]
        mock_session.execute.side_effect = self._multi_execute_side_effect(distinct_values={"status": statuses})
        repo = self._make_repo(mock_session)
        result = await repo.get_filter_options(project_id=uuid4())
        assert isinstance(result["status"], list)
        assert "completed" in result["status"]
        assert "failed" in result["status"]

    @pytest.mark.asyncio
    async def test_get_filter_options_range_returns_from_to(self) -> None:
        """Range filters return {from, to} dicts."""
        mock_session = AsyncMock(spec=AsyncSession)
        mock_session.execute.side_effect = self._multi_execute_side_effect(range_values={"dialog_length": (5, 100)})
        repo = self._make_repo(mock_session)
        result = await repo.get_filter_options(project_id=uuid4())
        assert isinstance(result["dialog_length"], dict)
        assert result["dialog_length"]["from"] == 5
        assert result["dialog_length"]["to"] == 100

    @pytest.mark.asyncio
    async def test_get_filter_options_date_range_formatted(self) -> None:
        """Date-range filter returns dates formatted as YYYY-MM-DD."""
        from datetime import datetime as dt

        mock_session = AsyncMock(spec=AsyncSession)
        mock_session.execute.side_effect = self._multi_execute_side_effect(
            range_values={"start_date": (dt(2024, 1, 1), dt(2024, 12, 31))}
        )
        repo = self._make_repo(mock_session)
        result = await repo.get_filter_options(project_id=uuid4())
        assert result["start_date"] == {"from": "2024-01-01", "to": "2024-12-31"}

    @pytest.mark.asyncio
    async def test_get_filter_options_uuid_stringified(self) -> None:
        """UUID values in channel_id and reviewer_id are converted to strings."""
        uid = uuid4()
        mock_session = AsyncMock(spec=AsyncSession)
        mock_session.execute.side_effect = self._multi_execute_side_effect(
            distinct_values={"reviewer_id": [(uid,)]},
            channel_rows=[(uid, "test-channel")],
        )
        repo = self._make_repo(mock_session)
        result = await repo.get_filter_options(project_id=uuid4())
        assert result["channel_id"] == [str(uid)]
        assert result["channel_name"] == ["test-channel"]
        assert result["reviewer_id"] == [str(uid)]

    @pytest.mark.asyncio
    async def test_get_filter_options_accepts_all_filters(self) -> None:
        """get_filter_options forwards filter_kwargs to _apply_common_filters."""
        mock_session = AsyncMock(spec=AsyncSession)
        mock_session.execute.side_effect = self._multi_execute_side_effect()
        repo = self._make_repo(mock_session)
        result = await repo.get_filter_options(
            project_id=uuid4(),
            status="completed",
            source=SourceType.ROBOT,
            language=LanguageType.RU,
        )
        assert set(result.keys()) == EXPECTED_FILTER_KEYS

    @pytest.mark.asyncio
    async def test_get_filter_options_with_no_filters(self) -> None:
        """get_filter_options works when called with no filters at all."""
        mock_session = AsyncMock(spec=AsyncSession)
        mock_session.execute.side_effect = self._multi_execute_side_effect()
        repo = self._make_repo(mock_session)
        result = await repo.get_filter_options()
        assert set(result.keys()) == EXPECTED_FILTER_KEYS

    @pytest.mark.asyncio
    async def test_get_filter_options_with_rating_scopes_without_error(self) -> None:
        """get_filter_options(rating=...) runs and returns all keys (correlation-safe)."""
        mock_session = AsyncMock(spec=AsyncSession)
        mock_session.execute.side_effect = self._multi_execute_side_effect()
        repo = self._make_repo(mock_session)
        result = await repo.get_filter_options(project_id=uuid4(), rating="x")
        assert set(result.keys()) == EXPECTED_FILTER_KEYS

    @staticmethod
    def _multi_execute_side_effect(
        distinct_values: dict[str, list[tuple[Any, ...]]] | None = None,
        range_values: dict[str, tuple[Any, Any]] | None = None,
        channel_rows: list[tuple[Any, str | None]] | None = None,
    ) -> Any:
        """Build a side_effect callable matching the task order.

        Task order (sequential, no session_factory):
        0-3: skip-scan distinct (status, aiph_scenario_path, hangup_reason, rating)
        4: result_call distinct (plain DISTINCT, not skip-scan)
        4: start_date range (min/max)
        5-6: interaction ranges (dialog_length, duration)
        7-10: QC score ranges (tts_score, asr_score, script_score, ai_score)
        11: reviewer_id distinct
        12: tools_used distinct
        13: feedback union
        14: channel task (EXISTS on channel table)
        (source & language are hardcoded, no DB call)
        """
        if distinct_values is None:
            distinct_values = {}
        if range_values is None:
            range_values = {}
        if channel_rows is None:
            channel_rows = []

        task_specs: list[tuple[str, str]] = [
            ("status", "distinct"),
            ("aiph_scenario_path", "distinct"),
            ("hangup_reason", "distinct"),
            ("rating", "distinct"),
            ("result_call", "distinct"),
            ("start_date", "range"),
            ("dialog_length", "range"),
            ("duration", "range"),
            ("tts_score", "range"),
            ("asr_score", "range"),
            ("script_score", "range"),
            ("ai_score", "range"),
            ("reviewer_id", "distinct"),
            ("tools_used", "distinct"),
            ("feedback", "distinct"),
            ("channel", "channel"),
        ]

        call_count = 0

        async def _side_effect(*args: Any, **kwargs: Any) -> Any:
            nonlocal call_count
            idx = call_count
            call_count += 1
            mock_result = MagicMock()

            if idx < len(task_specs):
                key, kind = task_specs[idx]
            else:
                key, kind = "unknown", "distinct"

            if kind == "range":
                min_val, max_val = range_values.get(key, (None, None))
                mock_result.one.return_value = (min_val, max_val)
            elif kind == "channel":
                mock_result.all.return_value = channel_rows
            else:
                mock_result.all.return_value = distinct_values.get(key, [])

            return mock_result

        return _side_effect


class TestResultCallUsesDistinctNotSkipScan:
    """Verify that result_call filter-option query uses plain DISTINCT, not the recursive CTE skip-scan."""

    @pytest.mark.asyncio
    async def test_result_call_sql_contains_distinct(self) -> None:
        """The SQL emitted for result_call must contain DISTINCT and must NOT use a recursive CTE."""
        from sqlalchemy.dialects import postgresql

        from app.infra.db.repositories.interaction import InteractionRepository

        mock_session = AsyncMock(spec=AsyncSession)
        captured_statements: list[Any] = []

        async def _capture_side_effect(stmt: Any, *args: Any, **kwargs: Any) -> Any:
            captured_statements.append(stmt)
            mock_result = MagicMock()
            mock_result.all.return_value = []
            mock_result.one.return_value = (None, None)
            return mock_result

        mock_session.execute.side_effect = _capture_side_effect
        repo = InteractionRepository(mock_session)
        await repo.get_filter_options(project_id=uuid4())

        # result_call is task index 4 (after skip-scan: status, aiph_scenario_path, hangup_reason, rating)
        result_call_stmt = captured_statements[4]
        compiled = result_call_stmt.compile(
            dialect=postgresql.dialect(),  # type: ignore[no-untyped-call]
            compile_kwargs={"literal_binds": True},
        )
        sql_text = str(compiled).upper()

        assert "DISTINCT" in sql_text
        assert "RECURSIVE" not in sql_text
        assert "SKIP" not in sql_text.split("FROM")[0]

    @pytest.mark.asyncio
    async def test_skip_scan_columns_still_use_recursive_cte(self) -> None:
        """status, aiph_scenario_path, hangup_reason must still use the recursive CTE skip-scan."""
        from sqlalchemy.dialects import postgresql

        from app.infra.db.repositories.interaction import InteractionRepository

        mock_session = AsyncMock(spec=AsyncSession)
        captured_statements: list[Any] = []

        async def _capture_side_effect(stmt: Any, *args: Any, **kwargs: Any) -> Any:
            captured_statements.append(stmt)
            mock_result = MagicMock()
            mock_result.all.return_value = []
            mock_result.one.return_value = (None, None)
            return mock_result

        mock_session.execute.side_effect = _capture_side_effect
        repo = InteractionRepository(mock_session)
        await repo.get_filter_options(project_id=uuid4())

        for idx, name in [(0, "status"), (1, "aiph_scenario_path"), (2, "hangup_reason"), (3, "rating")]:
            stmt = captured_statements[idx]
            compiled = stmt.compile(
                dialect=postgresql.dialect(),  # type: ignore[no-untyped-call]
                compile_kwargs={"literal_binds": True},
            )
            sql_text = str(compiled).upper()
            assert "RECURSIVE" in sql_text, f"{name} (idx={idx}) should use recursive CTE"


# ---------------------------------------------------------------------------
# AIPL-311: channel_name field in InteractionShortResponse
# ---------------------------------------------------------------------------


class TestInteractionShortResponseChannelName:
    """Tests for channel_name field on InteractionShortResponse."""

    def _build_short(self, **overrides: Any) -> InteractionShortResponse:
        defaults: dict[str, Any] = {
            "id": uuid4(),
            "type": EntityType.VOICE,
            "source": SourceType.ROBOT,
            "status": "completed",
            "start_time": datetime(2024, 1, 1, 10, 0, 0),
            "end_time": datetime(2024, 1, 1, 10, 5, 0),
            "duration": 300,
            "dialog_length": 5,
            "phone_number": "+1234567890",
            "aiph_scenario_path": "/scenario/path",
            "hangup_reason": "User",
            "result_call": "success",
            "rating": None,
            "feedback": None,
            "is_empty": False,
            "is_problem": False,
            "is_error": False,
            "is_transfered_to_operator": False,
            "language": None,
            "project_id": uuid4(),
            "channel_id": uuid4(),
            "channel_name": None,
            "created_at": datetime(2024, 1, 1, 10, 0, 0),
            "duration_info": DurationInfo(phrase_count=5, duration_seconds=300),
            "score": None,
            "annotator_id": None,
        }
        defaults.update(overrides)
        return InteractionShortResponse(**defaults)

    def test_channel_name_present(self) -> None:
        """channel_name is populated when provided."""
        resp = self._build_short(channel_name="Sales Channel")
        assert resp.channel_name == "Sales Channel"

    def test_channel_name_null_by_default(self) -> None:
        """channel_name defaults to None."""
        resp = self._build_short()
        assert resp.channel_name is None

    def test_channel_name_null_when_channel_id_null(self) -> None:
        """channel_name is None when channel_id is also None."""
        resp = self._build_short(channel_id=None, channel_name=None)
        assert resp.channel_id is None
        assert resp.channel_name is None

    def test_channel_name_with_channel_id(self) -> None:
        """channel_name is set alongside channel_id."""
        cid = uuid4()
        resp = self._build_short(channel_id=cid, channel_name="Support")
        assert resp.channel_id == cid
        assert resp.channel_name == "Support"

    def test_channel_name_wrong_type_rejected(self) -> None:
        """channel_name with non-string type is rejected."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            self._build_short(channel_name=12345)


@pytest.mark.asyncio
async def test_list_interactions_response_includes_channel_name(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list interactions response includes channel_name when channel exists."""
    channel_id = uuid4()
    item = InteractionShortResponse(
        id=uuid4(),
        type=EntityType.VOICE,
        source=SourceType.ROBOT,
        status="completed",
        start_time=datetime(2024, 1, 1, 10, 0, 0),
        end_time=datetime(2024, 1, 1, 10, 5, 0),
        duration=300,
        dialog_length=5,
        phone_number="+1234567890",
        aiph_scenario_path="/scenario/test",
        hangup_reason="User",
        result_call="success",
        rating=None,
        feedback=None,
        is_empty=False,
        is_problem=False,
        is_error=False,
        is_transfered_to_operator=False,
        language=None,
        project_id=uuid4(),
        channel_id=channel_id,
        channel_name="Sales Channel",
        created_at=datetime(2024, 1, 1, 10, 0, 0),
        duration_info=DurationInfo(phrase_count=5, duration_seconds=300),
        score=None,
        annotator_id=None,
    )
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[item],
            total=1,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions")
        data = response.json()

        assert response.status_code == 200
        resp_item = data["items"][0]
        assert resp_item["channel_id"] == str(channel_id)
        assert resp_item["channel_name"] == "Sales Channel"


@pytest.mark.asyncio
async def test_list_interactions_response_channel_name_null_when_no_channel(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that channel_name is null when channel_id is null."""
    item = InteractionShortResponse(
        id=uuid4(),
        type=EntityType.VOICE,
        source=SourceType.ROBOT,
        status="completed",
        start_time=datetime(2024, 1, 1, 10, 0, 0),
        end_time=datetime(2024, 1, 1, 10, 5, 0),
        duration=300,
        dialog_length=5,
        phone_number="+1234567890",
        aiph_scenario_path=None,
        hangup_reason=None,
        result_call=None,
        rating=None,
        feedback=None,
        is_empty=False,
        is_problem=False,
        is_error=False,
        is_transfered_to_operator=False,
        language=None,
        project_id=uuid4(),
        channel_id=None,
        channel_name=None,
        created_at=datetime(2024, 1, 1, 10, 0, 0),
        duration_info=DurationInfo(phrase_count=5, duration_seconds=300),
        score=None,
        annotator_id=None,
    )
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[item],
            total=1,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions")
        data = response.json()

        assert response.status_code == 200
        resp_item = data["items"][0]
        assert resp_item["channel_id"] is None
        assert resp_item["channel_name"] is None


class TestInteractionServiceChannelName:
    """Tests for channel_name population in InteractionService._to_short_response()."""

    @staticmethod
    def _make_interaction(channel: Any = None, channel_id: Any = None) -> MagicMock:
        """Build a mock Interaction ORM model."""
        from app.infra.db.models.interaction import Interaction

        mock = MagicMock(spec=Interaction)
        mock.id = uuid4()
        mock.type = EntityType.VOICE
        mock.source = SourceType.ROBOT
        mock.status = "completed"
        mock.start_time = datetime(2024, 1, 1, 10, 0, 0)
        mock.end_time = datetime(2024, 1, 1, 10, 5, 0)
        mock.duration = 300
        mock.dialog_length = 5
        mock.phone_number = "+1234567890"
        mock.delivery_id = None
        mock.aiph_scenario_path = "/scenario/path"
        mock.hangup_reason = "User"
        mock.result_call = "success"
        mock.rating = None
        mock.feedback = None
        mock.is_empty = False
        mock.is_problem = False
        mock.is_error = False
        mock.is_transfered_to_operator = False
        mock.language = None
        mock.project_id = uuid4()
        mock.channel_id = channel_id
        mock.channel = channel
        mock.created_at = datetime(2024, 1, 1, 10, 0, 0)
        mock.quality_controls = []
        return mock

    def test_channel_name_populated_from_channel(self) -> None:
        """channel_name is set from channel.name when channel exists."""
        from app.services.interaction import InteractionService

        channel = MagicMock()
        channel.name = "Support Channel"
        interaction = self._make_interaction(channel=channel, channel_id=uuid4())

        service = InteractionService(MagicMock(spec=AsyncSession))
        result = service._to_short_response(interaction)

        assert result.channel_name == "Support Channel"

    def test_channel_name_null_when_no_channel(self) -> None:
        """channel_name is None when channel is None."""
        from app.services.interaction import InteractionService

        interaction = self._make_interaction(channel=None, channel_id=None)

        service = InteractionService(MagicMock(spec=AsyncSession))
        result = service._to_short_response(interaction)

        assert result.channel_name is None

    def test_channel_name_null_when_channel_id_set_but_channel_missing(self) -> None:
        """channel_name is None when channel_id exists but channel record is missing."""
        from app.services.interaction import InteractionService

        interaction = self._make_interaction(channel=None, channel_id=uuid4())

        service = InteractionService(MagicMock(spec=AsyncSession))
        result = service._to_short_response(interaction)

        assert result.channel_id is not None
        assert result.channel_name is None


# ==================== is_empty filter tests (Task 035 / AIPL-316) ====================


@pytest.mark.asyncio
async def test_list_interactions_is_empty_defaults_to_false(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """When is_empty is not provided, it defaults to False (excludes empty dialogs)."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(items=[], total=0, offset=0, limit=20)
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions")

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["is_empty"] is False


@pytest.mark.asyncio
async def test_list_interactions_is_empty_false_explicit(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Explicitly passing is_empty=false forwards False to the service."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(items=[], total=0, offset=0, limit=20)
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions?is_empty=false")

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["is_empty"] is False


@pytest.mark.asyncio
async def test_list_interactions_is_empty_true(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Passing is_empty=true forwards True to the service (include empty dialogs)."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(items=[], total=0, offset=0, limit=20)
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions?is_empty=true")

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["is_empty"] is True


@pytest.mark.asyncio
async def test_list_interactions_is_empty_invalid_value_returns_400(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Non-boolean is_empty value returns HTTP 400."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(items=[], total=0, offset=0, limit=20)
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions?is_empty=notabool")

        assert response.status_code == 400


@pytest.mark.asyncio
async def test_list_interactions_is_empty_combined_with_other_filters(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """is_empty works correctly in combination with other filters."""
    project_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(items=[], total=0, offset=0, limit=20)
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(
            f"/interactions?project_id={project_id}&status=completed&is_empty=true&language=RU"
        )

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["is_empty"] is True
        assert call_kwargs["project_id"] == project_id
        assert call_kwargs["status"] == "completed"
        assert call_kwargs["language"] == LanguageType.RU


class TestInteractionFilterParamsFullIsEmpty:
    """Tests for InteractionFilterParamsFull.is_empty field validation."""

    def test_is_empty_defaults_to_false(self) -> None:
        """is_empty defaults to False when not provided."""
        from app.schemas.interaction import InteractionFilterParamsFull

        params = InteractionFilterParamsFull()
        assert params.is_empty is False

    def test_is_empty_true_accepted(self) -> None:
        """is_empty=True is accepted."""
        from app.schemas.interaction import InteractionFilterParamsFull

        params = InteractionFilterParamsFull(is_empty=True)
        assert params.is_empty is True

    def test_is_empty_false_accepted(self) -> None:
        """is_empty=False is accepted."""
        from app.schemas.interaction import InteractionFilterParamsFull

        params = InteractionFilterParamsFull(is_empty=False)
        assert params.is_empty is False

    def test_is_empty_wrong_type_rejected(self) -> None:
        """Non-boolean is_empty is rejected by Pydantic."""
        from pydantic import ValidationError

        from app.schemas.interaction import InteractionFilterParamsFull

        with pytest.raises(ValidationError):
            InteractionFilterParamsFull.model_validate({"is_empty": "not_a_bool"})


# ==================== tools_used Field Tests ====================


@pytest.mark.asyncio
async def test_list_interactions_response_includes_tools_used(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_interaction_list_response: InteractionListResponse,
) -> None:
    """Test that list interactions response includes tools_used in items."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = mock_interaction_list_response
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions")
        data = response.json()

        assert response.status_code == 200
        assert "items" in data
        assert len(data["items"]) >= 1
        assert "tools_used" in data["items"][0]
        assert data["items"][0]["tools_used"] == []


@pytest.mark.asyncio
async def test_get_interaction_response_includes_tools_used(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_rasa_interaction_detail_response: InteractionDetailResponse,
) -> None:
    """Test that get interaction response includes tools_used field."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_interaction.return_value = mock_rasa_interaction_detail_response
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/{mock_rasa_interaction_detail_response.id}")
        data = response.json()

        assert response.status_code == 200
        assert "tools_used" in data
        assert data["tools_used"] == []


@pytest.mark.asyncio
async def test_get_interaction_response_tools_used_with_values(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_rasa_interaction_detail_response: InteractionDetailResponse,
) -> None:
    """Test that tools_used returns non-empty list when populated."""
    mock_rasa_interaction_detail_response.tools_used = ["calculator", "search"]
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_interaction.return_value = mock_rasa_interaction_detail_response
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/{mock_rasa_interaction_detail_response.id}")
        data = response.json()

        assert response.status_code == 200
        assert data["tools_used"] == ["calculator", "search"]


@pytest.mark.asyncio
async def test_list_interactions_response_includes_delivery_id(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_interaction_list_response: InteractionListResponse,
) -> None:
    """Test that list interactions response includes delivery_id in items."""
    mock_interaction_list_response.items[0].delivery_id = "delivery-123"
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = mock_interaction_list_response
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions")
        data = response.json()

        assert response.status_code == 200
        assert "delivery_id" in data["items"][0]
        assert data["items"][0]["delivery_id"] == "delivery-123"


@pytest.mark.asyncio
async def test_get_interaction_response_includes_delivery_id(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_rasa_interaction_detail_response: InteractionDetailResponse,
) -> None:
    """Test that get interaction response includes delivery_id field."""
    mock_rasa_interaction_detail_response.delivery_id = "delivery-456"
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_interaction.return_value = mock_rasa_interaction_detail_response
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/{mock_rasa_interaction_detail_response.id}")
        data = response.json()

        assert response.status_code == 200
        assert "delivery_id" in data
        assert data["delivery_id"] == "delivery-456"


class TestToolsUsedSchemaValidation:
    """Tests for tools_used field validation in interaction schemas."""

    def _build_short(self, **overrides: Any) -> InteractionShortResponse:
        defaults: dict[str, Any] = {
            "id": uuid4(),
            "type": EntityType.VOICE,
            "source": SourceType.ROBOT,
            "project_id": uuid4(),
            "created_at": datetime(2024, 1, 1, 10, 0, 0),
            "duration_info": DurationInfo(phrase_count=0, duration_seconds=None),
        }
        defaults.update(overrides)
        return InteractionShortResponse(**defaults)

    def test_tools_used_defaults_to_empty_list(self) -> None:
        """tools_used defaults to empty list when not provided."""
        item = self._build_short()
        assert item.tools_used == []

    def test_tools_used_accepts_list_of_strings(self) -> None:
        """tools_used accepts a list of strings."""
        item = self._build_short(tools_used=["calculator", "search"])
        assert item.tools_used == ["calculator", "search"]

    def test_tools_used_accepts_empty_list(self) -> None:
        """tools_used accepts an explicit empty list."""
        item = self._build_short(tools_used=[])
        assert item.tools_used == []

    def test_tools_used_wrong_type_rejected(self) -> None:
        """Non-list tools_used is rejected by Pydantic."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            self._build_short(tools_used="not_a_list")

    def test_tools_used_list_of_non_strings_rejected(self) -> None:
        """List of non-coercible items is rejected by Pydantic."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            self._build_short(tools_used=[{"key": "value"}])


class TestDeliveryIdSchemaValidation:
    """Tests for delivery_id field validation in interaction schemas."""

    def _build_short(self, **overrides: Any) -> InteractionShortResponse:
        defaults: dict[str, Any] = {
            "id": uuid4(),
            "type": EntityType.VOICE,
            "source": SourceType.ROBOT,
            "project_id": uuid4(),
            "created_at": datetime(2024, 1, 1, 10, 0, 0),
            "duration_info": DurationInfo(phrase_count=0, duration_seconds=None),
        }
        defaults.update(overrides)
        return InteractionShortResponse(**defaults)

    def test_delivery_id_defaults_to_none(self) -> None:
        """delivery_id defaults to None when not provided."""
        item = self._build_short()
        assert item.delivery_id is None

    def test_delivery_id_accepts_string(self) -> None:
        """delivery_id accepts string values."""
        item = self._build_short(delivery_id="delivery-789")
        assert item.delivery_id == "delivery-789"

    def test_delivery_id_wrong_type_rejected(self) -> None:
        """Non-string delivery_id is rejected by Pydantic."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            self._build_short(delivery_id={"bad": "type"})


# ==================== likes_count / dislikes_count / question Field Tests ====================


class TestLikesDislikesQuestionSchemaValidation:
    """Tests for likes_count, dislikes_count, question field validation in interaction schemas."""

    def _build_short(self, **overrides: Any) -> InteractionShortResponse:
        defaults: dict[str, Any] = {
            "id": uuid4(),
            "type": EntityType.VOICE,
            "source": SourceType.ROBOT,
            "project_id": uuid4(),
            "created_at": datetime(2024, 1, 1, 10, 0, 0),
            "duration_info": DurationInfo(phrase_count=0, duration_seconds=None),
        }
        defaults.update(overrides)
        return InteractionShortResponse(**defaults)

    def test_likes_count_defaults_to_zero(self) -> None:
        """likes_count defaults to 0 when not provided."""
        item = self._build_short()
        assert item.likes_count == 0

    def test_dislikes_count_defaults_to_zero(self) -> None:
        """dislikes_count defaults to 0 when not provided."""
        item = self._build_short()
        assert item.dislikes_count == 0

    def test_question_defaults_to_none(self) -> None:
        """question defaults to None when not provided."""
        item = self._build_short()
        assert item.question is None

    def test_likes_count_accepts_positive_value(self) -> None:
        """likes_count accepts a positive integer."""
        item = self._build_short(likes_count=5)
        assert item.likes_count == 5

    def test_dislikes_count_accepts_positive_value(self) -> None:
        """dislikes_count accepts a positive integer."""
        item = self._build_short(dislikes_count=3)
        assert item.dislikes_count == 3

    def test_question_accepts_string(self) -> None:
        """question accepts a string value."""
        item = self._build_short(question="What is AI?")
        assert item.question == "What is AI?"

    def test_likes_count_wrong_type_rejected(self) -> None:
        """Non-integer likes_count is rejected by Pydantic."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            self._build_short(likes_count="not_int")

    def test_dislikes_count_wrong_type_rejected(self) -> None:
        """Non-integer dislikes_count is rejected by Pydantic."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            self._build_short(dislikes_count="not_int")


@pytest.mark.asyncio
async def test_list_interactions_response_includes_likes_dislikes_question(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list interactions response includes likes_count, dislikes_count, question."""
    item = InteractionShortResponse(
        id=uuid4(),
        type=EntityType.VOICE,
        source=SourceType.ROBOT,
        project_id=uuid4(),
        created_at=datetime(2024, 1, 1, 10, 0, 0),
        duration_info=DurationInfo(phrase_count=0, duration_seconds=None),
        likes_count=3,
        dislikes_count=1,
        question="Hello bot",
    )
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[item],
            total=1,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions")
        data = response.json()

        assert response.status_code == 200
        assert data["items"][0]["likes_count"] == 3
        assert data["items"][0]["dislikes_count"] == 1
        assert data["items"][0]["question"] == "Hello bot"


@pytest.mark.asyncio
async def test_list_interactions_response_defaults_for_likes_dislikes_question(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_interaction_list_response: InteractionListResponse,
) -> None:
    """Test that list interactions response defaults for likes_count, dislikes_count, question."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = mock_interaction_list_response
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions")
        data = response.json()

        assert response.status_code == 200
        assert data["items"][0]["likes_count"] == 0
        assert data["items"][0]["dislikes_count"] == 0
        assert data["items"][0]["question"] is None


@pytest.mark.asyncio
async def test_get_interaction_response_includes_likes_dislikes_question(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_rasa_interaction_detail_response: InteractionDetailResponse,
) -> None:
    """Test that get interaction response includes likes_count, dislikes_count, question."""
    mock_rasa_interaction_detail_response.likes_count = 5
    mock_rasa_interaction_detail_response.dislikes_count = 2
    mock_rasa_interaction_detail_response.question = "What is this?"
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_interaction.return_value = mock_rasa_interaction_detail_response
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/{mock_rasa_interaction_detail_response.id}")
        data = response.json()

        assert response.status_code == 200
        assert data["likes_count"] == 5
        assert data["dislikes_count"] == 2
        assert data["question"] == "What is this?"


@pytest.mark.asyncio
async def test_get_interaction_response_defaults_for_likes_dislikes_question(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_rasa_interaction_detail_response: InteractionDetailResponse,
) -> None:
    """Test that detail defaults are 0/0/None when no ratings or user messages."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_interaction.return_value = mock_rasa_interaction_detail_response
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/{mock_rasa_interaction_detail_response.id}")
        data = response.json()

        assert response.status_code == 200
        assert data["likes_count"] == 0
        assert data["dislikes_count"] == 0
        assert data["question"] is None


# ==================== Full ChannelResponse in Detail Tests ====================


@pytest.mark.asyncio
async def test_get_interaction_detail_channel_is_full_channel_response(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_rasa_interaction_detail_response: InteractionDetailResponse,
) -> None:
    """Test that detail response channel includes all ChannelResponse fields."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_interaction.return_value = mock_rasa_interaction_detail_response
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/{mock_rasa_interaction_detail_response.id}")
        data = response.json()

        assert response.status_code == 200
        ch = data["channel"]
        assert ch is not None
        assert "id" in ch
        assert "name" in ch
        assert "project_id" in ch
        assert "created_at" in ch
        assert "updated_at" in ch
        assert "is_active" in ch
        assert "is_operator" in ch
        assert "is_test" in ch


@pytest.mark.asyncio
async def test_get_interaction_detail_channel_null_when_no_channel(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    mock_rasa_interaction_detail_response: InteractionDetailResponse,
) -> None:
    """Test that detail response channel is null when interaction has no channel."""
    mock_rasa_interaction_detail_response.channel = None
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_interaction.return_value = mock_rasa_interaction_detail_response
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/{mock_rasa_interaction_detail_response.id}")
        data = response.json()

        assert response.status_code == 200
        assert data["channel"] is None


# ==================== Filter Options endpoint: channel_name, tools_used, feedback Tests ====================


@pytest.mark.asyncio
async def test_filter_options_endpoint_include_channel_name(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """GET /interactions/filter-options includes channel_name with distinct values."""
    filter_opts: dict[str, Any] = {k: [] for k in EXPECTED_FILTER_KEYS}
    filter_opts["channel_name"] = ["Main Channel", "Test Channel"]
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_filter_options.return_value = filter_opts
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions/filter-options")
        data = response.json()

        assert response.status_code == 200
        assert "channel_name" in data
        assert "Main Channel" in data["channel_name"]
        assert "Test Channel" in data["channel_name"]


@pytest.mark.asyncio
async def test_filter_options_endpoint_include_tools_used(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """GET /interactions/filter-options includes tools_used with distinct unnested values."""
    filter_opts: dict[str, Any] = {k: [] for k in EXPECTED_FILTER_KEYS}
    filter_opts["tools_used"] = ["calculator", "search", "api_call"]
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_filter_options.return_value = filter_opts
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions/filter-options")
        data = response.json()

        assert response.status_code == 200
        assert "tools_used" in data
        assert set(data["tools_used"]) == {"calculator", "search", "api_call"}


@pytest.mark.asyncio
async def test_filter_options_endpoint_include_feedback(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """GET /interactions/filter-options includes feedback with distinct values."""
    filter_opts: dict[str, Any] = {k: [] for k in EXPECTED_FILTER_KEYS}
    filter_opts["feedback"] = ["Unclear answer", "Helpful", "Wrong info"]
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_filter_options.return_value = filter_opts
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions/filter-options")
        data = response.json()

        assert response.status_code == 200
        assert "feedback" in data
        assert set(data["feedback"]) == {"Unclear answer", "Helpful", "Wrong info"}


@pytest.mark.asyncio
async def test_filter_options_endpoint_empty_when_no_data(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """GET /interactions/filter-options returns empty lists when no relevant data exists."""
    filter_opts: dict[str, Any] = {k: [] for k in EXPECTED_FILTER_KEYS}
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_filter_options.return_value = filter_opts
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions/filter-options")
        data = response.json()

        assert response.status_code == 200
        assert data["channel_name"] == []
        assert data["tools_used"] == []
        assert data["feedback"] == []


# ==================== Service-level Tests for _compute_message_stats ====================


class TestComputeMessageStats:
    """Tests for InteractionService._compute_message_stats."""

    def _make_msg(
        self,
        role: str | None = None,
        rating: str | None = None,
        content: str | None = None,
        message_time: datetime | None = None,
    ) -> MagicMock:
        m = MagicMock()
        m.role = role
        m.rating = rating
        m.content = content
        m.message_time = message_time or datetime(2024, 1, 1, 10, 0, 0)
        return m

    def test_empty_messages(self) -> None:
        """No messages yields zeros and None question."""
        from app.services.interaction import InteractionService

        stats = InteractionService._compute_message_stats([])
        assert stats["likes_count"] == 0
        assert stats["dislikes_count"] == 0
        assert stats["question"] is None

    def test_likes_and_dislikes_counted(self) -> None:
        """LIKE and DISLIKE ratings are counted correctly."""
        from app.services.interaction import InteractionService

        msgs = [
            self._make_msg(rating="LIKE"),
            self._make_msg(rating="DISLIKE"),
            self._make_msg(rating="LIKE"),
            self._make_msg(rating=None),
        ]
        stats = InteractionService._compute_message_stats(msgs)
        assert stats["likes_count"] == 2
        assert stats["dislikes_count"] == 1

    def test_question_is_first_user_message(self) -> None:
        """question is the content of the earliest USER message."""
        from app.services.interaction import InteractionService

        msgs = [
            self._make_msg(role="BOT", content="Hi!", message_time=datetime(2024, 1, 1, 10, 0, 0)),
            self._make_msg(role="USER", content="What is AI?", message_time=datetime(2024, 1, 1, 10, 0, 5)),
            self._make_msg(role="USER", content="Tell me more", message_time=datetime(2024, 1, 1, 10, 1, 0)),
        ]
        stats = InteractionService._compute_message_stats(msgs)
        assert stats["question"] == "What is AI?"

    def test_question_none_when_no_user_messages(self) -> None:
        """question is None when there are no USER messages."""
        from app.services.interaction import InteractionService

        msgs = [
            self._make_msg(role="BOT", content="Hello"),
        ]
        stats = InteractionService._compute_message_stats(msgs)
        assert stats["question"] is None

    def test_only_dislikes(self) -> None:
        """Only DISLIKE ratings: likes_count=0, dislikes_count>0."""
        from app.services.interaction import InteractionService

        msgs = [
            self._make_msg(rating="DISLIKE"),
            self._make_msg(rating="DISLIKE"),
        ]
        stats = InteractionService._compute_message_stats(msgs)
        assert stats["likes_count"] == 0
        assert stats["dislikes_count"] == 2

    def test_question_with_null_content(self) -> None:
        """question is None when the first USER message has null content."""
        from app.services.interaction import InteractionService

        msgs = [
            self._make_msg(role="USER", content=None, message_time=datetime(2024, 1, 1, 10, 0, 0)),
        ]
        stats = InteractionService._compute_message_stats(msgs)
        assert stats["question"] is None


class TestInteractionRepositoryChannelNameFilter:
    """Tests that InteractionRepository builds correct SQL for channel_name filter."""

    @staticmethod
    def _make_repo(mock_session: AsyncMock) -> Any:
        from app.infra.db.repositories.interaction import InteractionRepository

        return InteractionRepository(mock_session)

    @staticmethod
    def _setup_mock_session() -> AsyncMock:
        mock_session = AsyncMock(spec=AsyncSession)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_result.scalar_one.return_value = 0
        mock_session.execute.return_value = mock_result
        return mock_session

    @staticmethod
    def _extract_sql(mock_session: AsyncMock) -> str:
        query = mock_session.execute.call_args[0][0]
        return str(query.compile(compile_kwargs={"literal_binds": True}))

    @pytest.mark.asyncio
    async def test_get_list_with_channel_name_builds_exists_subquery(self) -> None:
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(channel_name=["support"])

        sql = self._extract_sql(mock_session)
        assert "EXISTS" in sql.upper()
        assert "channel" in sql.lower()

    @pytest.mark.asyncio
    async def test_get_list_with_channel_name_uses_in_clause(self) -> None:
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(channel_name=["support", "sales"])

        sql = self._extract_sql(mock_session)
        assert "'support'" in sql
        assert "'sales'" in sql

    @pytest.mark.asyncio
    async def test_get_list_without_channel_name_no_channel_subquery(self) -> None:
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(channel_name=None)

        sql = self._extract_sql(mock_session)
        assert "EXISTS" not in sql.upper() or "channel" not in sql.lower()

    @pytest.mark.asyncio
    async def test_get_total_count_with_channel_name_builds_exists(self) -> None:
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_total_count(channel_name=["support"])

        sql = self._extract_sql(mock_session)
        assert "EXISTS" in sql.upper()
        assert "channel" in sql.lower()

    @pytest.mark.asyncio
    async def test_get_list_single_channel_name(self) -> None:
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(channel_name=["bot_channel"])

        sql = self._extract_sql(mock_session)
        assert "'bot_channel'" in sql


class TestInteractionRepositoryToolsUsedFilter:
    """Tests that InteractionRepository builds correct SQL for tools_used filter."""

    @staticmethod
    def _make_repo(mock_session: AsyncMock) -> Any:
        from app.infra.db.repositories.interaction import InteractionRepository

        return InteractionRepository(mock_session)

    @staticmethod
    def _setup_mock_session() -> AsyncMock:
        mock_session = AsyncMock(spec=AsyncSession)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_result.scalar_one.return_value = 0
        mock_session.execute.return_value = mock_result
        return mock_session

    @staticmethod
    def _extract_sql(mock_session: AsyncMock) -> str:
        query = mock_session.execute.call_args[0][0]
        return str(query.compile(compile_kwargs={"literal_binds": True}))

    @pytest.mark.asyncio
    async def test_get_list_with_tools_used_builds_overlap(self) -> None:
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(tools_used=["rag_tool"])

        sql = self._extract_sql(mock_session)
        assert "&&" in sql or "OVERLAP" in sql.upper()

    @pytest.mark.asyncio
    async def test_get_list_with_multiple_tools_used(self) -> None:
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(tools_used=["rag_tool", "search_tool"])

        sql = self._extract_sql(mock_session)
        assert "rag_tool" in sql
        assert "search_tool" in sql

    @pytest.mark.asyncio
    async def test_get_list_without_tools_used_no_overlap(self) -> None:
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(tools_used=None)

        sql = self._extract_sql(mock_session)
        assert "&&" not in sql
        assert "OVERLAP" not in sql.upper()

    @pytest.mark.asyncio
    async def test_get_total_count_with_tools_used_builds_overlap(self) -> None:
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_total_count(tools_used=["rag_tool"])

        sql = self._extract_sql(mock_session)
        assert "&&" in sql or "OVERLAP" in sql.upper()


class TestInteractionRepositoryFeedbackFilter:
    """Tests that InteractionRepository builds correct SQL for feedback filter."""

    @staticmethod
    def _make_repo(mock_session: AsyncMock) -> Any:
        from app.infra.db.repositories.interaction import InteractionRepository

        return InteractionRepository(mock_session)

    @staticmethod
    def _setup_mock_session() -> AsyncMock:
        mock_session = AsyncMock(spec=AsyncSession)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_result.scalar_one.return_value = 0
        mock_session.execute.return_value = mock_result
        return mock_session

    @staticmethod
    def _extract_sql(mock_session: AsyncMock) -> str:
        query = mock_session.execute.call_args[0][0]
        return str(query.compile(compile_kwargs={"literal_binds": True}))

    @pytest.mark.asyncio
    async def test_get_list_with_feedback_builds_or_with_exists(self) -> None:
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(feedback=["positive"])

        sql = self._extract_sql(mock_session)
        sql_upper = sql.upper()
        assert "EXISTS" in sql_upper
        assert "OR" in sql_upper
        assert "message" in sql.lower()

    @pytest.mark.asyncio
    async def test_get_list_with_feedback_checks_interaction_feedback(self) -> None:
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(feedback=["positive"])

        sql = self._extract_sql(mock_session)
        assert "interaction.feedback" in sql.lower() or "interaction.feedback in" in sql.lower()

    @pytest.mark.asyncio
    async def test_get_list_with_feedback_checks_message_feedback(self) -> None:
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(feedback=["negative"])

        sql = self._extract_sql(mock_session)
        assert "message" in sql.lower()

    @pytest.mark.asyncio
    async def test_get_list_with_multiple_feedback_values(self) -> None:
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(feedback=["positive", "negative"])

        sql = self._extract_sql(mock_session)
        assert "'positive'" in sql
        assert "'negative'" in sql

    @pytest.mark.asyncio
    async def test_get_list_without_feedback_no_or_exists(self) -> None:
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(feedback=None)

        sql = self._extract_sql(mock_session)
        assert "OR" not in sql.upper() or "message.feedback" not in sql.lower()

    @pytest.mark.asyncio
    async def test_get_total_count_with_feedback_builds_or_with_exists(self) -> None:
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_total_count(feedback=["positive"])

        sql = self._extract_sql(mock_session)
        sql_upper = sql.upper()
        assert "EXISTS" in sql_upper
        assert "OR" in sql_upper


class TestInteractionRepositoryCombinedNewFilters:
    """Tests combining the new filters with each other and existing filters."""

    @staticmethod
    def _make_repo(mock_session: AsyncMock) -> Any:
        from app.infra.db.repositories.interaction import InteractionRepository

        return InteractionRepository(mock_session)

    @staticmethod
    def _setup_mock_session() -> AsyncMock:
        mock_session = AsyncMock(spec=AsyncSession)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_result.scalar_one.return_value = 0
        mock_session.execute.return_value = mock_result
        return mock_session

    @staticmethod
    def _extract_sql(mock_session: AsyncMock) -> str:
        query = mock_session.execute.call_args[0][0]
        return str(query.compile(compile_kwargs={"literal_binds": True}))

    @pytest.mark.asyncio
    async def test_channel_name_and_tools_used_combined(self) -> None:
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(channel_name=["support"], tools_used=["rag_tool"])

        sql = self._extract_sql(mock_session)
        assert "channel" in sql.lower()
        assert "&&" in sql or "OVERLAP" in sql.upper()

    @pytest.mark.asyncio
    async def test_all_three_new_filters_combined(self) -> None:
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(
            channel_name=["support"],
            tools_used=["rag_tool"],
            feedback=["positive"],
        )

        sql = self._extract_sql(mock_session)
        assert "channel" in sql.lower()
        assert "&&" in sql or "OVERLAP" in sql.upper()
        assert "OR" in sql.upper()

    @pytest.mark.asyncio
    async def test_new_filters_with_existing_status_filter(self) -> None:
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(
            status="completed",
            channel_name=["support"],
            tools_used=["rag_tool"],
        )

        sql = self._extract_sql(mock_session)
        assert "'completed'" in sql
        assert "channel" in sql.lower()

    @pytest.mark.asyncio
    async def test_get_for_export_with_channel_name(self) -> None:
        mock_session = AsyncMock(spec=AsyncSession)
        mock_result = MagicMock()
        mock_unique = MagicMock()
        mock_unique.scalars.return_value.all.return_value = []
        mock_result.unique.return_value = mock_unique
        mock_session.execute.return_value = mock_result

        repo = self._make_repo(mock_session)
        await repo.get_for_export(channel_name=["support"])

        sql = self._extract_sql(mock_session)
        assert "channel" in sql.lower()
        assert "EXISTS" in sql.upper()

    @pytest.mark.asyncio
    async def test_get_for_export_with_tools_used(self) -> None:
        mock_session = AsyncMock(spec=AsyncSession)
        mock_result = MagicMock()
        mock_unique = MagicMock()
        mock_unique.scalars.return_value.all.return_value = []
        mock_result.unique.return_value = mock_unique
        mock_session.execute.return_value = mock_result

        repo = self._make_repo(mock_session)
        await repo.get_for_export(tools_used=["rag_tool"])

        sql = self._extract_sql(mock_session)
        assert "&&" in sql or "OVERLAP" in sql.upper()

    @pytest.mark.asyncio
    async def test_get_for_export_with_feedback(self) -> None:
        mock_session = AsyncMock(spec=AsyncSession)
        mock_result = MagicMock()
        mock_unique = MagicMock()
        mock_unique.scalars.return_value.all.return_value = []
        mock_result.unique.return_value = mock_unique
        mock_session.execute.return_value = mock_result

        repo = self._make_repo(mock_session)
        await repo.get_for_export(feedback=["positive"])

        sql = self._extract_sql(mock_session)
        assert "EXISTS" in sql.upper()
        assert "OR" in sql.upper()


class TestInteractionFilterParamsFullNewFields:
    """Tests for the new fields in InteractionFilterParamsFull schema."""

    def test_defaults_to_none(self) -> None:
        from app.schemas.interaction import InteractionFilterParamsFull

        params = InteractionFilterParamsFull()
        assert params.channel_name is None
        assert params.tools_used is None
        assert params.feedback is None

    def test_accepts_valid_channel_name(self) -> None:
        from app.schemas.interaction import InteractionFilterParamsFull

        params = InteractionFilterParamsFull(channel_name=["support", "sales"])
        assert params.channel_name == ["support", "sales"]

    def test_accepts_valid_tools_used(self) -> None:
        from app.schemas.interaction import InteractionFilterParamsFull

        params = InteractionFilterParamsFull(tools_used=["rag_tool", "search"])
        assert params.tools_used == ["rag_tool", "search"]

    def test_accepts_valid_feedback(self) -> None:
        from app.schemas.interaction import InteractionFilterParamsFull

        params = InteractionFilterParamsFull(feedback=["positive", "negative"])
        assert params.feedback == ["positive", "negative"]

    def test_accepts_empty_lists(self) -> None:
        from app.schemas.interaction import InteractionFilterParamsFull

        params = InteractionFilterParamsFull(channel_name=[], tools_used=[], feedback=[])
        assert params.channel_name == []
        assert params.tools_used == []
        assert params.feedback == []

    def test_single_value_lists(self) -> None:
        from app.schemas.interaction import InteractionFilterParamsFull

        params = InteractionFilterParamsFull(
            channel_name=["ch1"],
            tools_used=["tool1"],
            feedback=["fb1"],
        )
        assert params.channel_name == ["ch1"]
        assert params.tools_used == ["tool1"]
        assert params.feedback == ["fb1"]


# ==================== phone_number partial (ILIKE) search Tests ====================


class TestInteractionRepositoryPhoneNumberIlike:
    """Tests that phone_number filter uses ILIKE partial match with metachar escaping."""

    @staticmethod
    def _make_repo(mock_session: AsyncMock) -> Any:
        from app.infra.db.repositories.interaction import InteractionRepository

        return InteractionRepository(mock_session)

    @staticmethod
    def _setup_mock_session() -> AsyncMock:
        mock_session = AsyncMock(spec=AsyncSession)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_result.scalar_one.return_value = 0
        mock_session.execute.return_value = mock_result
        return mock_session

    @staticmethod
    def _extract_sql(mock_session: AsyncMock) -> str:
        query = mock_session.execute.call_args[0][0]
        return str(query.compile(compile_kwargs={"literal_binds": True}))

    @pytest.mark.asyncio
    async def test_get_list_phone_number_uses_ilike(self) -> None:
        """phone_number filter produces ILIKE (compiled as lower(col) LIKE lower(val))."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(phone_number="123")

        sql = self._extract_sql(mock_session)
        sql_lower = sql.lower()
        assert "like" in sql_lower
        assert "lower" in sql_lower
        assert "phone_number" in sql_lower

    @pytest.mark.asyncio
    async def test_get_list_phone_number_wraps_with_percent(self) -> None:
        """phone_number ILIKE pattern is wrapped with % on both sides."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(phone_number="123")

        sql = self._extract_sql(mock_session)
        assert "%123%" in sql

    @pytest.mark.asyncio
    async def test_get_total_count_phone_number_uses_ilike(self) -> None:
        """get_total_count with phone_number also uses ILIKE."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_total_count(phone_number="+7")

        sql = self._extract_sql(mock_session)
        sql_lower = sql.lower()
        assert "like" in sql_lower
        assert "lower" in sql_lower

    @pytest.mark.asyncio
    async def test_get_for_export_phone_number_uses_ilike(self) -> None:
        """get_for_export with phone_number uses ILIKE."""
        mock_session = AsyncMock(spec=AsyncSession)
        mock_result = MagicMock()
        mock_unique = MagicMock()
        mock_unique.scalars.return_value.all.return_value = []
        mock_result.unique.return_value = mock_unique
        mock_session.execute.return_value = mock_result

        repo = self._make_repo(mock_session)
        await repo.get_for_export(phone_number="456")

        sql = self._extract_sql(mock_session)
        sql_lower = sql.lower()
        assert "like" in sql_lower
        assert "lower" in sql_lower

    @pytest.mark.asyncio
    async def test_phone_number_escapes_percent(self) -> None:
        """LIKE metachar % in phone_number value is escaped."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(phone_number="100%")

        sql = self._extract_sql(mock_session)
        assert r"100\%" in sql

    @pytest.mark.asyncio
    async def test_phone_number_escapes_underscore(self) -> None:
        """LIKE metachar _ in phone_number value is escaped."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(phone_number="1_2")

        sql = self._extract_sql(mock_session)
        assert r"1\_2" in sql

    @pytest.mark.asyncio
    async def test_phone_number_escapes_backslash(self) -> None:
        r"""LIKE metachar \ in phone_number value is escaped."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(phone_number=r"1\2")

        sql = self._extract_sql(mock_session)
        assert r"1\\2" in sql

    @pytest.mark.asyncio
    async def test_phone_number_none_no_ilike(self) -> None:
        """When phone_number is None, no ILIKE appears in SQL."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(phone_number=None)

        sql = self._extract_sql(mock_session)
        assert "ILIKE" not in sql.upper()


# ==================== message_content_search SQL-safety Tests ====================


class TestMessageContentSearchEscape:
    """Tests that message_content_search escapes LIKE metacharacters."""

    @staticmethod
    def _make_repo(mock_session: AsyncMock) -> Any:
        from app.infra.db.repositories.interaction import InteractionRepository

        return InteractionRepository(mock_session)

    @staticmethod
    def _setup_mock_session() -> AsyncMock:
        mock_session = AsyncMock(spec=AsyncSession)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_result.scalar_one.return_value = 0
        mock_session.execute.return_value = mock_result
        return mock_session

    @staticmethod
    def _extract_sql(mock_session: AsyncMock) -> str:
        query = mock_session.execute.call_args[0][0]
        return str(query.compile(compile_kwargs={"literal_binds": True}))

    @pytest.mark.asyncio
    async def test_message_search_escapes_percent(self) -> None:
        """LIKE metachar % in message_content_search is escaped."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(message_content_search="100%")

        sql = self._extract_sql(mock_session)
        assert r"100\%" in sql

    @pytest.mark.asyncio
    async def test_message_search_escapes_underscore(self) -> None:
        """LIKE metachar _ in message_content_search is escaped."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(message_content_search="hello_world")

        sql = self._extract_sql(mock_session)
        assert r"hello\_world" in sql

    @pytest.mark.asyncio
    async def test_message_search_normal_text_unchanged(self) -> None:
        """Normal text in message_content_search is not altered."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(message_content_search="hello")

        sql = self._extract_sql(mock_session)
        assert "%hello%" in sql


# ==================== type (EntityType) filter Tests ====================


class TestInteractionRepositoryTypeFilter:
    """Tests that type filter is applied correctly in repository."""

    @staticmethod
    def _make_repo(mock_session: AsyncMock) -> Any:
        from app.infra.db.repositories.interaction import InteractionRepository

        return InteractionRepository(mock_session)

    @staticmethod
    def _setup_mock_session() -> AsyncMock:
        mock_session = AsyncMock(spec=AsyncSession)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_result.scalar_one.return_value = 0
        mock_session.execute.return_value = mock_result
        return mock_session

    @staticmethod
    def _extract_sql(mock_session: AsyncMock) -> str:
        query = mock_session.execute.call_args[0][0]
        return str(query.compile(compile_kwargs={"literal_binds": True}))

    @pytest.mark.asyncio
    async def test_get_list_with_type_voice(self) -> None:
        """get_list with type=VOICE filters by type."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(type=EntityType.VOICE)

        sql = self._extract_sql(mock_session)
        assert "'VOICE'" in sql

    @pytest.mark.asyncio
    async def test_get_list_with_type_chat(self) -> None:
        """get_list with type=CHAT filters by type."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(type=EntityType.CHAT)

        sql = self._extract_sql(mock_session)
        assert "'CHAT'" in sql

    @pytest.mark.asyncio
    async def test_get_list_without_type_no_type_filter(self) -> None:
        """get_list without type does not add type clause."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list(type=None)

        sql = self._extract_sql(mock_session)
        assert "interaction.type" not in sql.lower() or "'VOICE'" not in sql

    @pytest.mark.asyncio
    async def test_get_total_count_with_type(self) -> None:
        """get_total_count with type filters by type."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_total_count(type=EntityType.VOICE)

        sql = self._extract_sql(mock_session)
        assert "'VOICE'" in sql

    @pytest.mark.asyncio
    async def test_get_for_export_with_type(self) -> None:
        """get_for_export with type filters by type."""
        mock_session = AsyncMock(spec=AsyncSession)
        mock_result = MagicMock()
        mock_unique = MagicMock()
        mock_unique.scalars.return_value.all.return_value = []
        mock_result.unique.return_value = mock_unique
        mock_session.execute.return_value = mock_result

        repo = self._make_repo(mock_session)
        await repo.get_for_export(type=EntityType.CHAT)

        sql = self._extract_sql(mock_session)
        assert "'CHAT'" in sql

    @pytest.mark.asyncio
    async def test_type_combined_with_project_id(self) -> None:
        """type filter works in combination with project_id."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)
        pid = uuid4()

        await repo.get_list(type=EntityType.VOICE, project_id=pid)

        sql = self._extract_sql(mock_session)
        assert "'VOICE'" in sql
        assert "project_id" in sql.lower()


# ==================== type in API endpoint Tests ====================


@pytest.mark.asyncio
async def test_list_interactions_with_type_filter(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list endpoint accepts type filter and forwards to service."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions?type=VOICE")

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["type"] == EntityType.VOICE


@pytest.mark.asyncio
async def test_list_interactions_with_type_chat(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that list endpoint accepts type=CHAT."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions?type=CHAT")

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["type"] == EntityType.CHAT


@pytest.mark.asyncio
async def test_list_interactions_type_none_by_default(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that type defaults to None when not provided."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions")

        assert response.status_code == 200
        call_kwargs = mock_service.list_interactions.call_args.kwargs
        assert call_kwargs["type"] is None


@pytest.mark.asyncio
async def test_list_interactions_invalid_type_returns_422(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that invalid type enum value returns 422."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.list_interactions.return_value = InteractionListResponse(
            items=[],
            total=0,
            offset=0,
            limit=20,
        )
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions?type=INVALID")

        assert response.status_code == 400 or response.status_code == 422


@pytest.mark.asyncio
async def test_filter_options_with_type_param(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that filter-options endpoint accepts type param and forwards it."""
    filter_opts: dict[str, Any] = {k: [] for k in EXPECTED_FILTER_KEYS}
    filter_opts["type"] = ["VOICE", "CHAT"]
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_filter_options.return_value = filter_opts
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions/filter-options?type=VOICE")

        assert response.status_code == 200
        call_kwargs = mock_service.get_filter_options.call_args.kwargs
        assert call_kwargs["type"] == EntityType.VOICE


@pytest.mark.asyncio
async def test_filter_options_includes_type_key(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that filter options response includes 'type' key with EntityType values."""
    filter_opts: dict[str, Any] = {k: [] for k in EXPECTED_FILTER_KEYS}
    filter_opts["type"] = ["VOICE", "CHAT"]
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_filter_options.return_value = filter_opts
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get("/interactions/filter-options")

        assert response.status_code == 200
        data = response.json()
        assert "type" in data
        assert "VOICE" in data["type"]
        assert "CHAT" in data["type"]


# ==================== type in schema Tests ====================


class TestInteractionFilterParamsFullTypeField:
    """Tests for the type field in InteractionFilterParamsFull schema."""

    def test_type_defaults_to_none(self) -> None:
        from app.schemas.interaction import InteractionFilterParamsFull

        params = InteractionFilterParamsFull()
        assert params.type is None

    def test_type_accepts_voice(self) -> None:
        from app.schemas.interaction import InteractionFilterParamsFull

        params = InteractionFilterParamsFull(type=EntityType.VOICE)
        assert params.type == EntityType.VOICE

    def test_type_accepts_chat(self) -> None:
        from app.schemas.interaction import InteractionFilterParamsFull

        params = InteractionFilterParamsFull(type=EntityType.CHAT)
        assert params.type == EntityType.CHAT

    def test_type_rejects_invalid_value(self) -> None:
        from pydantic import ValidationError

        from app.schemas.interaction import InteractionFilterParamsFull

        with pytest.raises(ValidationError):
            InteractionFilterParamsFull(type="INVALID")  # type: ignore[arg-type]


class TestExportDialogsFilterParamsTypeField:
    """Tests for the type field in ExportDialogsFilterParams schema."""

    def test_type_defaults_to_none(self) -> None:
        from app.schemas.export import ExportDialogsFilterParams

        params = ExportDialogsFilterParams()
        assert params.type is None

    def test_type_accepts_voice(self) -> None:
        from app.schemas.export import ExportDialogsFilterParams

        params = ExportDialogsFilterParams(type=EntityType.VOICE)
        assert params.type == EntityType.VOICE

    def test_type_accepts_chat(self) -> None:
        from app.schemas.export import ExportDialogsFilterParams

        params = ExportDialogsFilterParams(type=EntityType.CHAT)
        assert params.type == EntityType.CHAT

    def test_type_rejects_invalid_value(self) -> None:
        from pydantic import ValidationError

        from app.schemas.export import ExportDialogsFilterParams

        with pytest.raises(ValidationError):
            ExportDialogsFilterParams(type="INVALID")  # type: ignore[arg-type]


# ==================== Task 050: auto-correlation fix in _apply_common_filters ====================


class TestApplyCommonFiltersCorrelate:
    """Verify exists() subqueries use .correlate(model) so they compile
    even when message_model / channel_model are already in the outer FROM.

    The bug: _feedback_task builds `message_q` with message_model in the
    outer FROM, then _apply_common_filters adds exists() subqueries that
    reference message_model.  Without explicit .correlate(model), SQLAlchemy
    auto-correlates *both* tables out of the EXISTS subquery, leaving zero
    FROM clauses → InvalidRequestError.
    """

    @staticmethod
    def _make_repo() -> "Any":
        from app.infra.db.repositories.interaction import InteractionRepository

        return InteractionRepository(AsyncMock(spec=AsyncSession))

    @staticmethod
    def _compile_query(query: Any) -> str:
        """Compile a SQLAlchemy query to a string using the PostgreSQL dialect.
        Raises if the query is invalid (e.g. zero FROM clauses).
        """
        from sqlalchemy.dialects import postgresql

        return str(
            query.compile(dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True})  # type: ignore[no-untyped-call]
        )

    def test_message_content_search_with_message_model_in_outer_from(self) -> None:
        """exists() for message_content_search compiles when message_model is in outer FROM."""
        from sqlalchemy import select

        from app.infra.db.models.interaction import Interaction
        from app.infra.db.models.message import Message
        from app.infra.db.models.project import Project

        repo = self._make_repo()
        query = (
            select(Message.feedback.label("feedback_value"))
            .select_from(Message)
            .join(Interaction, Message.interaction_id == Interaction.id)
        )
        result_query = repo._apply_common_filters(query, Interaction, Project, message_content_search="hello")
        sql = self._compile_query(result_query)
        assert "EXISTS" in sql
        assert "message" in sql.lower()

    def test_feedback_filter_with_message_model_in_outer_from(self) -> None:
        """exists() for feedback compiles when message_model is in outer FROM."""
        from sqlalchemy import select

        from app.infra.db.models.interaction import Interaction
        from app.infra.db.models.message import Message
        from app.infra.db.models.project import Project

        repo = self._make_repo()
        query = (
            select(Message.feedback.label("feedback_value"))
            .select_from(Message)
            .join(Interaction, Message.interaction_id == Interaction.id)
        )
        result_query = repo._apply_common_filters(query, Interaction, Project, feedback=["positive"])
        sql = self._compile_query(result_query)
        assert "EXISTS" in sql

    def test_channel_name_filter_with_channel_model_in_outer_from(self) -> None:
        """exists() for channel_name compiles when channel_model is in outer FROM."""
        from sqlalchemy import select

        from app.infra.db.models.channel import Channel
        from app.infra.db.models.interaction import Interaction
        from app.infra.db.models.project import Project

        repo = self._make_repo()
        query = (
            select(Channel.name.label("chan"))
            .select_from(Channel)
            .join(Interaction, Channel.id == Interaction.channel_id)
        )
        result_query = repo._apply_common_filters(query, Interaction, Project, channel_name=["web"])
        sql = self._compile_query(result_query)
        assert "EXISTS" in sql
        assert "channel" in sql.lower()

    def test_all_three_filters_combined_with_message_model_in_outer_from(self) -> None:
        """All three exists() filters compile when message_model is in outer FROM."""
        from sqlalchemy import select

        from app.infra.db.models.interaction import Interaction
        from app.infra.db.models.message import Message
        from app.infra.db.models.project import Project

        repo = self._make_repo()
        query = (
            select(Message.feedback.label("feedback_value"))
            .select_from(Message)
            .join(Interaction, Message.interaction_id == Interaction.id)
        )
        result_query = repo._apply_common_filters(
            query,
            Interaction,
            Project,
            message_content_search="hello",
            feedback=["positive"],
            channel_name=["web"],
        )
        sql = self._compile_query(result_query)
        assert sql.count("EXISTS") == 3

    def test_filters_still_work_when_message_model_not_in_outer_from(self) -> None:
        """exists() filters are a no-op regression: work fine when only interaction_model is in FROM."""
        from sqlalchemy import select

        from app.infra.db.models.interaction import Interaction
        from app.infra.db.models.project import Project

        repo = self._make_repo()
        query = select(Interaction.id).select_from(Interaction)
        result_query = repo._apply_common_filters(
            query,
            Interaction,
            Project,
            message_content_search="test",
            feedback=["negative"],
            channel_name=["phone"],
        )
        sql = self._compile_query(result_query)
        assert sql.count("EXISTS") == 3

    @pytest.mark.asyncio
    async def test_get_filter_options_with_message_content_search_no_error(self) -> None:
        """get_filter_options with message_content_search does not raise auto-correlation error."""
        mock_session = AsyncMock(spec=AsyncSession)
        mock_session.execute.side_effect = (
            TestInteractionRepositoryGetFilterOptionsHardcoded._multi_execute_side_effect()
        )
        from app.infra.db.repositories.interaction import InteractionRepository

        repo = InteractionRepository(mock_session)
        result = await repo.get_filter_options(message_content_search="hello")
        assert set(result.keys()) == EXPECTED_FILTER_KEYS

    @pytest.mark.asyncio
    async def test_get_filter_options_with_feedback_no_error(self) -> None:
        """get_filter_options with feedback filter does not raise auto-correlation error."""
        mock_session = AsyncMock(spec=AsyncSession)
        mock_session.execute.side_effect = (
            TestInteractionRepositoryGetFilterOptionsHardcoded._multi_execute_side_effect()
        )
        from app.infra.db.repositories.interaction import InteractionRepository

        repo = InteractionRepository(mock_session)
        result = await repo.get_filter_options(feedback=["positive"])
        assert set(result.keys()) == EXPECTED_FILTER_KEYS

    @pytest.mark.asyncio
    async def test_get_filter_options_with_channel_name_no_error(self) -> None:
        """get_filter_options with channel_name filter does not raise auto-correlation error."""
        mock_session = AsyncMock(spec=AsyncSession)
        mock_session.execute.side_effect = (
            TestInteractionRepositoryGetFilterOptionsHardcoded._multi_execute_side_effect()
        )
        from app.infra.db.repositories.interaction import InteractionRepository

        repo = InteractionRepository(mock_session)
        result = await repo.get_filter_options(channel_name=["web"])
        assert set(result.keys()) == EXPECTED_FILTER_KEYS

    @pytest.mark.asyncio
    async def test_get_filter_options_with_all_correlate_filters_no_error(self) -> None:
        """get_filter_options with all three correlate-affected filters does not error."""
        mock_session = AsyncMock(spec=AsyncSession)
        mock_session.execute.side_effect = (
            TestInteractionRepositoryGetFilterOptionsHardcoded._multi_execute_side_effect()
        )
        from app.infra.db.repositories.interaction import InteractionRepository

        repo = InteractionRepository(mock_session)
        result = await repo.get_filter_options(
            message_content_search="hello",
            feedback=["positive"],
            channel_name=["web"],
        )
        assert set(result.keys()) == EXPECTED_FILTER_KEYS


# ==================== Channel EXISTS filter-options Tests (Task 051) ====================


class TestFilterOptionsChannelExistsLookup:
    """Tests for channel_id/channel_name via EXISTS on channel table."""

    @staticmethod
    def _make_repo(mock_session: AsyncMock) -> "Any":
        from app.infra.db.repositories.interaction import InteractionRepository

        return InteractionRepository(mock_session)

    @pytest.mark.asyncio
    async def test_channel_task_returns_both_ids_and_names(self) -> None:
        """Channel task returns both channel_id and channel_name lists."""
        uid1, uid2 = uuid4(), uuid4()
        mock_session = AsyncMock(spec=AsyncSession)
        mock_session.execute.side_effect = (
            TestInteractionRepositoryGetFilterOptionsHardcoded._multi_execute_side_effect(
                channel_rows=[(uid1, "Sales"), (uid2, "Support")],
            )
        )
        repo = self._make_repo(mock_session)
        result = await repo.get_filter_options()
        assert set(result["channel_id"]) == {str(uid1), str(uid2)}
        assert set(result["channel_name"]) == {"Sales", "Support"}

    @pytest.mark.asyncio
    async def test_channel_task_empty_when_no_matching_interactions(self) -> None:
        """Both channel_id and channel_name are empty when no channels match."""
        mock_session = AsyncMock(spec=AsyncSession)
        mock_session.execute.side_effect = (
            TestInteractionRepositoryGetFilterOptionsHardcoded._multi_execute_side_effect(
                channel_rows=[],
            )
        )
        repo = self._make_repo(mock_session)
        result = await repo.get_filter_options()
        assert result["channel_id"] == []
        assert result["channel_name"] == []

    @pytest.mark.asyncio
    async def test_channel_task_ids_are_stringified_uuids(self) -> None:
        """Channel IDs are converted to strings."""
        uid = uuid4()
        mock_session = AsyncMock(spec=AsyncSession)
        mock_session.execute.side_effect = (
            TestInteractionRepositoryGetFilterOptionsHardcoded._multi_execute_side_effect(
                channel_rows=[(uid, "Channel A")],
            )
        )
        repo = self._make_repo(mock_session)
        result = await repo.get_filter_options()
        assert result["channel_id"] == [str(uid)]

    @pytest.mark.asyncio
    async def test_channel_task_result_keys_present(self) -> None:
        """Result contains both channel_id and channel_name keys."""
        mock_session = AsyncMock(spec=AsyncSession)
        mock_session.execute.side_effect = (
            TestInteractionRepositoryGetFilterOptionsHardcoded._multi_execute_side_effect()
        )
        repo = self._make_repo(mock_session)
        result = await repo.get_filter_options()
        assert "channel_id" in result
        assert "channel_name" in result

    @pytest.mark.asyncio
    async def test_channel_names_match_returned_ids(self) -> None:
        """channel_name list corresponds to returned channel_id values."""
        uid1, uid2 = uuid4(), uuid4()
        mock_session = AsyncMock(spec=AsyncSession)
        mock_session.execute.side_effect = (
            TestInteractionRepositoryGetFilterOptionsHardcoded._multi_execute_side_effect(
                channel_rows=[(uid1, "Alpha"), (uid2, "Beta")],
            )
        )
        repo = self._make_repo(mock_session)
        result = await repo.get_filter_options()
        assert len(result["channel_id"]) == 2
        assert len(result["channel_name"]) == 2
        assert result["channel_id"] == [str(uid1), str(uid2)]
        assert result["channel_name"] == ["Alpha", "Beta"]

    @pytest.mark.asyncio
    async def test_channel_task_with_project_filter(self) -> None:
        """Channel task works with project_id filter applied."""
        uid = uuid4()
        mock_session = AsyncMock(spec=AsyncSession)
        mock_session.execute.side_effect = (
            TestInteractionRepositoryGetFilterOptionsHardcoded._multi_execute_side_effect(
                channel_rows=[(uid, "Filtered Channel")],
            )
        )
        repo = self._make_repo(mock_session)
        result = await repo.get_filter_options(project_id=uuid4())
        assert result["channel_id"] == [str(uid)]
        assert result["channel_name"] == ["Filtered Channel"]

    @pytest.mark.asyncio
    async def test_channel_task_with_dialog_type_filter(self) -> None:
        """Channel task works with dialog_type filter (triggers project join)."""
        uid = uuid4()
        mock_session = AsyncMock(spec=AsyncSession)
        mock_session.execute.side_effect = (
            TestInteractionRepositoryGetFilterOptionsHardcoded._multi_execute_side_effect(
                channel_rows=[(uid, "LLM Channel")],
            )
        )
        repo = self._make_repo(mock_session)
        result = await repo.get_filter_options(dialog_type=DialogType.LLM)
        assert result["channel_id"] == [str(uid)]
        assert result["channel_name"] == ["LLM Channel"]

    @pytest.mark.asyncio
    async def test_channel_null_name_excluded_from_channel_names(self) -> None:
        """Channel rows with None name still contribute to channel_id but not channel_name."""
        uid = uuid4()
        mock_session = AsyncMock(spec=AsyncSession)
        mock_session.execute.side_effect = (
            TestInteractionRepositoryGetFilterOptionsHardcoded._multi_execute_side_effect(
                channel_rows=[(uid, None)],
            )
        )
        repo = self._make_repo(mock_session)
        result = await repo.get_filter_options()
        assert result["channel_id"] == [str(uid)]
        assert result["channel_name"] == []


# ==================== Task 053: Interactions List Bugfixes (AIPL-384) ====================


class TestOrderByCreatedAt:
    """Bug 1: get_list and get_for_export should ORDER BY created_at DESC, not start_time."""

    @staticmethod
    def _setup_mock_session() -> AsyncMock:
        mock_session = AsyncMock(spec=AsyncSession)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_result.unique.return_value.scalars.return_value.all.return_value = []
        mock_result.scalar_one.return_value = 0
        mock_session.execute.return_value = mock_result
        return mock_session

    @staticmethod
    def _make_repo(mock_session: AsyncMock) -> Any:
        from app.infra.db.repositories.interaction import InteractionRepository

        return InteractionRepository(mock_session)

    @staticmethod
    def _extract_sql(mock_session: AsyncMock) -> str:
        query = mock_session.execute.call_args[0][0]
        return str(query.compile(compile_kwargs={"literal_binds": True}))

    @pytest.mark.asyncio
    async def test_get_list_orders_by_created_at_desc(self) -> None:
        """get_list orders by created_at DESC."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list()

        sql = self._extract_sql(mock_session)
        assert "created_at" in sql.lower()
        assert "ORDER BY" in sql.upper()

    @pytest.mark.asyncio
    async def test_get_list_does_not_order_by_start_time(self) -> None:
        """get_list no longer orders by start_time."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_list()

        sql = self._extract_sql(mock_session)
        order_idx = sql.upper().find("ORDER BY")
        assert order_idx != -1
        order_clause = sql[order_idx:]
        assert "start_time" not in order_clause.lower()

    @pytest.mark.asyncio
    async def test_get_for_export_orders_by_created_at_desc(self) -> None:
        """get_for_export orders by created_at DESC."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_for_export()

        sql = self._extract_sql(mock_session)
        assert "created_at" in sql.lower()
        assert "ORDER BY" in sql.upper()

    @pytest.mark.asyncio
    async def test_get_for_export_does_not_order_by_start_time(self) -> None:
        """get_for_export no longer orders by start_time."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        await repo.get_for_export()

        sql = self._extract_sql(mock_session)
        order_idx = sql.upper().find("ORDER BY")
        assert order_idx != -1
        order_clause = sql[order_idx:]
        assert "start_time" not in order_clause.lower()


class TestEndDateHalfOpenInterval:
    """Bug 2: end_date filter should use half-open interval [start, end+1day)."""

    @staticmethod
    def _make_repo() -> "Any":
        from app.infra.db.repositories.interaction import InteractionRepository

        return InteractionRepository(AsyncMock(spec=AsyncSession))

    @staticmethod
    def _compile_query(query: Any) -> str:
        from sqlalchemy.dialects import postgresql

        return str(
            query.compile(dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True})  # type: ignore[no-untyped-call]
        )

    def test_end_date_uses_less_than_next_day(self) -> None:
        """end_date filter uses < (end_date + 1 day) instead of <= end_date."""
        from sqlalchemy import select

        from app.infra.db.models.interaction import Interaction
        from app.infra.db.models.project import Project

        repo = self._make_repo()
        end = datetime(2026, 3, 24, 0, 0, 0)
        query = select(Interaction.id).select_from(Interaction)
        result_query = repo._apply_common_filters(query, Interaction, Project, end_date=end)
        sql = self._compile_query(result_query)
        assert "2026-03-25" in sql
        assert "<" in sql

    def test_same_start_and_end_date_covers_full_day(self) -> None:
        """When start_date == end_date, the range covers the whole day."""
        from sqlalchemy import select

        from app.infra.db.models.interaction import Interaction
        from app.infra.db.models.project import Project

        repo = self._make_repo()
        day = datetime(2026, 3, 24, 0, 0, 0)
        query = select(Interaction.id).select_from(Interaction)
        result_query = repo._apply_common_filters(query, Interaction, Project, start_date=day, end_date=day)
        sql = self._compile_query(result_query)
        assert "2026-03-24" in sql
        assert "2026-03-25" in sql

    def test_end_date_midnight_interaction_at_2359_included(self) -> None:
        """An interaction at 23:59:59 is included when end_date is that day at midnight."""
        from sqlalchemy import select

        from app.infra.db.models.interaction import Interaction
        from app.infra.db.models.project import Project

        repo = self._make_repo()
        end = datetime(2026, 3, 24, 0, 0, 0)
        query = select(Interaction.id).select_from(Interaction)
        result_query = repo._apply_common_filters(query, Interaction, Project, end_date=end)
        sql = self._compile_query(result_query)
        assert "2026-03-25" in sql
        assert "<=" not in sql.split("start_time")[-1] or "<" in sql.split("start_time")[-1]

    def test_no_end_date_no_upper_bound(self) -> None:
        """When end_date is None, no upper bound is applied."""
        from sqlalchemy import select

        from app.infra.db.models.interaction import Interaction
        from app.infra.db.models.project import Project

        repo = self._make_repo()
        query = select(Interaction.id).select_from(Interaction)
        result_query = repo._apply_common_filters(query, Interaction, Project, end_date=None)
        sql = self._compile_query(result_query)
        where_idx = sql.upper().find("WHERE")
        if where_idx != -1:
            where_clause = sql[where_idx:]
            assert "start_time <" not in where_clause

    def test_multiday_range(self) -> None:
        """Multi-day range: start_date=Mar 20, end_date=Mar 24 => < Mar 25."""
        from sqlalchemy import select

        from app.infra.db.models.interaction import Interaction
        from app.infra.db.models.project import Project

        repo = self._make_repo()
        query = select(Interaction.id).select_from(Interaction)
        result_query = repo._apply_common_filters(
            query,
            Interaction,
            Project,
            start_date=datetime(2026, 3, 20, 0, 0, 0),
            end_date=datetime(2026, 3, 24, 0, 0, 0),
        )
        sql = self._compile_query(result_query)
        assert "2026-03-20" in sql
        assert "2026-03-25" in sql


class TestQcScoreExistsCorrelate:
    """Bug 3: QC score exists() must use .correlate(model) to prevent auto-correlation errors."""

    @staticmethod
    def _make_repo() -> "Any":
        from app.infra.db.repositories.interaction import InteractionRepository

        return InteractionRepository(AsyncMock(spec=AsyncSession))

    @staticmethod
    def _compile_query(query: Any) -> str:
        from sqlalchemy.dialects import postgresql

        return str(
            query.compile(dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True})  # type: ignore[no-untyped-call]
        )

    def test_qc_score_exists_compiles_with_qc_model_in_outer_from(self) -> None:
        """exists() for QC scores compiles when qc_model is already in the outer FROM."""
        from sqlalchemy import func, select

        from app.infra.db.models.interaction import Interaction
        from app.infra.db.models.project import Project
        from app.infra.db.models.quality_control import InteractionQualityControl

        repo = self._make_repo()
        query = (
            select(func.min(InteractionQualityControl.tts_score))
            .select_from(InteractionQualityControl)
            .join(Interaction, InteractionQualityControl.interaction_id == Interaction.id)
        )
        result_query = repo._apply_common_filters(query, Interaction, Project, tts_score=[3])
        sql = self._compile_query(result_query)
        assert "EXISTS" in sql.upper()

    def test_qc_score_exists_compiles_with_script_score_filter(self) -> None:
        """exists() for script_score compiles when qc_model is in outer FROM."""
        from sqlalchemy import func, select

        from app.infra.db.models.interaction import Interaction
        from app.infra.db.models.project import Project
        from app.infra.db.models.quality_control import InteractionQualityControl

        repo = self._make_repo()
        query = (
            select(func.min(InteractionQualityControl.script_score))
            .select_from(InteractionQualityControl)
            .join(Interaction, InteractionQualityControl.interaction_id == Interaction.id)
        )
        result_query = repo._apply_common_filters(query, Interaction, Project, script_score=[2])
        sql = self._compile_query(result_query)
        assert "EXISTS" in sql.upper()

    def test_qc_score_exists_compiles_with_multiple_qc_filters(self) -> None:
        """exists() for multiple QC filters compiles when qc_model is in outer FROM."""
        from sqlalchemy import func, select

        from app.infra.db.models.interaction import Interaction
        from app.infra.db.models.project import Project
        from app.infra.db.models.quality_control import InteractionQualityControl

        repo = self._make_repo()
        query = (
            select(func.min(InteractionQualityControl.tts_score))
            .select_from(InteractionQualityControl)
            .join(Interaction, InteractionQualityControl.interaction_id == Interaction.id)
        )
        result_query = repo._apply_common_filters(query, Interaction, Project, tts_score=[3], script_score=[2, 3])
        sql = self._compile_query(result_query)
        assert "EXISTS" in sql.upper()
        assert "tts_score" in sql.lower()
        assert "script_score" in sql.lower()

    def test_qc_score_exists_still_works_without_qc_in_outer_from(self) -> None:
        """exists() for QC scores works normally when only interaction_model is in FROM."""
        from sqlalchemy import select

        from app.infra.db.models.interaction import Interaction
        from app.infra.db.models.project import Project

        repo = self._make_repo()
        query = select(Interaction.id).select_from(Interaction)
        result_query = repo._apply_common_filters(query, Interaction, Project, tts_score=[1, 2])
        sql = self._compile_query(result_query)
        assert "EXISTS" in sql.upper()
        assert "interaction_quality_control" in sql.lower()

    @pytest.mark.asyncio
    async def test_get_filter_options_with_tts_score_no_error(self) -> None:
        """get_filter_options with tts_score filter does not raise auto-correlation error."""
        mock_session = AsyncMock(spec=AsyncSession)
        mock_session.execute.side_effect = (
            TestInteractionRepositoryGetFilterOptionsHardcoded._multi_execute_side_effect()
        )
        from app.infra.db.repositories.interaction import InteractionRepository

        repo = InteractionRepository(mock_session)
        result = await repo.get_filter_options(tts_score=[3])
        assert set(result.keys()) == EXPECTED_FILTER_KEYS

    @pytest.mark.asyncio
    async def test_get_filter_options_with_script_score_no_error(self) -> None:
        """get_filter_options with script_score filter does not raise auto-correlation error."""
        mock_session = AsyncMock(spec=AsyncSession)
        mock_session.execute.side_effect = (
            TestInteractionRepositoryGetFilterOptionsHardcoded._multi_execute_side_effect()
        )
        from app.infra.db.repositories.interaction import InteractionRepository

        repo = InteractionRepository(mock_session)
        result = await repo.get_filter_options(script_score=[2])
        assert set(result.keys()) == EXPECTED_FILTER_KEYS

    @pytest.mark.asyncio
    async def test_get_filter_options_with_multiple_qc_filters_no_error(self) -> None:
        """get_filter_options with multiple QC filters does not raise auto-correlation error."""
        mock_session = AsyncMock(spec=AsyncSession)
        mock_session.execute.side_effect = (
            TestInteractionRepositoryGetFilterOptionsHardcoded._multi_execute_side_effect()
        )
        from app.infra.db.repositories.interaction import InteractionRepository

        repo = InteractionRepository(mock_session)
        result = await repo.get_filter_options(tts_score=[3, 2], script_score=[2])
        assert set(result.keys()) == EXPECTED_FILTER_KEYS

    def test_reviewer_task_with_qc_reviewer_id_filter_compiles(self) -> None:
        """Reviewer task query with reviewer_id filter compiles when qc_model is in outer FROM."""
        from sqlalchemy import func, select

        from app.infra.db.models.interaction import Interaction
        from app.infra.db.models.project import Project
        from app.infra.db.models.quality_control import InteractionQualityControl

        repo = self._make_repo()
        rid = uuid4()
        query = (
            select(func.distinct(InteractionQualityControl.reviewer_id))
            .select_from(InteractionQualityControl)
            .join(Interaction, InteractionQualityControl.interaction_id == Interaction.id)
        )
        result_query = repo._apply_common_filters(query, Interaction, Project, reviewer_id=rid)
        sql = self._compile_query(result_query)
        assert "EXISTS" in sql.upper()


# ==================== LLM Metadata Normalizer Integration Tests ====================


class TestBuildMessageResponsesLlm:
    """Service-layer tests for _build_message_responses with LLM normalization."""

    @staticmethod
    def _make_mock_message(**overrides: Any) -> MagicMock:
        """Create a mock ORM Message object."""
        defaults: dict[str, Any] = {
            "id": 1,
            "aiph_message_id": None,
            "message_time": datetime(2024, 1, 1, 12, 0, 0),
            "role": SpeakerRole.BOT,
            "content": "Hello",
            "meta_data": None,
            "feedback": None,
            "rating": None,
        }
        defaults.update(overrides)
        m = MagicMock()
        for k, v in defaults.items():
            setattr(m, k, v)
        return m

    def test_llm_normalizes_list_metadata(self) -> None:
        """LLM messages with list metadata get normalized to dict."""
        import json

        from app.services.interaction import InteractionService

        raw_meta: list[dict[str, Any]] = [
            {"type": "thought", "data": "Thought: Explain credit."},
            {"type": "tool_call", "data": "rag_call"},
            {"type": "rag_tool", "data": json.dumps([{"question": "Q", "answer": "A"}])},
            {"type": "links", "data": json.dumps({"data": [{"title": "T", "value": "U"}], "version": "1"})},
        ]
        msg = self._make_mock_message(meta_data=raw_meta)
        result = InteractionService._build_message_responses([msg], is_llm=True)

        assert len(result) == 1
        md = result[0].meta_data
        assert isinstance(md, dict)
        assert md["thought"] == "Explain credit."
        assert md["rag_tool"] == [{"question": "Q", "answer": "A"}]
        assert md["links"] == {"data": [{"title": "T", "value": "U"}], "version": "1"}
        assert md["tools_used"] == ["rag_tool"]
        assert "tool_call" not in md

    def test_llm_preserves_dict_metadata(self) -> None:
        """LLM messages with dict metadata are passed through."""
        from app.services.interaction import InteractionService

        msg = self._make_mock_message(meta_data={"already": "normalized"})
        result = InteractionService._build_message_responses([msg], is_llm=True)

        assert result[0].meta_data == {"already": "normalized"}

    def test_llm_none_metadata(self) -> None:
        """LLM messages with None metadata stay None."""
        from app.services.interaction import InteractionService

        msg = self._make_mock_message(meta_data=None)
        result = InteractionService._build_message_responses([msg], is_llm=True)

        assert result[0].meta_data is None

    def test_rasa_does_not_normalize_list_metadata(self) -> None:
        """RASA messages keep list metadata as-is (only snake_case conversion)."""
        from app.services.interaction import InteractionService

        raw_meta: list[dict[str, Any]] = [
            {"type": "thought", "data": "Thought: something."},
        ]
        msg = self._make_mock_message(meta_data=raw_meta)
        result = InteractionService._build_message_responses([msg], is_llm=False)

        assert isinstance(result[0].meta_data, list)
        assert result[0].meta_data == [{"type": "thought", "data": "Thought: something."}]

    def test_llm_censor_in_user_message(self) -> None:
        """LLM USER message with censor metadata normalizes correctly."""
        import json

        from app.services.interaction import InteractionService

        censor_payload = {"is_valid": True, "reasons": [{"label": "spam", "is_valid": True, "probability": 0.01}]}
        raw_meta: list[dict[str, Any]] = [
            {"type": "censor", "data": json.dumps(censor_payload)},
        ]
        msg = self._make_mock_message(role=SpeakerRole.USER, meta_data=raw_meta)
        result = InteractionService._build_message_responses([msg], is_llm=True)

        md = result[0].meta_data
        assert isinstance(md, dict)
        assert md["censor"] == censor_payload
        assert md["tools_used"] == ["censor"]
        assert "thought" not in md

    def test_llm_operator_message(self) -> None:
        """LLM BOT message with operator handoff normalizes correctly."""
        import json

        from app.services.interaction import InteractionService

        operator_payload = {"data": [{"name": "Agent"}], "version": 1}
        raw_meta: list[dict[str, Any]] = [
            {"type": "thought", "data": "Thought: Connect to operator."},
            {"type": "tool_call", "data": "call"},
            {"type": "operator", "data": json.dumps(operator_payload)},
        ]
        msg = self._make_mock_message(meta_data=raw_meta)
        result = InteractionService._build_message_responses([msg], is_llm=True)

        md = result[0].meta_data
        assert isinstance(md, dict)
        assert md["thought"] == "Connect to operator."
        assert md["operator"] == operator_payload
        assert md["tools_used"] == ["operator"]


@pytest.mark.asyncio
async def test_get_interaction_llm_normalized_metadata_via_api(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """API-level test: LLM interaction detail returns normalized message metadata."""
    rag_docs = [{"question": "Q", "answer": "A"}]
    links_payload = {"data": [{"title": "Link", "value": "url"}], "version": "1"}

    project_id = uuid4()
    interaction_id = uuid4()
    llm_response = InteractionDetailResponse(
        id=interaction_id,
        type=EntityType.CHAT,
        source=SourceType.ROBOT,
        dialog_type="LLM",
        crm_type=None,
        project_id=project_id,
        channel_id=None,
        aiph_call_id=None,
        aiph_rps_id=None,
        aiph_rasa_id=None,
        aiph_scenario_path=None,
        aiph_channel=None,
        status="completed",
        meta_data=None,
        metric_steps=None,
        events=None,
        start_time=datetime(2024, 1, 1, 12, 0, 0),
        end_time=datetime(2024, 1, 1, 12, 5, 0),
        audio_url=None,
        hangup_reason=None,
        result_call=None,
        duration=300,
        phone_number=None,
        payload_name=None,
        is_interrupted=False,
        is_fallback=False,
        is_empty=False,
        is_problem=False,
        is_error=False,
        error_type=None,
        error_message=None,
        created_at=datetime(2024, 1, 1, 12, 0, 0),
        updated_at=datetime(2024, 1, 1, 12, 0, 0),
        rating=None,
        feedback=None,
        feedback_created_at=datetime(2024, 1, 1, 12, 0, 0),
        feedback_updated_at=datetime(2024, 1, 1, 12, 0, 0),
        duration_info=DurationInfo(phrase_count=5, duration_seconds=300),
        score=None,
        annotator_id=None,
        messages=[
            MessageResponse(
                id=1,
                message_time=datetime(2024, 1, 1, 12, 0, 0),
                role=SpeakerRole.BOT,
                content="Credit info",
                meta_data={
                    "thought": "Explain credit.",
                    "rag_tool": rag_docs,
                    "links": links_payload,
                    "tools_used": ["rag_tool"],
                },
            ),
            MessageResponse(
                id=2,
                message_time=datetime(2024, 1, 1, 12, 1, 0),
                role=SpeakerRole.USER,
                content="Thanks",
                meta_data={
                    "censor": {"is_valid": True, "reasons": []},
                    "tools_used": ["censor"],
                },
            ),
        ],
        quality_controls=[],
        project=ProjectShortResponse(id=project_id, name="Lola"),
        channel=None,
        deltam_meta=None,
        genesys_meta=None,
        rasa_meta=None,
        llm_meta=LlmMetaResponse(
            id=1,
            is_autoban=False,
            is_autocensor=True,
            is_rag=True,
            created_at=datetime(2024, 1, 1, 12, 0, 0),
            updated_at=datetime(2024, 1, 1, 12, 0, 0),
        ),
    )
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_interaction.return_value = llm_response
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/{interaction_id}")
        data = response.json()

    assert response.status_code == 200
    msgs = data["messages"]
    assert len(msgs) == 2

    bot_md = msgs[0]["meta_data"]
    assert bot_md["thought"] == "Explain credit."
    assert bot_md["rag_tool"] == rag_docs
    assert bot_md["links"] == links_payload
    assert bot_md["tools_used"] == ["rag_tool"]
    assert "tool_call" not in bot_md

    user_md = msgs[1]["meta_data"]
    assert user_md["censor"] == {"is_valid": True, "reasons": []}
    assert user_md["tools_used"] == ["censor"]


# ==================== Event Enrichment Tests ====================


class TestExtractReplyActionsFromEvents:
    """Unit tests for _extract_reply_actions_from_events."""

    _UUID_MSG1 = "11111111-1111-1111-1111-111111111111"
    _UUID_MSG2 = "22222222-2222-2222-2222-222222222222"
    _UUID_MSG3 = "33333333-3333-3333-3333-333333333333"
    _UUID_REPLY1 = "aaaa0000-0000-0000-0000-000000000001"
    _UUID_REPLY2 = "aaaa0000-0000-0000-0000-000000000002"
    _UUID_REPLY3 = "aaaa0000-0000-0000-0000-000000000003"

    def test_none_events_returns_empty(self) -> None:
        from app.services.interaction import _extract_reply_actions_from_events

        assert _extract_reply_actions_from_events(None) == {}

    def test_empty_events_returns_empty(self) -> None:
        from app.services.interaction import _extract_reply_actions_from_events

        assert _extract_reply_actions_from_events([]) == {}

    def test_chatobject_sent_links_and_suggestions(self) -> None:
        from app.services.interaction import _extract_reply_actions_from_events

        events: list[dict[str, Any]] = [
            {
                "name": "ChatObject sent",
                "payload": {
                    "chat_object": {
                        "uuid": self._UUID_MSG1,
                        "reply_id": self._UUID_REPLY1,
                        "object_type": "ai_message",
                    }
                },
            },
            {
                "name": "ChatObject sent",
                "payload": {
                    "chat_object": {
                        "type": "links",
                        "reply_id": self._UUID_REPLY1,
                        "object_type": "reply_action",
                        "payload": json.dumps({"data": [{"title": "T", "value": "U"}], "version": "1"}),
                    }
                },
            },
            {
                "name": "ChatObject sent",
                "payload": {
                    "chat_object": {
                        "type": "suggestions",
                        "reply_id": self._UUID_REPLY1,
                        "object_type": "reply_action",
                        "payload": json.dumps({"data": [{"value": "How?"}], "version": "1"}),
                    }
                },
            },
        ]
        result = _extract_reply_actions_from_events(events)
        assert self._UUID_MSG1 in result
        assert result[self._UUID_MSG1]["links"] == {"data": [{"title": "T", "value": "U"}], "version": "1"}
        assert result[self._UUID_MSG1]["suggestions"] == {"data": [{"value": "How?"}], "version": "1"}

    def test_action_published_camelcase_events(self) -> None:
        from app.services.interaction import _extract_reply_actions_from_events

        events: list[dict[str, Any]] = [
            {
                "name": "Action published",
                "payload": {
                    "action": {
                        "replyId": {"value": self._UUID_REPLY2},
                        "replyAiMessageToChat": {"uuid": {"value": self._UUID_MSG2}},
                    }
                },
            },
            {
                "name": "Action published",
                "payload": {
                    "action": {
                        "replyId": {"value": self._UUID_REPLY2},
                        "replyAction": {
                            "type": "links",
                            "payload": json.dumps({"data": [{"title": "L", "value": "V"}], "version": "1"}),
                        },
                    }
                },
            },
        ]
        result = _extract_reply_actions_from_events(events)
        assert self._UUID_MSG2 in result
        assert result[self._UUID_MSG2]["links"] == {"data": [{"title": "L", "value": "V"}], "version": "1"}

    def test_chatobject_sent_takes_priority_over_action_published(self) -> None:
        from app.services.interaction import _extract_reply_actions_from_events

        events: list[dict[str, Any]] = [
            {
                "name": "ChatObject sent",
                "payload": {
                    "chat_object": {
                        "uuid": self._UUID_MSG3,
                        "reply_id": self._UUID_REPLY3,
                        "object_type": "ai_message",
                    }
                },
            },
            {
                "name": "ChatObject sent",
                "payload": {
                    "chat_object": {
                        "type": "links",
                        "reply_id": self._UUID_REPLY3,
                        "object_type": "reply_action",
                        "payload": json.dumps({"data": [{"title": "Priority", "value": "P"}], "version": "1"}),
                    }
                },
            },
            {
                "name": "Action published",
                "payload": {
                    "action": {
                        "replyId": {"value": self._UUID_REPLY3},
                        "replyAction": {
                            "type": "links",
                            "payload": json.dumps({"data": [{"title": "Fallback", "value": "F"}], "version": "1"}),
                        },
                    }
                },
            },
        ]
        result = _extract_reply_actions_from_events(events)
        assert result[self._UUID_MSG3]["links"] == {"data": [{"title": "Priority", "value": "P"}], "version": "1"}

    def test_only_links_no_suggestions(self) -> None:
        from app.services.interaction import _extract_reply_actions_from_events

        msg_uuid = "44444444-4444-4444-4444-444444444444"
        reply_id = "aaaa0000-0000-0000-0000-000000000004"
        events: list[dict[str, Any]] = [
            {
                "name": "ChatObject sent",
                "payload": {
                    "chat_object": {"uuid": msg_uuid, "reply_id": reply_id, "object_type": "ai_message"},
                },
            },
            {
                "name": "ChatObject sent",
                "payload": {
                    "chat_object": {
                        "type": "links",
                        "reply_id": reply_id,
                        "object_type": "reply_action",
                        "payload": json.dumps({"data": [], "version": "1"}),
                    }
                },
            },
        ]
        result = _extract_reply_actions_from_events(events)
        assert "links" in result[msg_uuid]
        assert "suggestions" not in result[msg_uuid]

    def test_bot_message_without_reply_action_not_in_result(self) -> None:
        from app.services.interaction import _extract_reply_actions_from_events

        msg_uuid = "55555555-5555-5555-5555-555555555555"
        reply_id = "aaaa0000-0000-0000-0000-000000000005"
        events: list[dict[str, Any]] = [
            {
                "name": "ChatObject sent",
                "payload": {
                    "chat_object": {"uuid": msg_uuid, "reply_id": reply_id, "object_type": "ai_message"},
                },
            },
        ]
        result = _extract_reply_actions_from_events(events)
        assert msg_uuid not in result

    def test_multiple_bot_messages_different_reply_ids(self) -> None:
        from app.services.interaction import _extract_reply_actions_from_events

        msg_uuid6 = "66666666-6666-6666-6666-666666666666"
        msg_uuid7 = "77777777-7777-7777-7777-777777777777"
        reply_id6 = "aaaa0000-0000-0000-0000-000000000006"
        reply_id7 = "aaaa0000-0000-0000-0000-000000000007"
        events: list[dict[str, Any]] = [
            {
                "name": "ChatObject sent",
                "payload": {"chat_object": {"uuid": msg_uuid6, "reply_id": reply_id6, "object_type": "ai_message"}},
            },
            {
                "name": "ChatObject sent",
                "payload": {"chat_object": {"uuid": msg_uuid7, "reply_id": reply_id7, "object_type": "ai_message"}},
            },
            {
                "name": "ChatObject sent",
                "payload": {
                    "chat_object": {
                        "type": "links",
                        "reply_id": reply_id6,
                        "object_type": "reply_action",
                        "payload": json.dumps({"data": [{"title": "L6"}], "version": "1"}),
                    }
                },
            },
            {
                "name": "ChatObject sent",
                "payload": {
                    "chat_object": {
                        "type": "suggestions",
                        "reply_id": reply_id7,
                        "object_type": "reply_action",
                        "payload": json.dumps({"data": [{"value": "S7"}], "version": "1"}),
                    }
                },
            },
        ]
        result = _extract_reply_actions_from_events(events)
        assert result[msg_uuid6]["links"] == {"data": [{"title": "L6"}], "version": "1"}
        assert "suggestions" not in result[msg_uuid6]
        assert result[msg_uuid7]["suggestions"] == {"data": [{"value": "S7"}], "version": "1"}
        assert "links" not in result[msg_uuid7]

    def test_malformed_json_payload_returns_raw_string(self) -> None:
        from app.services.interaction import _extract_reply_actions_from_events

        msg_uuid = "88888888-8888-8888-8888-888888888888"
        reply_id = "aaaa0000-0000-0000-0000-000000000008"
        events: list[dict[str, Any]] = [
            {
                "name": "ChatObject sent",
                "payload": {"chat_object": {"uuid": msg_uuid, "reply_id": reply_id, "object_type": "ai_message"}},
            },
            {
                "name": "ChatObject sent",
                "payload": {
                    "chat_object": {
                        "type": "links",
                        "reply_id": reply_id,
                        "object_type": "reply_action",
                        "payload": "not valid json {{{",
                    }
                },
            },
        ]
        result = _extract_reply_actions_from_events(events)
        assert result[msg_uuid]["links"] == "not valid json {{{"

    def test_non_dict_events_skipped(self) -> None:
        from app.services.interaction import _extract_reply_actions_from_events

        events: list[Any] = ["not a dict", 42, None]
        assert _extract_reply_actions_from_events(events) == {}

    def test_action_published_reply_id_as_string(self) -> None:
        from app.services.interaction import _extract_reply_actions_from_events

        msg_uuid = "99999999-9999-9999-9999-999999999999"
        reply_id = "aaaa0000-0000-0000-0000-000000000009"
        events: list[dict[str, Any]] = [
            {
                "name": "Action published",
                "payload": {
                    "action": {
                        "replyId": reply_id,
                        "replyAiMessageToChat": {"uuid": msg_uuid},
                    }
                },
            },
            {
                "name": "Action published",
                "payload": {
                    "action": {
                        "replyId": reply_id,
                        "replyAction": {
                            "type": "suggestions",
                            "payload": json.dumps({"data": [{"value": "S9"}], "version": "1"}),
                        },
                    }
                },
            },
        ]
        result = _extract_reply_actions_from_events(events)
        assert result[msg_uuid]["suggestions"] == {"data": [{"value": "S9"}], "version": "1"}


class TestBuildMessageResponsesEnrichment:
    """Tests for _build_message_responses with event-based enrichment."""

    _UUID_BOT1 = "e6bef0a5-5bbc-4a8f-a440-d48708f4a9a0"
    _UUID_BOT2 = "f7cef1b6-6ccd-5b9f-b551-e59819f5bab1"
    _UUID_REPLY1 = "a1a1a1a1-1111-1111-1111-111111111111"
    _UUID_REPLY2 = "b2b2b2b2-2222-2222-2222-222222222222"

    @staticmethod
    def _make_mock_message(**overrides: Any) -> MagicMock:
        defaults: dict[str, Any] = {
            "id": 1,
            "aiph_message_id": None,
            "message_time": datetime(2024, 1, 1, 12, 0, 0),
            "role": SpeakerRole.BOT,
            "content": "Hello",
            "meta_data": None,
            "feedback": None,
            "rating": None,
        }
        defaults.update(overrides)
        m = MagicMock()
        for k, v in defaults.items():
            setattr(m, k, v)
        return m

    def test_bot_message_enriched_with_links_suggestions(self) -> None:
        from app.services.interaction import InteractionService

        events: list[dict[str, Any]] = [
            {
                "name": "ChatObject sent",
                "payload": {
                    "chat_object": {
                        "uuid": self._UUID_BOT1,
                        "reply_id": self._UUID_REPLY1,
                        "object_type": "ai_message",
                    }
                },
            },
            {
                "name": "ChatObject sent",
                "payload": {
                    "chat_object": {
                        "type": "links",
                        "reply_id": self._UUID_REPLY1,
                        "object_type": "reply_action",
                        "payload": json.dumps({"data": [{"title": "T", "value": "U"}], "version": "1"}),
                    }
                },
            },
        ]
        raw_meta: list[dict[str, Any]] = [
            {"type": "thought", "data": "Thought: Explain."},
        ]
        msg = self._make_mock_message(aiph_message_id=self._UUID_BOT1, meta_data=raw_meta)
        result = InteractionService._build_message_responses([msg], is_llm=True, events=events)
        md = result[0].meta_data
        assert isinstance(md, dict)
        assert md["links"] == {"data": [{"title": "T", "value": "U"}], "version": "1"}
        assert md["thought"] == "Explain."

    def test_bot_message_without_aiph_message_id_not_enriched(self) -> None:
        from app.services.interaction import InteractionService

        events: list[dict[str, Any]] = [
            {
                "name": "ChatObject sent",
                "payload": {
                    "chat_object": {
                        "uuid": self._UUID_BOT1,
                        "reply_id": self._UUID_REPLY1,
                        "object_type": "ai_message",
                    },
                },
            },
            {
                "name": "ChatObject sent",
                "payload": {
                    "chat_object": {
                        "type": "links",
                        "reply_id": self._UUID_REPLY1,
                        "object_type": "reply_action",
                        "payload": json.dumps({"data": [], "version": "1"}),
                    }
                },
            },
        ]
        msg = self._make_mock_message(aiph_message_id=None, meta_data=None)
        result = InteractionService._build_message_responses([msg], is_llm=True, events=events)
        assert result[0].meta_data is None

    def test_no_duplication_when_links_already_in_metadata(self) -> None:
        from app.services.interaction import InteractionService

        events: list[dict[str, Any]] = [
            {
                "name": "ChatObject sent",
                "payload": {
                    "chat_object": {
                        "uuid": self._UUID_BOT1,
                        "reply_id": self._UUID_REPLY1,
                        "object_type": "ai_message",
                    }
                },
            },
            {
                "name": "ChatObject sent",
                "payload": {
                    "chat_object": {
                        "type": "links",
                        "reply_id": self._UUID_REPLY1,
                        "object_type": "reply_action",
                        "payload": json.dumps({"data": [{"title": "New", "value": "N"}], "version": "1"}),
                    }
                },
            },
        ]
        existing_links = {"data": [{"title": "Existing", "value": "E"}], "version": "1"}
        raw_meta: list[dict[str, Any]] = [
            {"type": "thought", "data": "Thought: Already has links."},
            {"type": "links", "data": json.dumps(existing_links)},
        ]
        msg = self._make_mock_message(aiph_message_id=self._UUID_BOT1, meta_data=raw_meta)
        result = InteractionService._build_message_responses([msg], is_llm=True, events=events)
        md = result[0].meta_data
        assert isinstance(md, dict)
        assert md["links"] == existing_links

    def test_user_message_not_enriched(self) -> None:
        from app.services.interaction import InteractionService

        events: list[dict[str, Any]] = [
            {
                "name": "ChatObject sent",
                "payload": {
                    "chat_object": {
                        "uuid": self._UUID_BOT1,
                        "reply_id": self._UUID_REPLY1,
                        "object_type": "ai_message",
                    }
                },
            },
            {
                "name": "ChatObject sent",
                "payload": {
                    "chat_object": {
                        "type": "links",
                        "reply_id": self._UUID_REPLY1,
                        "object_type": "reply_action",
                        "payload": json.dumps({"data": [], "version": "1"}),
                    }
                },
            },
        ]
        raw_meta: list[dict[str, Any]] = [
            {"type": "censor", "data": json.dumps({"is_valid": True, "reasons": []})},
        ]
        msg = self._make_mock_message(role=SpeakerRole.USER, aiph_message_id=self._UUID_BOT1, meta_data=raw_meta)
        result = InteractionService._build_message_responses([msg], is_llm=True, events=events)
        md = result[0].meta_data
        assert isinstance(md, dict)
        assert "links" not in md

    def test_non_llm_not_enriched(self) -> None:
        from app.services.interaction import InteractionService

        events: list[dict[str, Any]] = [
            {
                "name": "ChatObject sent",
                "payload": {
                    "chat_object": {
                        "uuid": self._UUID_BOT1,
                        "reply_id": self._UUID_REPLY1,
                        "object_type": "ai_message",
                    }
                },
            },
            {
                "name": "ChatObject sent",
                "payload": {
                    "chat_object": {
                        "type": "links",
                        "reply_id": self._UUID_REPLY1,
                        "object_type": "reply_action",
                        "payload": json.dumps({"data": [], "version": "1"}),
                    }
                },
            },
        ]
        msg = self._make_mock_message(aiph_message_id=self._UUID_BOT1, meta_data=None)
        result = InteractionService._build_message_responses([msg], is_llm=False, events=events)
        assert result[0].meta_data is None

    def test_events_none_no_crash(self) -> None:
        from app.services.interaction import InteractionService

        raw_meta: list[dict[str, Any]] = [
            {"type": "thought", "data": "Thought: Safe."},
        ]
        msg = self._make_mock_message(aiph_message_id="cccccccc-cccc-cccc-cccc-cccccccccccc", meta_data=raw_meta)
        result = InteractionService._build_message_responses([msg], is_llm=True, events=None)
        md = result[0].meta_data
        assert isinstance(md, dict)
        assert md["thought"] == "Safe."

    def test_enrichment_with_none_meta_data_creates_entries(self) -> None:
        from app.services.interaction import InteractionService

        events: list[dict[str, Any]] = [
            {
                "name": "ChatObject sent",
                "payload": {
                    "chat_object": {
                        "uuid": self._UUID_BOT1,
                        "reply_id": self._UUID_REPLY1,
                        "object_type": "ai_message",
                    }
                },
            },
            {
                "name": "ChatObject sent",
                "payload": {
                    "chat_object": {
                        "type": "links",
                        "reply_id": self._UUID_REPLY1,
                        "object_type": "reply_action",
                        "payload": json.dumps({"data": [{"title": "L", "value": "V"}], "version": "1"}),
                    }
                },
            },
        ]
        msg = self._make_mock_message(aiph_message_id=self._UUID_BOT1, meta_data=None)
        result = InteractionService._build_message_responses([msg], is_llm=True, events=events)
        md = result[0].meta_data
        assert isinstance(md, dict)
        assert md["links"] == {"data": [{"title": "L", "value": "V"}], "version": "1"}

    def test_action_published_only_source_enriches(self) -> None:
        from app.services.interaction import InteractionService

        events: list[dict[str, Any]] = [
            {
                "name": "Action published",
                "payload": {
                    "action": {
                        "replyId": {"value": self._UUID_REPLY2},
                        "replyAiMessageToChat": {"uuid": {"value": self._UUID_BOT2}},
                    }
                },
            },
            {
                "name": "Action published",
                "payload": {
                    "action": {
                        "replyId": {"value": self._UUID_REPLY2},
                        "replyAction": {
                            "type": "suggestions",
                            "payload": json.dumps({"data": [{"value": "Q?"}], "version": "1"}),
                        },
                    }
                },
            },
        ]
        raw_meta: list[dict[str, Any]] = [
            {"type": "thought", "data": "Thought: AP only."},
        ]
        msg = self._make_mock_message(aiph_message_id=self._UUID_BOT2, meta_data=raw_meta)
        result = InteractionService._build_message_responses([msg], is_llm=True, events=events)
        md = result[0].meta_data
        assert isinstance(md, dict)
        assert md["suggestions"] == {"data": [{"value": "Q?"}], "version": "1"}
