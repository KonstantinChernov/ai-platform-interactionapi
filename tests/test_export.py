"""Tests for dialog export functionality."""

import io
import json
import tempfile
from collections.abc import AsyncGenerator
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID, uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from openpyxl import load_workbook
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db_session
from app.infra.db.models.enums import DialogType, LanguageType, SourceType, SpeakerRole
from app.main import app
from app.services.export import (
    XLSX_COLUMNS,
    _decode_json_string,
    _extract_link,
    _extract_suggest,
    _extract_tools,
    _get_meta_items,
    _resolve_sender_id,
    build_export_row,
)


def _make_export_get_for_export_mock(*items: Any) -> Any:
    async def _impl(**kwargs: Any) -> AsyncGenerator[Any, None]:
        for item in items:
            yield item

    return _impl


def _minimal_xlsx_spooled() -> tempfile.SpooledTemporaryFile[bytes]:
    from openpyxl import Workbook

    tmp = tempfile.SpooledTemporaryFile(max_size=1024 * 1024, mode="w+b")
    wb = Workbook(write_only=True)
    ws = wb.create_sheet("Sheet", 0)
    ws.append(XLSX_COLUMNS)
    wb.save(tmp)
    tmp.seek(0)
    return tmp


# ==================== Fixtures ====================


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


def _make_message(
    role: SpeakerRole | None = SpeakerRole.USER,
    content: str = "Hello",
    meta_data: Any = None,
    message_time: datetime | None = None,
    rating: str | None = None,
    feedback: str | None = None,
) -> MagicMock:
    """Build a mock message object."""
    msg = MagicMock()
    msg.role = role
    msg.content = content
    msg.meta_data = meta_data
    msg.message_time = message_time or datetime(2024, 1, 1, 10, 0, 0, tzinfo=UTC)
    msg.rating = rating
    msg.feedback = feedback
    return msg


def _make_interaction(
    interaction_id: UUID | None = None,
    meta_data: dict[str, Any] | None = None,
    messages: list[Any] | None = None,
    quality_controls: list[Any] | None = None,
) -> MagicMock:
    """Build a mock interaction object."""
    interaction = MagicMock()
    interaction.id = interaction_id or uuid4()
    interaction.meta_data = meta_data
    interaction.messages = messages or []
    interaction.quality_controls = quality_controls or []
    interaction.start_time = datetime(2024, 1, 1, 10, 0, 0, tzinfo=UTC)
    return interaction


def _make_qc(ai_reasoning: str | None = None) -> MagicMock:
    """Build a mock quality control object."""
    qc = MagicMock()
    qc.ai_reasoning = ai_reasoning
    return qc


# ==================== _decode_json_string Tests ====================


class TestDecodeJsonString:
    def test_decodes_json_string(self) -> None:
        result = _decode_json_string('{"key": "value"}')
        assert result == {"key": "value"}

    def test_returns_non_string_as_is(self) -> None:
        data = {"key": "value"}
        assert _decode_json_string(data) is data

    def test_returns_invalid_json_string_as_is(self) -> None:
        assert _decode_json_string("not json") == "not json"

    def test_decodes_json_list_string(self) -> None:
        result = _decode_json_string('[{"a": 1}]')
        assert result == [{"a": 1}]

    def test_returns_none_as_is(self) -> None:
        assert _decode_json_string(None) is None

    def test_returns_int_as_is(self) -> None:
        assert _decode_json_string(42) == 42

    def test_handles_unicode_escapes_in_json(self) -> None:
        result = _decode_json_string('{"text": "\\u041f\\u0440\\u0438\\u0432\\u0435\\u0442"}')
        assert result == {"text": "\u041f\u0440\u0438\u0432\u0435\u0442"}


# ==================== _extract_suggest Tests ====================


class TestExtractSuggest:
    def test_extracts_suggestions_with_nested_data(self) -> None:
        meta = [
            {
                "type": "suggestions",
                "data": json.dumps({"data": [{"value": "opt1"}, {"value": "opt2"}]}),
            }
        ]
        assert _extract_suggest(meta) == "list[opt1/opt2]"

    def test_extracts_suggestions_with_flat_data_list(self) -> None:
        meta = [
            {
                "type": "suggestions",
                "data": json.dumps([{"value": "a"}, {"value": "b"}]),
            }
        ]
        assert _extract_suggest(meta) == "list[a/b]"

    def test_returns_empty_when_no_suggestions(self) -> None:
        meta = [{"type": "links", "data": "{}"}]
        assert _extract_suggest(meta) == ""

    def test_returns_empty_for_empty_list(self) -> None:
        assert _extract_suggest([]) == ""

    def test_handles_already_decoded_data(self) -> None:
        meta = [
            {
                "type": "suggestions",
                "data": {"data": [{"value": "x"}, {"value": "y"}]},
            }
        ]
        assert _extract_suggest(meta) == "list[x/y]"

    def test_handles_unicode_in_suggestions(self) -> None:
        meta = [
            {
                "type": "suggestions",
                "data": json.dumps({"data": [{"value": "\u041f\u0440\u0438\u0432\u0435\u0442"}]}),
            }
        ]
        result = _extract_suggest(meta)
        assert "\u041f\u0440\u0438\u0432\u0435\u0442" in result

    def test_single_suggestion(self) -> None:
        meta = [
            {
                "type": "suggestions",
                "data": json.dumps({"data": [{"value": "only"}]}),
            }
        ]
        assert _extract_suggest(meta) == "list[only]"


# ==================== _extract_link Tests ====================


class TestExtractLink:
    def test_extracts_links_with_nested_data(self) -> None:
        inner = [{"title": "Google", "value": "https://google.com"}]
        meta = [{"type": "links", "data": json.dumps({"data": inner})}]
        result = _extract_link(meta)
        parsed = json.loads(result)
        assert parsed == inner

    def test_extracts_links_with_flat_data_list(self) -> None:
        inner = [{"title": "Example", "value": "https://example.com"}]
        meta = [{"type": "links", "data": json.dumps(inner)}]
        result = _extract_link(meta)
        parsed = json.loads(result)
        assert parsed == inner

    def test_returns_empty_when_no_links(self) -> None:
        meta = [{"type": "suggestions", "data": "{}"}]
        assert _extract_link(meta) == ""

    def test_returns_empty_for_empty_list(self) -> None:
        assert _extract_link([]) == ""

    def test_handles_unicode_in_links(self) -> None:
        inner = [{"title": "\u0421\u0441\u044b\u043b\u043a\u0430", "value": "https://example.com"}]
        meta = [{"type": "links", "data": json.dumps(inner)}]
        result = _extract_link(meta)
        assert "\u0421\u0441\u044b\u043b\u043a\u0430" in result


# ==================== _extract_tools Tests ====================


class TestExtractTools:
    def test_extracts_tools_skipping_suggestions_and_links(self) -> None:
        meta = [
            {"type": "suggestions", "data": "{}"},
            {"type": "links", "data": "{}"},
            {"type": "rag_tool", "data": json.dumps({"result": "found"})},
            {"type": "call_operator", "data": json.dumps({"status": "ok"})},
        ]
        tools = _extract_tools(meta)
        assert len(tools) == 2
        assert tools[0][0] == "rag_tool"
        assert tools[1][0] == "call_operator"

    def test_limits_to_5_tools(self) -> None:
        meta = [{"type": f"tool_{i}", "data": f'{{"val": {i}}}'} for i in range(8)]
        tools = _extract_tools(meta)
        assert len(tools) == 5

    def test_returns_empty_when_no_tools(self) -> None:
        meta = [
            {"type": "suggestions", "data": "{}"},
            {"type": "links", "data": "{}"},
        ]
        assert _extract_tools(meta) == []

    def test_returns_empty_for_empty_meta(self) -> None:
        assert _extract_tools([]) == []

    def test_tool_data_decoded_from_json_string(self) -> None:
        meta = [{"type": "my_tool", "data": json.dumps({"key": "val"})}]
        tools = _extract_tools(meta)
        assert len(tools) == 1
        assert tools[0][0] == "my_tool"
        parsed = json.loads(tools[0][1])
        assert parsed == {"key": "val"}

    def test_tool_data_already_decoded(self) -> None:
        meta = [{"type": "my_tool", "data": {"key": "val"}}]
        tools = _extract_tools(meta)
        assert len(tools) == 1
        parsed = json.loads(tools[0][1])
        assert parsed == {"key": "val"}


# ==================== _resolve_sender_id Tests ====================


class TestResolveSenderId:
    def test_user_role_uses_interaction_meta_user_id(self) -> None:
        iid = uuid4()
        result = _resolve_sender_id(SpeakerRole.USER, {"user_id": "u123"}, iid, None)
        assert result == "u123"

    def test_bot_role_uses_interaction_meta_user_id(self) -> None:
        iid = uuid4()
        result = _resolve_sender_id(SpeakerRole.BOT, {"user_id": "u456"}, iid, None)
        assert result == "u456"

    def test_user_role_fallback_to_interaction_id(self) -> None:
        iid = uuid4()
        result = _resolve_sender_id(SpeakerRole.USER, {}, iid, None)
        assert result == str(iid)

    def test_user_role_none_meta_fallback_to_interaction_id(self) -> None:
        iid = uuid4()
        result = _resolve_sender_id(SpeakerRole.USER, None, iid, None)
        assert result == str(iid)

    def test_operator_role_from_dict_meta(self) -> None:
        iid = uuid4()
        result = _resolve_sender_id(SpeakerRole.OPERATOR, None, iid, {"operator_id": "op1"})
        assert result == "op1"

    def test_operator_role_from_list_meta(self) -> None:
        iid = uuid4()
        result = _resolve_sender_id(SpeakerRole.OPERATOR, None, iid, [{"operator_id": "op2"}])
        assert result == "op2"

    def test_operator_role_missing_operator_id_returns_none(self) -> None:
        iid = uuid4()
        result = _resolve_sender_id(SpeakerRole.OPERATOR, None, iid, {"other": "data"})
        assert result is None

    def test_operator_role_none_meta_returns_none(self) -> None:
        iid = uuid4()
        result = _resolve_sender_id(SpeakerRole.OPERATOR, None, iid, None)
        assert result is None

    def test_none_role_returns_none(self) -> None:
        iid = uuid4()
        result = _resolve_sender_id(None, None, iid, None)
        assert result is None


# ==================== _get_meta_items Tests ====================


class TestGetMetaItems:
    def test_list_of_dicts(self) -> None:
        data: list[dict[str, Any]] = [{"type": "a"}, {"type": "b"}]
        assert _get_meta_items(data) == data

    def test_single_dict_wraps_in_list(self) -> None:
        data: dict[str, Any] = {"type": "a"}
        assert _get_meta_items(data) == [data]

    def test_none_returns_empty(self) -> None:
        assert _get_meta_items(None) == []

    def test_string_returns_empty(self) -> None:
        assert _get_meta_items("not a dict") == []

    def test_list_with_non_dicts_filters(self) -> None:
        data: list[Any] = [{"type": "a"}, "bad", 123, {"type": "b"}]
        result = _get_meta_items(data)
        assert len(result) == 2
        assert result[0] == {"type": "a"}
        assert result[1] == {"type": "b"}


# ==================== build_export_row Tests ====================


class TestBuildExportRow:
    def test_basic_row_structure(self) -> None:
        iid = uuid4()
        msg = _make_message(role=SpeakerRole.USER, content="Hi")
        row = build_export_row(msg, iid, None, None)
        assert len(row) == len(XLSX_COLUMNS)

    def test_row_with_all_fields(self) -> None:
        iid = uuid4()
        meta_items = [
            {"type": "suggestions", "data": json.dumps({"data": [{"value": "s1"}]})},
            {"type": "links", "data": json.dumps([{"title": "t", "value": "v"}])},
            {"type": "rag_tool", "data": json.dumps({"r": 1})},
        ]
        msg = _make_message(
            role=SpeakerRole.BOT,
            content="Response",
            meta_data=meta_items,
            rating="5",
            feedback="Good",
        )
        row = build_export_row(msg, iid, {"user_id": "uid1"}, "ai reason")

        assert row[1] == "uid1"  # sender_id
        assert row[2] == str(iid)  # dialog ID
        assert row[3] == "BOT"  # sender
        assert row[4] == "Response"  # pharse
        assert row[5] == ""  # Censor
        assert "s1" in row[6]  # Suggest
        assert row[7] != ""  # Link
        assert row[8] == "rag_tool"  # tool1
        assert row[9] != ""  # tool1_responce
        assert row[18] == "ai reason"  # thougts
        assert row[19] == "5"  # Feedback
        assert row[20] == "Good"  # Feedback text

    def test_row_empty_meta_data(self) -> None:
        iid = uuid4()
        msg = _make_message(meta_data=None)
        row = build_export_row(msg, iid, None, None)
        assert row[6] == ""  # Suggest
        assert row[7] == ""  # Link
        for i in range(8, 18):
            assert row[i] == ""  # tools

    def test_row_with_more_than_5_tools(self) -> None:
        iid = uuid4()
        meta_items = [{"type": f"tool_{i}", "data": f'{{"v": {i}}}'} for i in range(8)]
        msg = _make_message(meta_data=meta_items)
        row = build_export_row(msg, iid, None, None)
        assert row[8] == "tool_0"
        assert row[16] == "tool_4"
        assert len(row) == len(XLSX_COLUMNS)

    def test_row_operator_sender_id(self) -> None:
        iid = uuid4()
        msg = _make_message(role=SpeakerRole.OPERATOR, meta_data={"operator_id": "op1"})
        row = build_export_row(msg, iid, None, None)
        assert row[1] == "op1"

    def test_row_none_role(self) -> None:
        iid = uuid4()
        msg = _make_message(role=None)
        row = build_export_row(msg, iid, None, None)
        assert row[1] is None
        assert row[3] is None


# ==================== ExportService Tests ====================


class TestExportService:
    @pytest.mark.asyncio
    async def test_export_returns_valid_xlsx_bytes(self) -> None:
        from app.services.export import ExportService

        mock_session = AsyncMock(spec=AsyncSession)
        service = ExportService(mock_session)

        msg = _make_message(role=SpeakerRole.USER, content="Hello")
        interaction = _make_interaction(messages=[msg])
        mock_repo = MagicMock()
        mock_repo.get_for_export = MagicMock(side_effect=_make_export_get_for_export_mock(interaction))
        service._repo = mock_repo

        result = await service.export_dialogs_xlsx()
        wb = load_workbook(result)
        ws = wb.active
        assert ws is not None
        rows = list(ws.iter_rows(values_only=True))
        assert rows[0] == tuple(XLSX_COLUMNS)
        assert len(rows) == 2

    @pytest.mark.asyncio
    async def test_export_empty_interactions(self) -> None:
        from app.services.export import ExportService

        mock_session = AsyncMock(spec=AsyncSession)
        service = ExportService(mock_session)

        mock_repo = MagicMock()
        mock_repo.get_for_export = MagicMock(side_effect=_make_export_get_for_export_mock())
        service._repo = mock_repo

        result = await service.export_dialogs_xlsx()
        wb = load_workbook(result)
        ws = wb.active
        assert ws is not None
        rows = list(ws.iter_rows(values_only=True))
        assert len(rows) == 1  # header only

    @pytest.mark.asyncio
    async def test_export_multiple_messages_per_interaction(self) -> None:
        from app.services.export import ExportService

        mock_session = AsyncMock(spec=AsyncSession)
        service = ExportService(mock_session)

        msg1 = _make_message(
            role=SpeakerRole.USER,
            content="Hi",
            message_time=datetime(2024, 1, 1, 10, 0, 0, tzinfo=UTC),
        )
        msg2 = _make_message(
            role=SpeakerRole.BOT,
            content="Hello",
            message_time=datetime(2024, 1, 1, 10, 0, 5, tzinfo=UTC),
        )
        interaction = _make_interaction(messages=[msg2, msg1])

        mock_repo = MagicMock()
        mock_repo.get_for_export = MagicMock(side_effect=_make_export_get_for_export_mock(interaction))
        service._repo = mock_repo

        result = await service.export_dialogs_xlsx()
        wb = load_workbook(result)
        ws = wb.active
        assert ws is not None
        rows = list(ws.iter_rows(values_only=True))
        assert len(rows) == 3  # header + 2 messages
        assert rows[1][4] == "Hi"  # first message by time
        assert rows[2][4] == "Hello"

    @pytest.mark.asyncio
    async def test_export_with_quality_control(self) -> None:
        from app.services.export import ExportService

        mock_session = AsyncMock(spec=AsyncSession)
        service = ExportService(mock_session)

        msg = _make_message()
        qc = _make_qc(ai_reasoning="good dialog")
        interaction = _make_interaction(messages=[msg], quality_controls=[qc])

        mock_repo = MagicMock()
        mock_repo.get_for_export = MagicMock(side_effect=_make_export_get_for_export_mock(interaction))
        service._repo = mock_repo

        result = await service.export_dialogs_xlsx()
        wb = load_workbook(result)
        ws = wb.active
        assert ws is not None
        rows = list(ws.iter_rows(values_only=True))
        assert rows[1][18] == "good dialog"  # thougts column

    @pytest.mark.asyncio
    async def test_export_forwards_filters_to_repo(self) -> None:
        from app.services.export import ExportService

        mock_session = AsyncMock(spec=AsyncSession)
        service = ExportService(mock_session)

        mock_repo = MagicMock()
        mock_repo.get_for_export = MagicMock(side_effect=_make_export_get_for_export_mock())
        service._repo = mock_repo

        pid = uuid4()
        await service.export_dialogs_xlsx(project_id=pid, status="completed", language=LanguageType.RU, rating="x")

        call_kwargs = mock_repo.get_for_export.call_args.kwargs
        assert call_kwargs["project_id"] == pid
        assert call_kwargs["status"] == "completed"
        assert call_kwargs["language"] == LanguageType.RU
        assert call_kwargs["rating"] == "x"

    @pytest.mark.asyncio
    async def test_export_messages_sorted_by_time(self) -> None:
        from app.services.export import ExportService

        mock_session = AsyncMock(spec=AsyncSession)
        service = ExportService(mock_session)

        t1 = datetime(2024, 1, 1, 10, 2, 0, tzinfo=UTC)
        t2 = datetime(2024, 1, 1, 10, 0, 0, tzinfo=UTC)
        t3 = datetime(2024, 1, 1, 10, 1, 0, tzinfo=UTC)
        msg1 = _make_message(content="third", message_time=t1)
        msg2 = _make_message(content="first", message_time=t2)
        msg3 = _make_message(content="second", message_time=t3)
        interaction = _make_interaction(messages=[msg1, msg2, msg3])

        mock_repo = MagicMock()
        mock_repo.get_for_export = MagicMock(side_effect=_make_export_get_for_export_mock(interaction))
        service._repo = mock_repo

        result = await service.export_dialogs_xlsx()
        wb = load_workbook(result)
        ws = wb.active
        assert ws is not None
        rows = list(ws.iter_rows(values_only=True))
        assert rows[1][4] == "first"
        assert rows[2][4] == "second"
        assert rows[3][4] == "third"

    @pytest.mark.asyncio
    async def test_export_interaction_with_no_messages_yields_header_only(self) -> None:
        from app.services.export import ExportService

        mock_session = AsyncMock(spec=AsyncSession)
        service = ExportService(mock_session)
        interaction = _make_interaction(messages=[])
        mock_repo = MagicMock()
        mock_repo.get_for_export = MagicMock(side_effect=_make_export_get_for_export_mock(interaction))
        service._repo = mock_repo

        result = await service.export_dialogs_xlsx()
        wb = load_workbook(result)
        ws = wb.active
        assert ws is not None
        rows = list(ws.iter_rows(values_only=True))
        assert len(rows) == 1


# ==================== API Endpoint Tests ====================


@pytest.mark.asyncio
async def test_export_dialogs_returns_200_xlsx(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that export endpoint returns HTTP 200 with XLSX content type."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        from openpyxl import Workbook

        wb = Workbook(write_only=True)
        ws = wb.create_sheet("Sheet", 0)
        ws.append(XLSX_COLUMNS)
        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)
        mock_service.export_dialogs_xlsx = AsyncMock(return_value=buf)
        mp.setattr("app.api.export.ExportService", lambda db: mock_service)

        response = await test_client.get("/interactions/export/dialogs")

        assert response.status_code == 200
        assert "spreadsheetml" in response.headers["content-type"]
        assert "dialogs_export.xlsx" in response.headers.get("content-disposition", "")


@pytest.mark.asyncio
async def test_export_dialogs_closes_spooled_file_after_body_read(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Streaming export closes the spooled XLSX file after the client reads the body."""
    tmp = _minimal_xlsx_spooled()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.export_dialogs_xlsx = AsyncMock(return_value=tmp)
        mp.setattr("app.api.export.ExportService", lambda db: mock_service)

        response = await test_client.get("/interactions/export/dialogs")
        assert response.status_code == 200
        await response.aread()

    assert tmp.closed


@pytest.mark.asyncio
async def test_export_dialogs_with_filters(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that export endpoint forwards filter parameters to service."""
    project_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.export_dialogs_xlsx = AsyncMock(side_effect=lambda **_kw: _minimal_xlsx_spooled())
        mp.setattr("app.api.export.ExportService", lambda db: mock_service)

        await test_client.get(
            f"/interactions/export/dialogs?project_id={project_id}&status=completed&source=ROBOT&dialog_type=LLM"
        )

        call_kwargs = mock_service.export_dialogs_xlsx.call_args.kwargs
        assert call_kwargs["project_id"] == project_id
        assert call_kwargs["status"] == "completed"
        assert call_kwargs["source"] == SourceType.ROBOT
        assert call_kwargs["dialog_type"] == DialogType.LLM


@pytest.mark.asyncio
async def test_export_dialogs_with_date_filters(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that export endpoint accepts timezone-aware date filters."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.export_dialogs_xlsx = AsyncMock(side_effect=lambda **_kw: _minimal_xlsx_spooled())
        mp.setattr("app.api.export.ExportService", lambda db: mock_service)

        response = await test_client.get(
            "/interactions/export/dialogs?start_date=2026-01-13T20:00:00.000Z&end_date=2026-01-14T20:00:00.000Z"
        )

        assert response.status_code == 200
        call_kwargs = mock_service.export_dialogs_xlsx.call_args.kwargs
        assert call_kwargs["start_date"] == datetime(2026, 1, 13, 20, 0, 0, tzinfo=UTC)
        assert call_kwargs["end_date"] == datetime(2026, 1, 14, 20, 0, 0, tzinfo=UTC)


@pytest.mark.asyncio
async def test_export_dialogs_invalid_dialog_type_returns_400(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that export endpoint returns 400 for invalid dialog_type."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.export_dialogs_xlsx = AsyncMock(side_effect=lambda **_kw: _minimal_xlsx_spooled())
        mp.setattr("app.api.export.ExportService", lambda db: mock_service)

        response = await test_client.get("/interactions/export/dialogs?dialog_type=INVALID")

        assert response.status_code == 400


@pytest.mark.asyncio
async def test_export_dialogs_invalid_source_returns_400(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that export endpoint returns 400 for invalid source."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.export_dialogs_xlsx = AsyncMock(side_effect=lambda **_kw: _minimal_xlsx_spooled())
        mp.setattr("app.api.export.ExportService", lambda db: mock_service)

        response = await test_client.get("/interactions/export/dialogs?source=INVALID")

        assert response.status_code == 400


@pytest.mark.asyncio
async def test_export_dialogs_negative_dialog_length_returns_400(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that export endpoint returns 400 for negative dialog_length."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.export_dialogs_xlsx = AsyncMock(side_effect=lambda **_kw: _minimal_xlsx_spooled())
        mp.setattr("app.api.export.ExportService", lambda db: mock_service)

        response = await test_client.get("/interactions/export/dialogs?dialog_length=-1")

        assert response.status_code == 400


@pytest.mark.asyncio
async def test_export_dialogs_invalid_language_returns_400(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that export endpoint returns 400 for invalid language enum."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.export_dialogs_xlsx = AsyncMock(side_effect=lambda **_kw: _minimal_xlsx_spooled())
        mp.setattr("app.api.export.ExportService", lambda db: mock_service)

        response = await test_client.get("/interactions/export/dialogs?language=INVALID")

        assert response.status_code == 400


@pytest.mark.asyncio
async def test_export_dialogs_all_filters_forwarded(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that ALL filter params are correctly forwarded to service."""
    project_id = uuid4()
    channel_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.export_dialogs_xlsx = AsyncMock(side_effect=lambda **_kw: _minimal_xlsx_spooled())
        mp.setattr("app.api.export.ExportService", lambda db: mock_service)

        response = await test_client.get(
            "/interactions/export/dialogs"
            f"?project_id={project_id}"
            f"&channel_id={channel_id}"
            "&dialog_type=LLM"
            "&start_date=2026-01-13T20:00:00.000Z"
            "&end_date=2026-01-14T20:00:00.000Z"
            "&phone_number=%2B123"
            "&status=completed"
            "&source=ROBOT"
            "&result_call=success"
            "&is_autoban=true"
            "&is_autocensor=false"
            "&language=RU"
            "&dialog_length=5"
            "&is_rag=true"
            "&is_transfered_to_operator=false"
            "&message_content_search=hello"
        )

        assert response.status_code == 200
        kw = mock_service.export_dialogs_xlsx.call_args.kwargs
        assert kw["project_id"] == project_id
        assert kw["channel_id"] == channel_id
        assert kw["dialog_type"] == DialogType.LLM
        assert kw["start_date"] == datetime(2026, 1, 13, 20, 0, 0, tzinfo=UTC)
        assert kw["end_date"] == datetime(2026, 1, 14, 20, 0, 0, tzinfo=UTC)
        assert kw["phone_number"] == "+123"
        assert kw["status"] == "completed"
        assert kw["source"] == SourceType.ROBOT
        assert kw["result_call"] == ["success"]
        assert kw["is_autoban"] is True
        assert kw["is_autocensor"] is False
        assert kw["language"] == LanguageType.RU
        assert kw["dialog_length"] == 5
        assert kw["is_rag"] is True
        assert kw["is_transfered_to_operator"] is False
        assert kw["message_content_search"] == "hello"


@pytest.mark.asyncio
async def test_export_dialogs_default_filters_none(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that all filters default to None when not provided."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.export_dialogs_xlsx = AsyncMock(side_effect=lambda **_kw: _minimal_xlsx_spooled())
        mp.setattr("app.api.export.ExportService", lambda db: mock_service)

        response = await test_client.get("/interactions/export/dialogs")

        assert response.status_code == 200
        kw = mock_service.export_dialogs_xlsx.call_args.kwargs
        assert kw["project_id"] is None
        assert kw["channel_id"] is None
        assert kw["dialog_type"] is None
        assert kw["start_date"] is None
        assert kw["end_date"] is None
        assert kw["phone_number"] is None
        assert kw["status"] is None
        assert kw["source"] is None
        assert kw["result_call"] is None
        assert kw["is_autoban"] is None
        assert kw["is_autocensor"] is None
        assert kw["language"] is None
        assert kw["dialog_length"] is None
        assert kw["duration_min"] is None
        assert kw["duration_max"] is None
        assert kw["is_rag"] is None
        assert kw["is_transfered_to_operator"] is None
        assert kw["message_content_search"] is None


@pytest.mark.asyncio
async def test_export_dialogs_duration_range_forwarded(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """duration_min and duration_max are forwarded to export service."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.export_dialogs_xlsx = AsyncMock(side_effect=lambda **_kw: _minimal_xlsx_spooled())
        mp.setattr("app.api.export.ExportService", lambda db: mock_service)

        response = await test_client.get("/interactions/export/dialogs?duration_min=30&duration_max=120")

        assert response.status_code == 200
        kw = mock_service.export_dialogs_xlsx.call_args.kwargs
        assert kw["duration_min"] == 30
        assert kw["duration_max"] == 120


@pytest.mark.asyncio
async def test_export_dialogs_negative_duration_min_returns_400(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Export endpoint returns 400 for negative duration_min."""
    response = await test_client.get("/interactions/export/dialogs?duration_min=-1")
    assert response.status_code == 400


# ==================== Repository get_for_export Tests ====================


class TestInteractionRepositoryGetForExport:
    @staticmethod
    def _make_repo(mock_session: AsyncMock) -> Any:
        from app.infra.db.repositories.interaction import InteractionRepository

        return InteractionRepository(mock_session)

    @staticmethod
    def _setup_mock_session() -> AsyncMock:
        mock_session = AsyncMock(spec=AsyncSession)
        stream_result = MagicMock()
        stream_result.close = AsyncMock()

        class _EmptyScalars:
            def __aiter__(self) -> "_EmptyScalars":
                return self

            async def __anext__(self) -> Any:
                raise StopAsyncIteration

        stream_result.unique.return_value.scalars.return_value = _EmptyScalars()
        mock_session.stream = AsyncMock(return_value=stream_result)
        return mock_session

    @staticmethod
    def _extract_sql(mock_session: AsyncMock) -> str:
        query = mock_session.stream.call_args[0][0]
        return str(query.compile(compile_kwargs={"literal_binds": True}))

    @pytest.mark.asyncio
    async def test_get_for_export_no_pagination(self) -> None:
        """get_for_export does not include OFFSET/LIMIT."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        async for _ in repo.get_for_export():
            pass

        sql = self._extract_sql(mock_session)
        assert "LIMIT" not in sql.upper()
        assert "OFFSET" not in sql.upper()

    @pytest.mark.asyncio
    async def test_get_for_export_with_project_filter(self) -> None:
        """get_for_export applies project_id filter."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        pid = uuid4()
        async for _ in repo.get_for_export(project_id=pid):
            pass

        sql = self._extract_sql(mock_session)
        assert "project_id" in sql.lower()

    @pytest.mark.asyncio
    async def test_get_for_export_with_message_search_builds_exists(self) -> None:
        """get_for_export with message_content_search produces EXISTS subquery."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        async for _ in repo.get_for_export(message_content_search="test"):
            pass

        sql = self._extract_sql(mock_session)
        assert "EXISTS" in sql.upper()

    @pytest.mark.asyncio
    async def test_get_for_export_without_search_no_exists(self) -> None:
        """get_for_export without message_content_search has no EXISTS."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        async for _ in repo.get_for_export():
            pass

        sql = self._extract_sql(mock_session)
        assert "EXISTS" not in sql.upper()

    @pytest.mark.asyncio
    async def test_get_for_export_orders_by_created_at_desc(self) -> None:
        """get_for_export orders results by created_at DESC."""
        mock_session = self._setup_mock_session()
        repo = self._make_repo(mock_session)

        async for _ in repo.get_for_export():
            pass

        sql = self._extract_sql(mock_session)
        assert "ORDER BY" in sql.upper()
        assert "created_at" in sql.lower()

    @pytest.mark.asyncio
    async def test_hydrate_export_relations_uses_set_committed_value(self) -> None:
        """Avoid relationship __set__ (asyncpg MissingGreenlet: sync lazy load on old value)."""
        from app.infra.db.models.interaction import Interaction

        iid = uuid4()
        mock_msg = SimpleNamespace()
        mock_msg.interaction_id = iid
        r_msg = MagicMock()
        r_msg.scalars.return_value.all.return_value = [mock_msg]
        r_qc = MagicMock()
        r_qc.scalars.return_value.all.return_value = []
        mock_session = AsyncMock(spec=AsyncSession)
        mock_session.execute = AsyncMock(side_effect=[r_msg, r_qc])
        inter = Interaction()
        inter.id = iid
        repo = self._make_repo(mock_session)
        with patch("app.infra.db.repositories.interaction.attributes.set_committed_value") as m_set:
            await repo._hydrate_export_relations([inter])
        assert m_set.call_count == 2
        keys = {c.args[1] for c in m_set.call_args_list}
        assert keys == {"messages", "quality_controls"}


# ==================== ExportDialogsFilterParams Schema Tests ====================


class TestExportDialogsFilterParams:
    def test_all_defaults_none(self) -> None:
        from app.schemas.export import ExportDialogsFilterParams

        params = ExportDialogsFilterParams()
        assert params.feedback_other is False
        assert params.project_id is None
        assert params.channel_id is None
        assert params.dialog_type is None
        assert params.start_date is None
        assert params.end_date is None
        assert params.phone_number is None
        assert params.status is None
        assert params.source is None
        assert params.result_call is None
        assert params.is_autoban is None
        assert params.is_autocensor is None
        assert params.language is None
        assert params.dialog_length is None
        assert params.duration_min is None
        assert params.duration_max is None
        assert params.is_rag is None
        assert params.is_transfered_to_operator is None
        assert params.message_content_search is None

    def test_valid_values_accepted(self) -> None:
        from app.schemas.export import ExportDialogsFilterParams

        pid = uuid4()
        params = ExportDialogsFilterParams(
            project_id=pid,
            dialog_type=DialogType.LLM,
            source=SourceType.ROBOT,
            language=LanguageType.UZ,
            dialog_length=10,
            is_rag=True,
        )
        assert params.project_id == pid
        assert params.dialog_type == DialogType.LLM

    def test_invalid_language_rejected(self) -> None:
        from pydantic import ValidationError

        from app.schemas.export import ExportDialogsFilterParams

        with pytest.raises(ValidationError):
            ExportDialogsFilterParams(language="INVALID")  # type: ignore[arg-type]

    def test_negative_dialog_length_rejected(self) -> None:
        from pydantic import ValidationError

        from app.schemas.export import ExportDialogsFilterParams

        with pytest.raises(ValidationError):
            ExportDialogsFilterParams(dialog_length=-1)

    def test_negative_duration_min_rejected(self) -> None:
        from pydantic import ValidationError

        from app.schemas.export import ExportDialogsFilterParams

        with pytest.raises(ValidationError):
            ExportDialogsFilterParams(duration_min=-1)

    def test_phone_number_too_long_rejected(self) -> None:
        from pydantic import ValidationError

        from app.schemas.export import ExportDialogsFilterParams

        with pytest.raises(ValidationError):
            ExportDialogsFilterParams(phone_number="x" * 51)

    def test_new_filter_fields_default_to_none(self) -> None:
        from app.schemas.export import ExportDialogsFilterParams

        params = ExportDialogsFilterParams()
        assert params.channel_name is None
        assert params.tools_used is None
        assert params.feedback is None
        assert params.feedback_other is False

    def test_new_filter_fields_accept_valid_values(self) -> None:
        from app.schemas.export import ExportDialogsFilterParams

        params = ExportDialogsFilterParams(
            channel_name=["support", "sales"],
            tools_used=["rag_tool"],
            feedback=["positive"],
        )
        assert params.channel_name == ["support", "sales"]
        assert params.tools_used == ["rag_tool"]
        assert params.feedback == ["positive"]


# ==================== New Filter API Endpoint Tests ====================


@pytest.mark.asyncio
async def test_export_dialogs_forwards_channel_name_filter(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that export endpoint forwards channel_name filter to service."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.export_dialogs_xlsx = AsyncMock(side_effect=lambda **_kw: _minimal_xlsx_spooled())
        mp.setattr("app.api.export.ExportService", lambda db: mock_service)

        response = await test_client.get("/interactions/export/dialogs?channel_name=support&channel_name=sales")

        assert response.status_code == 200
        kw = mock_service.export_dialogs_xlsx.call_args.kwargs
        assert kw["channel_name"] == ["support", "sales"]


@pytest.mark.asyncio
async def test_export_dialogs_forwards_tools_used_filter(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that export endpoint forwards tools_used filter to service."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.export_dialogs_xlsx = AsyncMock(side_effect=lambda **_kw: _minimal_xlsx_spooled())
        mp.setattr("app.api.export.ExportService", lambda db: mock_service)

        response = await test_client.get("/interactions/export/dialogs?tools_used=rag_tool&tools_used=search")

        assert response.status_code == 200
        kw = mock_service.export_dialogs_xlsx.call_args.kwargs
        assert kw["tools_used"] == ["rag_tool", "search"]


@pytest.mark.asyncio
async def test_export_dialogs_forwards_feedback_filter(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that export endpoint forwards feedback filter to service."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.export_dialogs_xlsx = AsyncMock(side_effect=lambda **_kw: _minimal_xlsx_spooled())
        mp.setattr("app.api.export.ExportService", lambda db: mock_service)

        response = await test_client.get("/interactions/export/dialogs?feedback=positive&feedback=negative")

        assert response.status_code == 200
        kw = mock_service.export_dialogs_xlsx.call_args.kwargs
        assert kw["feedback"] == ["positive", "negative"]


@pytest.mark.asyncio
async def test_export_dialogs_new_filters_default_to_none(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that new filters default to None when not provided."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.export_dialogs_xlsx = AsyncMock(side_effect=lambda **_kw: _minimal_xlsx_spooled())
        mp.setattr("app.api.export.ExportService", lambda db: mock_service)

        response = await test_client.get("/interactions/export/dialogs")

        assert response.status_code == 200
        kw = mock_service.export_dialogs_xlsx.call_args.kwargs
        assert kw["channel_name"] is None
        assert kw["tools_used"] is None
        assert kw["feedback"] is None
        assert kw["feedback_other"] is False
        assert kw["duration_min"] is None
        assert kw["duration_max"] is None


@pytest.mark.asyncio
async def test_export_dialogs_forwards_feedback_other(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Export forwards feedback_other to match list semantics."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.export_dialogs_xlsx = AsyncMock(side_effect=lambda **_kw: _minimal_xlsx_spooled())
        mp.setattr("app.api.export.ExportService", lambda db: mock_service)

        response = await test_client.get("/interactions/export/dialogs?feedback_other=true&feedback=normal.1")

        assert response.status_code == 200
        kw = mock_service.export_dialogs_xlsx.call_args.kwargs
        assert kw["feedback_other"] is True
        assert kw["feedback"] == ["normal.1"]


@pytest.mark.asyncio
async def test_export_service_forwards_new_filters_to_repo() -> None:
    """Test that ExportService forwards the new filter params to repository."""
    from app.services.export import ExportService

    mock_session = AsyncMock(spec=AsyncSession)
    service = ExportService(mock_session)

    mock_repo = MagicMock()
    mock_repo.get_for_export = MagicMock(side_effect=_make_export_get_for_export_mock())
    service._repo = mock_repo

    await service.export_dialogs_xlsx(
        channel_name=["support"],
        tools_used=["rag_tool"],
        feedback=["positive"],
        feedback_other=True,
    )

    call_kwargs = mock_repo.get_for_export.call_args.kwargs
    assert call_kwargs["channel_name"] == ["support"]
    assert call_kwargs["tools_used"] == ["rag_tool"]
    assert call_kwargs["feedback"] == ["positive"]
    assert call_kwargs["feedback_other"] is True


@pytest.mark.asyncio
async def test_export_dialogs_all_filters_including_new_ones(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that ALL filter params including new ones are forwarded to service."""
    project_id = uuid4()
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.export_dialogs_xlsx = AsyncMock(side_effect=lambda **_kw: _minimal_xlsx_spooled())
        mp.setattr("app.api.export.ExportService", lambda db: mock_service)

        response = await test_client.get(
            "/interactions/export/dialogs"
            f"?project_id={project_id}"
            "&status=completed"
            "&channel_name=support"
            "&tools_used=rag_tool"
            "&feedback=positive"
        )

        assert response.status_code == 200
        kw = mock_service.export_dialogs_xlsx.call_args.kwargs
        assert kw["project_id"] == project_id
        assert kw["status"] == "completed"
        assert kw["channel_name"] == ["support"]
        assert kw["tools_used"] == ["rag_tool"]
        assert kw["feedback"] == ["positive"]


# ==================== type filter on export Tests ====================


@pytest.mark.asyncio
async def test_export_dialogs_with_type_voice(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that export endpoint accepts type=VOICE and forwards to service."""
    from app.infra.db.models.enums import EntityType

    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.export_dialogs_xlsx = AsyncMock(side_effect=lambda **_kw: _minimal_xlsx_spooled())
        mp.setattr("app.api.export.ExportService", lambda db: mock_service)

        response = await test_client.get("/interactions/export/dialogs?type=VOICE")

        assert response.status_code == 200
        kw = mock_service.export_dialogs_xlsx.call_args.kwargs
        assert kw["type"] == EntityType.VOICE


@pytest.mark.asyncio
async def test_export_dialogs_with_type_chat(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that export endpoint accepts type=CHAT and forwards to service."""
    from app.infra.db.models.enums import EntityType

    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.export_dialogs_xlsx = AsyncMock(side_effect=lambda **_kw: _minimal_xlsx_spooled())
        mp.setattr("app.api.export.ExportService", lambda db: mock_service)

        response = await test_client.get("/interactions/export/dialogs?type=CHAT")

        assert response.status_code == 200
        kw = mock_service.export_dialogs_xlsx.call_args.kwargs
        assert kw["type"] == EntityType.CHAT


@pytest.mark.asyncio
async def test_export_dialogs_type_defaults_to_none(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that type defaults to None when not provided on export."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.export_dialogs_xlsx = AsyncMock(side_effect=lambda **_kw: _minimal_xlsx_spooled())
        mp.setattr("app.api.export.ExportService", lambda db: mock_service)

        response = await test_client.get("/interactions/export/dialogs")

        assert response.status_code == 200
        kw = mock_service.export_dialogs_xlsx.call_args.kwargs
        assert kw["type"] is None


@pytest.mark.asyncio
async def test_export_dialogs_invalid_type_returns_400(
    test_client: AsyncClient,
    mock_db_session: MagicMock,
) -> None:
    """Test that export endpoint returns 400 for invalid type enum."""
    with pytest.MonkeyPatch.context() as mp:
        mock_service = AsyncMock()
        mock_service.export_dialogs_xlsx = AsyncMock(side_effect=lambda **_kw: _minimal_xlsx_spooled())
        mp.setattr("app.api.export.ExportService", lambda db: mock_service)

        response = await test_client.get("/interactions/export/dialogs?type=INVALID")

        assert response.status_code == 400


@pytest.mark.asyncio
async def test_export_service_forwards_type_to_repo() -> None:
    """Test that ExportService forwards the type param to repository."""
    from app.infra.db.models.enums import EntityType
    from app.services.export import ExportService

    mock_session = AsyncMock(spec=AsyncSession)
    service = ExportService(mock_session)

    mock_repo = MagicMock()
    mock_repo.get_for_export = MagicMock(side_effect=_make_export_get_for_export_mock())
    service._repo = mock_repo

    await service.export_dialogs_xlsx(type=EntityType.VOICE)

    call_kwargs = mock_repo.get_for_export.call_args.kwargs
    assert call_kwargs["type"] == EntityType.VOICE
