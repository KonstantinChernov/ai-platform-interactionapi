"""Tests for Pydantic schema metadata snake_case key conversion."""

from datetime import datetime
from typing import Any
from uuid import uuid4

import pytest

from app.infra.db.models.enums import EntityType, SourceType
from app.schemas.interaction import (
    DeltamMetaResponse,
    DurationInfo,
    InteractionDetailResponse,
    MessageResponse,
    ProjectShortResponse,
    QualityControlResponse,
    RasaMetaResponse,
)


class TestMessageResponseMetaDataConversion:
    """Verify MessageResponse.meta_data keys are converted to snake_case."""

    def test_camel_case_dict(self) -> None:
        msg = MessageResponse(
            id=1,
            message_time=datetime(2024, 1, 1),
            meta_data={"phoneNumber": "123", "firstName": "Alice"},
        )
        assert msg.meta_data == {"phone_number": "123", "first_name": "Alice"}

    def test_list_of_dicts(self) -> None:
        msg = MessageResponse(
            id=1,
            message_time=datetime(2024, 1, 1),
            meta_data=[
                {"phoneNumber": "123"},
                {"lastName": "Smith"},
            ],
        )
        assert msg.meta_data == [
            {"phone_number": "123"},
            {"last_name": "Smith"},
        ]

    def test_none_meta_data(self) -> None:
        msg = MessageResponse(
            id=1,
            message_time=datetime(2024, 1, 1),
            meta_data=None,
        )
        assert msg.meta_data is None

    def test_nested_camel_case(self) -> None:
        msg = MessageResponse(
            id=1,
            message_time=datetime(2024, 1, 1),
            meta_data={"outerKey": {"innerKey": "value"}},
        )
        assert msg.meta_data == {"outer_key": {"inner_key": "value"}}

    def test_already_snake_case(self) -> None:
        msg = MessageResponse(
            id=1,
            message_time=datetime(2024, 1, 1),
            meta_data={"phone_number": "123"},
        )
        assert msg.meta_data == {"phone_number": "123"}

    def test_empty_dict(self) -> None:
        msg = MessageResponse(
            id=1,
            message_time=datetime(2024, 1, 1),
            meta_data={},
        )
        assert msg.meta_data == {}


class TestQualityControlResponseMissingTtsVariablesConversion:
    """Verify QualityControlResponse.missing_tts_variables keys are converted."""

    def _make_qc(self, missing_tts_variables: dict[str, Any] | None) -> QualityControlResponse:
        return QualityControlResponse(
            id=1,
            reviewer_id=None,
            asr_score=None,
            asr_comment=None,
            asr_select=None,
            tts_score=None,
            tts_comment=None,
            tts_select=None,
            tts_error_type=None,
            tts_error_comment=None,
            tts_variable_handling=True,
            missing_tts_variables=missing_tts_variables,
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
            manual_comments=None,
            created_at=datetime(2024, 1, 1),
            updated_at=datetime(2024, 1, 1),
        )

    def test_camel_case_keys(self) -> None:
        qc = self._make_qc({"variableName": "temp", "errorCount": 3})
        assert qc.missing_tts_variables == {"variable_name": "temp", "error_count": 3}

    def test_none(self) -> None:
        qc = self._make_qc(None)
        assert qc.missing_tts_variables is None

    def test_nested(self) -> None:
        qc = self._make_qc({"outerKey": {"innerKey": "val"}})
        assert qc.missing_tts_variables == {"outer_key": {"inner_key": "val"}}


class TestRasaMetaResponseRasaStepsConversion:
    """Verify RasaMetaResponse.rasa_steps keys are converted."""

    def test_camel_case_keys(self) -> None:
        rasa = RasaMetaResponse(
            id=1,
            rasa_steps={"stepName": "greet", "nextAction": "respond"},
            created_at=datetime(2024, 1, 1),
            updated_at=datetime(2024, 1, 1),
        )
        assert rasa.rasa_steps == {"step_name": "greet", "next_action": "respond"}

    def test_none(self) -> None:
        rasa = RasaMetaResponse(
            id=1,
            rasa_steps=None,
            created_at=datetime(2024, 1, 1),
            updated_at=datetime(2024, 1, 1),
        )
        assert rasa.rasa_steps is None

    def test_already_snake_case(self) -> None:
        rasa = RasaMetaResponse(
            id=1,
            rasa_steps={"step_name": "greet"},
            created_at=datetime(2024, 1, 1),
            updated_at=datetime(2024, 1, 1),
        )
        assert rasa.rasa_steps == {"step_name": "greet"}


class TestDeltamMetaResponseMetaDataConversion:
    """Verify DeltamMetaResponse.meta_data keys are converted."""

    def test_camel_case_keys(self) -> None:
        deltam = DeltamMetaResponse(
            id=1,
            meta_data={"loanType": "auto", "paymentDate": "2024-01-01"},
            created_at=datetime(2024, 1, 1),
            updated_at=datetime(2024, 1, 1),
        )
        assert deltam.meta_data == {"loan_type": "auto", "payment_date": "2024-01-01"}

    def test_none(self) -> None:
        deltam = DeltamMetaResponse(
            id=1,
            meta_data=None,
            created_at=datetime(2024, 1, 1),
            updated_at=datetime(2024, 1, 1),
        )
        assert deltam.meta_data is None


class TestInteractionDetailResponseJsonbConversion:
    """Verify InteractionDetailResponse meta_data/metric_steps/events are converted."""

    def _make_detail(
        self,
        meta_data: Any = None,
        metric_steps: Any = None,
        events: Any = None,
    ) -> InteractionDetailResponse:
        project_id = uuid4()
        return InteractionDetailResponse(
            id=uuid4(),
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
            meta_data=meta_data,
            metric_steps=metric_steps,
            events=events,
            start_time=datetime(2024, 1, 1),
            end_time=datetime(2024, 1, 1),
            audio_url=None,
            hangup_reason=None,
            result_call=None,
            duration=None,
            phone_number=None,
            payload_name=None,
            is_interrupted=False,
            is_fallback=False,
            is_empty=False,
            is_problem=False,
            is_error=False,
            error_type=None,
            error_message=None,
            created_at=datetime(2024, 1, 1),
            updated_at=datetime(2024, 1, 1),
            rating=None,
            feedback=None,
            feedback_created_at=datetime(2024, 1, 1),
            feedback_updated_at=datetime(2024, 1, 1),
            duration_info=DurationInfo(phrase_count=0, duration_seconds=0),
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

    def test_meta_data_camel_to_snake(self) -> None:
        detail = self._make_detail(meta_data={"callId": "abc", "phoneNumber": "123"})
        assert detail.meta_data == {"call_id": "abc", "phone_number": "123"}

    def test_metric_steps_camel_to_snake(self) -> None:
        detail = self._make_detail(metric_steps={"stepDuration": 5, "stepName": "greet"})
        assert detail.metric_steps == {"step_duration": 5, "step_name": "greet"}

    def test_events_camel_to_snake(self) -> None:
        detail = self._make_detail(events=[{"eventType": "start"}, {"eventName": "end"}])
        assert detail.events == [{"event_type": "start"}, {"event_name": "end"}]

    def test_all_none(self) -> None:
        detail = self._make_detail()
        assert detail.meta_data is None
        assert detail.metric_steps is None
        assert detail.events is None

    def test_nested_meta_data(self) -> None:
        detail = self._make_detail(meta_data={"outerKey": {"innerKey": {"deepKey": "val"}}})
        assert detail.meta_data == {"outer_key": {"inner_key": {"deep_key": "val"}}}

    def test_consecutive_uppercase_keys(self) -> None:
        detail = self._make_detail(meta_data={"HTMLParser": "v1", "getHTTPResponse": 200})
        assert detail.meta_data == {"html_parser": "v1", "get_http_response": 200}

    def test_non_dict_metadata_passthrough(self) -> None:
        detail = self._make_detail(meta_data="plain_string")
        assert detail.meta_data == "plain_string"

    def test_messages_meta_data_also_converted(self) -> None:
        detail = self._make_detail()
        detail_with_msgs = InteractionDetailResponse(
            **{
                **detail.model_dump(),
                "messages": [
                    {
                        "id": 1,
                        "message_time": datetime(2024, 1, 1),
                        "meta_data": {"phoneNumber": "123"},
                    }
                ],
            }
        )
        assert detail_with_msgs.messages[0].meta_data == {"phone_number": "123"}

    @pytest.mark.parametrize(
        ("field", "value", "expected"),
        [
            ("meta_data", {}, {}),
            ("metric_steps", {}, {}),
            ("events", [], []),
        ],
    )
    def test_empty_containers(self, field: str, value: Any, expected: Any) -> None:
        detail = self._make_detail(**{field: value})
        assert getattr(detail, field) == expected
