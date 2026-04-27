"""Tests for feedback code / feedback_other filter SQL (task 071)."""

from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db.repositories.interaction import InteractionRepository


def _make_get_for_export_mock_stream_session() -> AsyncMock:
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


def _extract_sql_from_get_for_export_stream(mock_session: AsyncMock) -> str:
    query = mock_session.stream.call_args[0][0]
    return str(query.compile(compile_kwargs={"literal_binds": True}))


class TestInteractionRepositoryFeedbackFiltersSql:
    @staticmethod
    def _make_repo(mock_session: AsyncMock) -> InteractionRepository:
        return InteractionRepository(mock_session)

    @staticmethod
    def _setup_mock_session() -> AsyncMock:
        mock_session = AsyncMock(spec=AsyncSession)
        mock_result = MagicMock()
        mock_unique = MagicMock()
        mock_unique.scalars.return_value.all.return_value = []
        mock_result.unique.return_value = mock_unique
        mock_session.execute.return_value = mock_result
        return mock_session

    @staticmethod
    def _extract_sql(mock_session: AsyncMock) -> str:
        query = mock_session.execute.call_args[0][0]
        return str(query.compile(compile_kwargs={"literal_binds": True}))

    @pytest.mark.asyncio
    async def test_get_for_export_feedback_codes_reference_feedback_options(self) -> None:
        """Feedback filter by code joins or subqueries feedback_options for ru/uz."""
        mock_session = _make_get_for_export_mock_stream_session()
        repo = self._make_repo(mock_session)

        async for _ in repo.get_for_export(feedback=["normal.1"]):
            pass

        sql = _extract_sql_from_get_for_export_stream(mock_session)
        assert "feedback_options" in sql.lower()

    @pytest.mark.asyncio
    async def test_get_for_export_feedback_other_reference_feedback_options(self) -> None:
        """feedback_other uses predefined ru/uz from feedback_options."""
        mock_session = _make_get_for_export_mock_stream_session()
        repo = self._make_repo(mock_session)

        async for _ in repo.get_for_export(feedback_other=True):
            pass

        sql = _extract_sql_from_get_for_export_stream(mock_session)
        assert "feedback_options" in sql.lower()

    @staticmethod
    def _setup_mock_session_for_list() -> AsyncMock:
        mock_session = AsyncMock(spec=AsyncSession)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_session.execute.return_value = mock_result
        return mock_session

    @pytest.mark.asyncio
    async def test_get_list_feedback_matches_export_where_clause_shape(self) -> None:
        """list and export both apply feedback_options-based filters (parity of predicates)."""
        mock_session = self._setup_mock_session_for_list()
        repo = self._make_repo(mock_session)

        await repo.get_list(
            feedback=["normal.2", "voice.1"],
            feedback_other=True,
            limit=10,
        )
        sql_list = self._extract_sql(mock_session)

        mock_session2 = _make_get_for_export_mock_stream_session()
        repo2 = self._make_repo(mock_session2)
        async for _ in repo2.get_for_export(feedback=["normal.2", "voice.1"], feedback_other=True):
            pass
        sql_export = _extract_sql_from_get_for_export_stream(mock_session2)

        for fragment in ("feedback_options", "normal.2", "voice.1"):
            assert fragment in sql_list.lower()
            assert fragment in sql_export.lower()
