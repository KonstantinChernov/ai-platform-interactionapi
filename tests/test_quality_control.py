"""Tests for Quality Control API endpoints."""

from collections.abc import AsyncGenerator
from datetime import datetime
from typing import Any
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db_session
from app.main import app
from app.schemas.interaction import QualityControlResponse
from app.schemas.quality_control import QualityControlCreateRequest, QualityControlUpdateRequest


@pytest.fixture
def mock_db_session() -> MagicMock:
    """Create a mock database session."""
    return MagicMock(spec=AsyncSession)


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


@pytest.fixture
def sample_qc_response() -> QualityControlResponse:
    """Create a sample quality control response."""
    return QualityControlResponse(
        id=1,
        reviewer_id=uuid4(),
        asr_score=4.5,
        asr_comment="Good ASR",
        asr_select=None,
        tts_score=3.0,
        tts_comment=None,
        tts_select=None,
        tts_error_type=None,
        tts_error_comment=None,
        tts_variable_handling=True,
        missing_tts_variables=None,
        script_score=None,
        script_comment=None,
        script_select=None,
        script_error_type=None,
        script_error_comment=None,
        scenario_issue=None,
        scenario_issue_details=None,
        ai_score=None,
        ai_reasoning=None,
        call_result_correct=True,
        is_missing_greeting_farewell=False,
        manual_comments="Looks good",
        created_at=datetime(2024, 1, 1, 10, 0, 0),
        updated_at=datetime(2024, 1, 1, 10, 0, 0),
    )


# ==================== POST /interactions/{interaction_id}/quality-control Tests ====================


@pytest.mark.asyncio
async def test_create_quality_control_returns_201(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    sample_qc_response: QualityControlResponse,
) -> None:
    """Test that POST quality-control returns 201 on success."""
    interaction_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.create_quality_control.return_value = sample_qc_response
        mp.setattr("app.api.quality_control.QualityControlService", lambda db: mock_service)

        response = await test_client.post(
            f"/interactions/{interaction_id}/quality-control",
            json={"reviewer_id": str(uuid4()), "asr_score": 4.5, "manual_comments": "test"},
        )

        assert response.status_code == 201


@pytest.mark.asyncio
async def test_create_quality_control_response_structure(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    sample_qc_response: QualityControlResponse,
) -> None:
    """Test that POST quality-control response has correct structure."""
    interaction_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.create_quality_control.return_value = sample_qc_response
        mp.setattr("app.api.quality_control.QualityControlService", lambda db: mock_service)

        response = await test_client.post(
            f"/interactions/{interaction_id}/quality-control",
            json={},
        )
        data = response.json()

        assert response.status_code == 201
        assert "id" in data
        assert "reviewer_id" in data
        assert "asr_score" in data
        assert "tts_variable_handling" in data
        assert "call_result_correct" in data
        assert "is_missing_greeting_farewell" in data
        assert "created_at" in data
        assert "updated_at" in data


@pytest.mark.asyncio
async def test_create_quality_control_forwards_body_to_service(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    sample_qc_response: QualityControlResponse,
) -> None:
    """Test that POST body is correctly forwarded to the service."""
    interaction_id = uuid4()
    reviewer_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.create_quality_control.return_value = sample_qc_response
        mp.setattr("app.api.quality_control.QualityControlService", lambda db: mock_service)

        await test_client.post(
            f"/interactions/{interaction_id}/quality-control",
            json={"reviewer_id": str(reviewer_id), "asr_score": 4.5},
        )

        mock_service.create_quality_control.assert_called_once()
        call_args = mock_service.create_quality_control.call_args
        assert call_args[0][0] == interaction_id
        body = call_args[0][1]
        assert isinstance(body, QualityControlCreateRequest)
        assert body.reviewer_id == reviewer_id
        assert body.asr_score == 4.5


@pytest.mark.asyncio
async def test_create_quality_control_empty_body_uses_defaults(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    sample_qc_response: QualityControlResponse,
) -> None:
    """Test that POST with empty body uses default values."""
    interaction_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.create_quality_control.return_value = sample_qc_response
        mp.setattr("app.api.quality_control.QualityControlService", lambda db: mock_service)

        response = await test_client.post(
            f"/interactions/{interaction_id}/quality-control",
            json={},
        )

        assert response.status_code == 201
        call_args = mock_service.create_quality_control.call_args
        body = call_args[0][1]
        assert body.tts_variable_handling is True
        assert body.call_result_correct is True
        assert body.is_missing_greeting_farewell is False


@pytest.mark.asyncio
async def test_create_quality_control_interaction_not_found_returns_404(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that POST returns 404 when interaction does not exist."""
    from app.services.quality_control import InteractionNotFoundError

    interaction_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.create_quality_control.side_effect = InteractionNotFoundError(interaction_id)
        mp.setattr("app.api.quality_control.QualityControlService", lambda db: mock_service)

        response = await test_client.post(
            f"/interactions/{interaction_id}/quality-control",
            json={},
        )

        assert response.status_code == 404
        data = response.json()
        assert data["detail"]["code"] == "NOT_FOUND"


@pytest.mark.asyncio
async def test_create_quality_control_invalid_uuid_returns_400(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that POST with invalid interaction_id UUID returns 400."""
    response = await test_client.post(
        "/interactions/not-a-uuid/quality-control",
        json={},
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_create_quality_control_invalid_reviewer_id_returns_400(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that POST with invalid reviewer_id returns 400."""
    interaction_id = uuid4()
    response = await test_client.post(
        f"/interactions/{interaction_id}/quality-control",
        json={"reviewer_id": "not-a-uuid"},
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_create_quality_control_invalid_asr_score_type_returns_400(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that POST with wrong type for asr_score returns 400."""
    interaction_id = uuid4()
    response = await test_client.post(
        f"/interactions/{interaction_id}/quality-control",
        json={"asr_score": "not-a-number"},
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_create_quality_control_invalid_boolean_field_returns_400(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that POST with non-boolean for tts_variable_handling returns 400."""
    interaction_id = uuid4()
    response = await test_client.post(
        f"/interactions/{interaction_id}/quality-control",
        json={"tts_variable_handling": "not_bool"},
    )
    assert response.status_code == 400


# ==================== PUT /interactions/{interaction_id}/quality-control/{qc_id} Tests ====================


@pytest.mark.asyncio
async def test_update_quality_control_returns_200(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    sample_qc_response: QualityControlResponse,
) -> None:
    """Test that PUT quality-control returns 200 on success."""
    interaction_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.update_quality_control.return_value = sample_qc_response
        mp.setattr("app.api.quality_control.QualityControlService", lambda db: mock_service)

        response = await test_client.put(
            f"/interactions/{interaction_id}/quality-control/1",
            json={"asr_score": 5.0},
        )

        assert response.status_code == 200


@pytest.mark.asyncio
async def test_update_quality_control_forwards_body_to_service(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    sample_qc_response: QualityControlResponse,
) -> None:
    """Test that PUT body is correctly forwarded to the service."""
    interaction_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.update_quality_control.return_value = sample_qc_response
        mp.setattr("app.api.quality_control.QualityControlService", lambda db: mock_service)

        await test_client.put(
            f"/interactions/{interaction_id}/quality-control/1",
            json={"asr_score": 5.0, "manual_comments": "updated"},
        )

        mock_service.update_quality_control.assert_called_once()
        call_args = mock_service.update_quality_control.call_args
        assert call_args[0][0] == interaction_id
        assert call_args[0][1] == 1
        body = call_args[0][2]
        assert isinstance(body, QualityControlUpdateRequest)
        assert body.asr_score == 5.0
        assert body.manual_comments == "updated"


@pytest.mark.asyncio
async def test_update_quality_control_interaction_not_found_returns_404(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that PUT returns 404 when interaction does not exist."""
    from app.services.quality_control import InteractionNotFoundError

    interaction_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.update_quality_control.side_effect = InteractionNotFoundError(interaction_id)
        mp.setattr("app.api.quality_control.QualityControlService", lambda db: mock_service)

        response = await test_client.put(
            f"/interactions/{interaction_id}/quality-control/1",
            json={"asr_score": 5.0},
        )

        assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_quality_control_qc_not_found_returns_404(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that PUT returns 404 when quality control record does not exist."""
    from app.services.quality_control import QualityControlNotFoundError

    interaction_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.update_quality_control.side_effect = QualityControlNotFoundError(999, interaction_id)
        mp.setattr("app.api.quality_control.QualityControlService", lambda db: mock_service)

        response = await test_client.put(
            f"/interactions/{interaction_id}/quality-control/999",
            json={"asr_score": 5.0},
        )

        assert response.status_code == 404
        data = response.json()
        assert data["detail"]["code"] == "NOT_FOUND"


@pytest.mark.asyncio
async def test_update_quality_control_invalid_uuid_returns_400(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that PUT with invalid interaction_id UUID returns 400."""
    response = await test_client.put(
        "/interactions/not-a-uuid/quality-control/1",
        json={"asr_score": 5.0},
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_update_quality_control_invalid_qc_id_type_returns_422(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that PUT with non-integer qc_id returns 400/422."""
    interaction_id = uuid4()
    response = await test_client.put(
        f"/interactions/{interaction_id}/quality-control/abc",
        json={"asr_score": 5.0},
    )
    assert response.status_code in (400, 422)


@pytest.mark.asyncio
async def test_update_quality_control_invalid_score_type_returns_400(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that PUT with wrong type for score returns 400."""
    interaction_id = uuid4()
    response = await test_client.put(
        f"/interactions/{interaction_id}/quality-control/1",
        json={"asr_score": "not-a-number"},
    )
    assert response.status_code == 400


# ==================== DELETE /interactions/{interaction_id}/quality-control/{qc_id} Tests ====================


@pytest.mark.asyncio
async def test_delete_quality_control_returns_204(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that DELETE quality-control returns 204 on success."""
    interaction_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.delete_quality_control.return_value = None
        mp.setattr("app.api.quality_control.QualityControlService", lambda db: mock_service)

        response = await test_client.delete(
            f"/interactions/{interaction_id}/quality-control/1",
        )

        assert response.status_code == 204


@pytest.mark.asyncio
async def test_delete_quality_control_calls_service(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that DELETE calls service with correct parameters."""
    interaction_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.delete_quality_control.return_value = None
        mp.setattr("app.api.quality_control.QualityControlService", lambda db: mock_service)

        await test_client.delete(
            f"/interactions/{interaction_id}/quality-control/42",
        )

        mock_service.delete_quality_control.assert_called_once_with(interaction_id, 42)


@pytest.mark.asyncio
async def test_delete_quality_control_interaction_not_found_returns_404(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that DELETE returns 404 when interaction does not exist."""
    from app.services.quality_control import InteractionNotFoundError

    interaction_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.delete_quality_control.side_effect = InteractionNotFoundError(interaction_id)
        mp.setattr("app.api.quality_control.QualityControlService", lambda db: mock_service)

        response = await test_client.delete(
            f"/interactions/{interaction_id}/quality-control/1",
        )

        assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_quality_control_qc_not_found_returns_404(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that DELETE returns 404 when quality control record does not exist."""
    from app.services.quality_control import QualityControlNotFoundError

    interaction_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.delete_quality_control.side_effect = QualityControlNotFoundError(1, interaction_id)
        mp.setattr("app.api.quality_control.QualityControlService", lambda db: mock_service)

        response = await test_client.delete(
            f"/interactions/{interaction_id}/quality-control/1",
        )

        assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_quality_control_invalid_uuid_returns_400(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that DELETE with invalid interaction_id UUID returns 400."""
    response = await test_client.delete(
        "/interactions/not-a-uuid/quality-control/1",
    )
    assert response.status_code == 400


# ==================== GET /interactions/{id} quality_controls list Tests ====================


@pytest.mark.asyncio
async def test_get_interaction_response_contains_quality_controls_list(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that GET /interactions/{id} response contains quality_controls as a list."""
    from app.infra.db.models.enums import EntityType, SourceType
    from app.schemas.interaction import (
        DurationInfo,
        InteractionDetailResponse,
        ProjectShortResponse,
    )

    project_id = uuid4()
    interaction_id = uuid4()
    detail = InteractionDetailResponse(
        id=interaction_id,
        type=EntityType.VOICE,
        source=SourceType.ROBOT,
        dialog_type="RASA",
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
        start_time=datetime(2024, 1, 1, 10, 0, 0),
        end_time=datetime(2024, 1, 1, 10, 5, 0),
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
        project=ProjectShortResponse(id=project_id, name="Test"),
        channel=None,
        deltam_meta=None,
        genesys_meta=None,
        rasa_meta=None,
        llm_meta=None,
    )
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_interaction.return_value = detail
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/{interaction_id}")
        data = response.json()

        assert response.status_code == 200
        assert "quality_controls" in data
        assert isinstance(data["quality_controls"], list)
        assert len(data["quality_controls"]) == 0


@pytest.mark.asyncio
async def test_get_interaction_response_quality_controls_with_records(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
    sample_qc_response: QualityControlResponse,
) -> None:
    """Test that GET /interactions/{id} response returns multiple quality control records."""
    from app.infra.db.models.enums import EntityType, SourceType
    from app.schemas.interaction import (
        DurationInfo,
        InteractionDetailResponse,
        ProjectShortResponse,
    )

    project_id = uuid4()
    interaction_id = uuid4()
    qc2 = sample_qc_response.model_copy(update={"id": 2, "asr_score": 3.0})
    detail = InteractionDetailResponse(
        id=interaction_id,
        type=EntityType.VOICE,
        source=SourceType.ROBOT,
        dialog_type="RASA",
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
        start_time=datetime(2024, 1, 1, 10, 0, 0),
        end_time=datetime(2024, 1, 1, 10, 5, 0),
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
        quality_controls=[sample_qc_response, qc2],
        project=ProjectShortResponse(id=project_id, name="Test"),
        channel=None,
        deltam_meta=None,
        genesys_meta=None,
        rasa_meta=None,
        llm_meta=None,
    )
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.get_interaction.return_value = detail
        mp.setattr("app.api.interactions.InteractionService", lambda db: mock_service)

        response = await test_client.get(f"/interactions/{interaction_id}")
        data = response.json()

        assert response.status_code == 200
        assert len(data["quality_controls"]) == 2
        assert data["quality_controls"][0]["id"] == 1
        assert data["quality_controls"][1]["id"] == 2


# ==================== Schema Validation Tests ====================


class TestQualityControlCreateRequestValidation:
    """Tests for QualityControlCreateRequest schema validation."""

    def test_empty_body_accepted(self) -> None:
        """Empty body uses defaults."""
        req = QualityControlCreateRequest()
        assert req.tts_variable_handling is True
        assert req.call_result_correct is True
        assert req.is_missing_greeting_farewell is False
        assert req.reviewer_id is None

    def test_full_body_accepted(self) -> None:
        """Full body with all fields is accepted."""
        reviewer_id = uuid4()
        req = QualityControlCreateRequest(
            reviewer_id=reviewer_id,
            asr_score=4.5,
            asr_comment="Good",
            asr_select=3.0,
            tts_score=4.0,
            tts_comment="OK",
            tts_select=2.0,
            tts_error_type="minor",
            tts_error_comment="Slight issue",
            tts_variable_handling=False,
            missing_tts_variables={"var1": "val1"},
            script_score=5.0,
            script_comment="Perfect",
            script_select=5.0,
            script_error_type=None,
            script_error_comment=None,
            scenario_issue=True,
            scenario_issue_details="issue details",
            ai_score=4.0,
            ai_reasoning="Solid",
            call_result_correct=False,
            is_missing_greeting_farewell=True,
            manual_comments="Needs review",
        )
        assert req.reviewer_id == reviewer_id
        assert req.asr_score == 4.5

    def test_invalid_reviewer_id_rejected(self) -> None:
        """Non-UUID reviewer_id is rejected."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            QualityControlCreateRequest.model_validate({"reviewer_id": "not-a-uuid"})

    def test_invalid_score_type_rejected(self) -> None:
        """Non-numeric asr_score is rejected."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            QualityControlCreateRequest.model_validate({"asr_score": "not-a-number"})

    def test_invalid_boolean_type_rejected(self) -> None:
        """Non-boolean tts_variable_handling is rejected."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            QualityControlCreateRequest.model_validate({"tts_variable_handling": "not_bool"})

    def test_missing_tts_variables_dict_accepted(self) -> None:
        """Dict for missing_tts_variables is accepted."""
        req = QualityControlCreateRequest(missing_tts_variables={"k": "v"})
        assert req.missing_tts_variables == {"k": "v"}

    def test_missing_tts_variables_invalid_type_rejected(self) -> None:
        """Non-dict for missing_tts_variables is rejected."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            QualityControlCreateRequest.model_validate({"missing_tts_variables": "not-a-dict"})


class TestQualityControlUpdateRequestValidation:
    """Tests for QualityControlUpdateRequest schema validation."""

    def test_empty_body_accepted(self) -> None:
        """Empty body is accepted (all optional)."""
        req = QualityControlUpdateRequest()
        assert req.asr_score is None
        assert req.tts_variable_handling is None
        assert req.call_result_correct is None

    def test_partial_update_accepted(self) -> None:
        """Partial update body is accepted."""
        req = QualityControlUpdateRequest(asr_score=5.0, manual_comments="Updated")
        assert req.asr_score == 5.0
        assert req.manual_comments == "Updated"
        assert req.tts_score is None

    def test_invalid_score_type_rejected(self) -> None:
        """Non-numeric score is rejected."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            QualityControlUpdateRequest.model_validate({"tts_score": "bad"})

    def test_invalid_boolean_type_rejected(self) -> None:
        """Non-boolean is_missing_greeting_farewell is rejected (dict is not coercible to bool)."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            QualityControlUpdateRequest.model_validate({"is_missing_greeting_farewell": {"nested": True}})


class TestQualityControlResponseValidation:
    """Tests for QualityControlResponse schema validation."""

    def _build_response(self, **overrides: Any) -> QualityControlResponse:
        defaults: dict[str, Any] = {
            "id": 1,
            "reviewer_id": None,
            "asr_score": None,
            "asr_comment": None,
            "asr_select": None,
            "tts_score": None,
            "tts_comment": None,
            "tts_select": None,
            "tts_error_type": None,
            "tts_error_comment": None,
            "tts_variable_handling": True,
            "missing_tts_variables": None,
            "script_score": None,
            "script_comment": None,
            "script_select": None,
            "script_error_type": None,
            "script_error_comment": None,
            "scenario_issue": None,
            "scenario_issue_details": None,
            "ai_score": None,
            "ai_reasoning": None,
            "call_result_correct": True,
            "is_missing_greeting_farewell": False,
            "manual_comments": None,
            "created_at": datetime(2024, 1, 1),
            "updated_at": datetime(2024, 1, 1),
        }
        defaults.update(overrides)
        return QualityControlResponse(**defaults)

    def test_minimal_response(self) -> None:
        """Minimal QualityControlResponse with defaults."""
        resp = self._build_response()
        assert resp.id == 1
        assert resp.call_result_correct is True

    def test_with_scores(self) -> None:
        """Response with all score fields populated."""
        resp = self._build_response(asr_score=4.5, tts_score=3.0, script_score=5.0, ai_score=4.0)
        assert resp.asr_score == 4.5
        assert resp.ai_score == 4.0

    def test_invalid_id_type_rejected(self) -> None:
        """Non-int id is rejected."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            self._build_response(id="not-an-int")

    def test_missing_required_field_rejected(self) -> None:
        """Missing required field (tts_variable_handling) is rejected."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            QualityControlResponse(
                id=1,
                call_result_correct=True,
                is_missing_greeting_farewell=False,
                created_at=datetime(2024, 1, 1),
                updated_at=datetime(2024, 1, 1),
            )  # type: ignore[call-arg]


# ==================== Service Layer Tests ====================


class TestQualityControlService:
    """Tests for QualityControlService business logic."""

    @pytest.mark.asyncio
    async def test_create_forwards_to_repo(self) -> None:
        """Service.create_quality_control calls repo.create and commits."""
        from app.services.quality_control import QualityControlService

        mock_session = AsyncMock(spec=AsyncSession)
        service = QualityControlService(mock_session)

        mock_repo = AsyncMock()
        mock_qc = MagicMock()
        mock_qc.id = 1
        mock_qc.reviewer_id = None
        mock_qc.asr_score = None
        mock_qc.asr_comment = None
        mock_qc.asr_select = None
        mock_qc.tts_score = None
        mock_qc.tts_comment = None
        mock_qc.tts_select = None
        mock_qc.tts_error_type = None
        mock_qc.tts_error_comment = None
        mock_qc.tts_variable_handling = True
        mock_qc.missing_tts_variables = None
        mock_qc.script_score = None
        mock_qc.script_comment = None
        mock_qc.script_select = None
        mock_qc.script_error_type = None
        mock_qc.script_error_comment = None
        mock_qc.scenario_issue = None
        mock_qc.scenario_issue_details = None
        mock_qc.ai_score = None
        mock_qc.ai_reasoning = None
        mock_qc.call_result_correct = True
        mock_qc.is_missing_greeting_farewell = False
        mock_qc.manual_comments = None
        mock_qc.created_at = datetime(2024, 1, 1)
        mock_qc.updated_at = datetime(2024, 1, 1)
        mock_repo.create.return_value = mock_qc
        service._repo = mock_repo

        interaction_id = uuid4()
        # Mock existence check
        mock_result = MagicMock()
        mock_result.scalar.return_value = True
        mock_session.execute.return_value = mock_result

        body = QualityControlCreateRequest(asr_score=4.5)
        result = await service.create_quality_control(interaction_id, body)

        mock_repo.create.assert_called_once()
        mock_session.commit.assert_called_once()
        assert result.id == 1

    @pytest.mark.asyncio
    async def test_create_raises_when_interaction_missing(self) -> None:
        """Service.create_quality_control raises InteractionNotFoundError when interaction absent."""
        from app.services.quality_control import InteractionNotFoundError, QualityControlService

        mock_session = AsyncMock(spec=AsyncSession)
        service = QualityControlService(mock_session)

        mock_result = MagicMock()
        mock_result.scalar.return_value = False
        mock_session.execute.return_value = mock_result

        with pytest.raises(InteractionNotFoundError):
            await service.create_quality_control(uuid4(), QualityControlCreateRequest())

    @pytest.mark.asyncio
    async def test_delete_calls_repo_delete(self) -> None:
        """Service.delete_quality_control calls repo.delete and commits."""
        from app.services.quality_control import QualityControlService

        mock_session = AsyncMock(spec=AsyncSession)
        service = QualityControlService(mock_session)

        mock_repo = AsyncMock()
        mock_qc = MagicMock()
        mock_repo.get_by_id.return_value = mock_qc
        service._repo = mock_repo

        interaction_id = uuid4()
        mock_result = MagicMock()
        mock_result.scalar.return_value = True
        mock_session.execute.return_value = mock_result

        await service.delete_quality_control(interaction_id, 1)

        mock_repo.delete.assert_called_once_with(mock_qc)
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_delete_raises_when_qc_not_found(self) -> None:
        """Service.delete_quality_control raises QualityControlNotFoundError when QC absent."""
        from app.services.quality_control import QualityControlNotFoundError, QualityControlService

        mock_session = AsyncMock(spec=AsyncSession)
        service = QualityControlService(mock_session)

        mock_repo = AsyncMock()
        mock_repo.get_by_id.return_value = None
        service._repo = mock_repo

        interaction_id = uuid4()
        mock_result = MagicMock()
        mock_result.scalar.return_value = True
        mock_session.execute.return_value = mock_result

        with pytest.raises(QualityControlNotFoundError):
            await service.delete_quality_control(interaction_id, 999)

    @pytest.mark.asyncio
    async def test_update_raises_when_qc_not_found(self) -> None:
        """Service.update_quality_control raises QualityControlNotFoundError when QC absent."""
        from app.services.quality_control import QualityControlNotFoundError, QualityControlService

        mock_session = AsyncMock(spec=AsyncSession)
        service = QualityControlService(mock_session)

        mock_repo = AsyncMock()
        mock_repo.get_by_id.return_value = None
        service._repo = mock_repo

        interaction_id = uuid4()
        mock_result = MagicMock()
        mock_result.scalar.return_value = True
        mock_session.execute.return_value = mock_result

        with pytest.raises(QualityControlNotFoundError):
            await service.update_quality_control(interaction_id, 999, QualityControlUpdateRequest())


# ==================== Repository Tests ====================


class TestQualityControlRepository:
    """Tests for QualityControlRepository SQL operations."""

    @staticmethod
    def _make_repo(mock_session: AsyncMock) -> Any:
        from app.infra.db.repositories.quality_control import QualityControlRepository

        return QualityControlRepository(mock_session)

    @pytest.mark.asyncio
    async def test_get_by_id_executes_query(self) -> None:
        """get_by_id executes a query with correct filters."""
        mock_session = AsyncMock(spec=AsyncSession)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        repo = self._make_repo(mock_session)
        interaction_id = uuid4()
        result = await repo.get_by_id(1, interaction_id)

        mock_session.execute.assert_called_once()
        assert result is None

    @pytest.mark.asyncio
    async def test_create_adds_to_session(self) -> None:
        """create adds the model to the session and flushes."""
        mock_session = AsyncMock(spec=AsyncSession)
        repo = self._make_repo(mock_session)

        interaction_id = uuid4()
        await repo.create(interaction_id, {"asr_score": 4.5})

        mock_session.add.assert_called_once()
        mock_session.flush.assert_called_once()
        mock_session.refresh.assert_called_once()

    @pytest.mark.asyncio
    async def test_delete_removes_from_session(self) -> None:
        """delete calls session.delete and flushes."""
        mock_session = AsyncMock(spec=AsyncSession)
        repo = self._make_repo(mock_session)

        mock_qc = MagicMock()
        await repo.delete(mock_qc)

        mock_session.delete.assert_called_once_with(mock_qc)
        mock_session.flush.assert_called_once()
