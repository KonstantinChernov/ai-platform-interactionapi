"""Tests for Dashboard Statistics API endpoints and service logic."""

from collections.abc import AsyncGenerator
from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db_session
from app.infra.db.models.enums import SourceType
from app.main import app
from app.schemas.dashboard import (
    CampaignStatisticsResponse,
    CampaignStatItem,
    CampaignStatsFilters,
    CampaignStatsTotals,
    DateRangeResponse,
    FunnelDailyCampaignStats,
    FunnelDailyStatsByDate,
    FunnelStatisticsResponse,
    FunnelStatItem,
    FunnelTotals,
    ResultDistributionBlock,
    ResultDistributionItem,
    ResultDistributionTotals,
    ResultStatEntry,
    ResultStatisticsResponse,
    ResultStatsFilters,
)
from app.services.dashboard import (
    FUNNEL_DAILY_COMPILATION_CAMPAIGN_NAME,
    DashboardService,
    _safe_pct,
)

# ==================== Fixtures ====================


@pytest.fixture
def mock_db_session() -> MagicMock:
    return MagicMock(spec=AsyncSession)


@pytest.fixture
async def test_client(mock_db_session: MagicMock) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_db_session() -> AsyncGenerator[AsyncSession, None]:
        yield mock_db_session

    app.dependency_overrides[get_db_session] = override_get_db_session
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac
    app.dependency_overrides.clear()


PROJECT_ID = uuid4()
BASE_URL_CAMPAIGN = "/interactions/dashboard/campaign-statistics"
BASE_URL_FUNNEL = "/interactions/dashboard/funnel-statistics"
BASE_URL_RESULT = "/interactions/dashboard/result-statistics"


def _make_campaign_response(**overrides: Any) -> CampaignStatisticsResponse:
    defaults: dict[str, Any] = {
        "campaigns": [],
        "totals": CampaignStatsTotals(
            total_interactions=0,
            long_interactions=0,
            long_interactions_percentage=0.0,
        ),
        "date_range": DateRangeResponse(
            start_date=datetime(2026, 3, 19, 0, 0, 0),
            end_date=datetime(2026, 3, 19, 23, 59, 59),
        ),
        "filters": CampaignStatsFilters(channel_name=None, source=None),
    }
    defaults.update(overrides)
    return CampaignStatisticsResponse(**defaults)


def _make_funnel_response(**overrides: Any) -> FunnelStatisticsResponse:
    defaults: dict[str, Any] = {
        "summary": [],
        "daily": [],
        "total": FunnelTotals(
            like=0,
            dislike=0,
            rated_calls_count=0,
            like_rate_percent=0.0,
            start_interactions_count=0,
            transfered_to_operator_count=0,
            transfered_to_operator_rate_percent=0.0,
        ),
    }
    defaults.update(overrides)
    return FunnelStatisticsResponse(**defaults)


def _make_result_response(**overrides: Any) -> ResultStatisticsResponse:
    empty_block = ResultDistributionBlock(
        data=[],
        totals=ResultDistributionTotals(
            total_interactions=0,
            with_conversation=0,
            with_conversation_percentage=0.0,
            without_conversation=0,
            without_conversation_percentage=0.0,
        ),
    )
    defaults: dict[str, Any] = {
        "all_interactions": empty_block,
        "long_interactions": empty_block,
        "date_range": DateRangeResponse(
            start_date=datetime(2026, 3, 19, 0, 0, 0),
            end_date=datetime(2026, 3, 19, 23, 59, 59),
        ),
        "filters": ResultStatsFilters(result_call=None, channel_name=None, source=None),
    }
    defaults.update(overrides)
    return ResultStatisticsResponse(**defaults)


# ==================== Unit Tests: _safe_pct ====================


class TestSafePct:
    def test_normal_percentage(self) -> None:
        assert _safe_pct(3, 10) == 30.0

    def test_zero_denominator(self) -> None:
        assert _safe_pct(5, 0) == 0.0

    def test_zero_numerator(self) -> None:
        assert _safe_pct(0, 10) == 0.0

    def test_full_percentage(self) -> None:
        assert _safe_pct(10, 10) == 100.0

    def test_rounding(self) -> None:
        assert _safe_pct(1, 3) == 33.33


# ==================== Service Tests: Campaign Statistics ====================


class TestDashboardServiceCampaignStats:
    @pytest.mark.asyncio
    async def test_pivot_campaign_rows_basic(self) -> None:
        rows = [
            SimpleNamespace(campaign_name="camp_a", result_call_norm="link provided", total=7, long_count=2),
            SimpleNamespace(campaign_name="camp_a", result_call_norm="no_result", total=3, long_count=0),
            SimpleNamespace(campaign_name="camp_b", result_call_norm="phone provided", total=5, long_count=1),
        ]

        items = DashboardService._pivot_campaign_rows(rows)

        assert len(items) == 2
        assert items[0].campaign_name == "camp_a"
        assert items[0].total_interactions == 10
        assert items[0].long_interactions == 2
        assert items[0].long_interactions_percentage == 20.0
        assert items[0].result_stats["link provided"].count == 7
        assert items[0].result_stats["link provided"].percentage == 70.0
        assert items[0].result_stats["no_result"].count == 3
        assert items[0].result_stats["no_result"].percentage == 30.0

        assert items[1].campaign_name == "camp_b"
        assert items[1].total_interactions == 5
        assert items[1].long_interactions == 1
        assert items[1].result_stats["phone provided"].count == 5

    @pytest.mark.asyncio
    async def test_pivot_campaign_rows_empty(self) -> None:
        items = DashboardService._pivot_campaign_rows([])
        assert items == []

    @pytest.mark.asyncio
    async def test_get_campaign_statistics_totals(self) -> None:
        mock_session = MagicMock(spec=AsyncSession)
        service = DashboardService(mock_session)

        rows = [
            SimpleNamespace(campaign_name="c1", result_call_norm="link provided", total=4, long_count=1),
            SimpleNamespace(campaign_name="c2", result_call_norm="no_result", total=6, long_count=3),
        ]

        with patch.object(service._repo, "get_campaign_statistics_rows", new_callable=AsyncMock, return_value=rows):
            result = await service.get_campaign_statistics(
                project_id=PROJECT_ID,
                start_date=datetime(2026, 1, 1, 0, 0, 0),
                end_date=datetime(2026, 1, 31, 23, 59, 59),
            )

        assert result.totals.total_interactions == 10
        assert result.totals.long_interactions == 4
        assert result.totals.long_interactions_percentage == 40.0
        assert len(result.campaigns) == 2
        assert result.date_range.start_date == datetime(2026, 1, 1, 0, 0, 0)
        assert result.date_range.end_date == datetime(2026, 1, 31, 23, 59, 59)
        assert result.filters.channel_name is None

    @pytest.mark.asyncio
    async def test_get_campaign_statistics_with_channel_filter(self) -> None:
        mock_session = MagicMock(spec=AsyncSession)
        service = DashboardService(mock_session)

        with patch.object(
            service._repo,
            "get_campaign_statistics_rows",
            new_callable=AsyncMock,
            return_value=[],
        ) as mock_repo:
            result = await service.get_campaign_statistics(
                project_id=PROJECT_ID,
                start_date=datetime(2026, 1, 1, 0, 0, 0),
                end_date=datetime(2026, 1, 31, 23, 59, 59),
                channel_name=["camp_x"],
                source=SourceType.ROBOT,
            )

        mock_repo.assert_called_once()
        call_kwargs = mock_repo.call_args.kwargs
        assert call_kwargs["channel_name"] == ["camp_x"]
        assert call_kwargs["source"] == SourceType.ROBOT
        assert result.filters.channel_name == ["camp_x"]
        assert result.filters.source == SourceType.ROBOT

    @pytest.mark.asyncio
    async def test_get_campaign_statistics_forwards_all_filters(self) -> None:
        mock_session = MagicMock(spec=AsyncSession)
        service = DashboardService(mock_session)
        channel_id = uuid4()

        with patch.object(
            service._repo,
            "get_campaign_statistics_rows",
            new_callable=AsyncMock,
            return_value=[],
        ) as mock_repo:
            await service.get_campaign_statistics(
                project_id=PROJECT_ID,
                start_date=datetime(2026, 1, 1, 0, 0, 0),
                end_date=datetime(2026, 1, 31, 23, 59, 59),
                source=SourceType.ROBOT,
                channel_id=channel_id,
                status="completed",
                language="RU",
                is_empty=False,
            )

        call_kwargs = mock_repo.call_args.kwargs
        assert call_kwargs["project_id"] == PROJECT_ID
        assert call_kwargs["source"] == SourceType.ROBOT
        assert call_kwargs["channel_id"] == channel_id
        assert call_kwargs["status"] == "completed"
        assert call_kwargs["language"] == "RU"


# ==================== Service Tests: Funnel Statistics ====================


class TestDashboardServiceFunnelStats:
    @pytest.mark.asyncio
    async def test_build_funnel_item(self) -> None:
        row = SimpleNamespace(
            campaign_name="web_cpc",
            start_count=10,
            active_count=8,
            link_count=7,
            phone_count=2,
            transfered_to_operator_count=3,
            like_count=4,
            dislike_count=1,
        )
        item = DashboardService._build_funnel_item(row)

        assert item.campaign_name == "web_cpc"
        assert item.start_interactions_count == 10
        assert item.active_interactions_count == 8
        assert item.active_rate_percent == 80.0
        assert item.link_provided_count == 7
        assert item.phone_provided_count == 2
        assert item.transfered_to_operator_count == 3
        assert item.transfered_to_operator_rate_percent == 30.0
        assert item.like == 4
        assert item.dislike == 1
        assert item.cr_ppot_percent == 20.0

    @pytest.mark.asyncio
    async def test_build_funnel_item_zero_start(self) -> None:
        row = SimpleNamespace(
            campaign_name="empty",
            start_count=0,
            active_count=0,
            link_count=0,
            phone_count=0,
            transfered_to_operator_count=0,
            like_count=0,
            dislike_count=0,
        )
        item = DashboardService._build_funnel_item(row)
        assert item.active_rate_percent == 0.0
        assert item.cr_ppot_percent == 0.0
        assert item.transfered_to_operator_rate_percent == 0.0

    @pytest.mark.asyncio
    async def test_build_funnel_daily_item(self) -> None:
        row = SimpleNamespace(
            day=date(2026, 3, 19),
            campaign_name="sms",
            start_count=5,
            active_count=3,
            link_count=1,
            phone_count=0,
            transfered_to_operator_count=1,
            like_count=2,
            dislike_count=1,
        )
        item = DashboardService._build_funnel_daily_item(row)
        assert item.date == date(2026, 3, 19)
        assert item.campaign_name == "sms"
        assert item.transfered_to_operator_count == 1
        assert item.transfered_to_operator_rate_percent == 20.0
        assert item.like == 2
        assert item.dislike == 1
        assert item.active_rate_percent == 60.0
        assert item.cr_ppot_percent == 0.0

    @pytest.mark.asyncio
    async def test_get_funnel_statistics_defaults_to_last_two_months(self) -> None:
        mock_session = MagicMock(spec=AsyncSession)
        service = DashboardService(mock_session)
        today = datetime.now(UTC).date()
        expected_start = today - timedelta(days=60)

        with (
            patch.object(
                service._repo, "get_funnel_summary_rows", new_callable=AsyncMock, return_value=[]
            ) as mock_summary,
            patch.object(service._repo, "get_funnel_daily_rows", new_callable=AsyncMock, return_value=[]) as mock_daily,
        ):
            result = await service.get_funnel_statistics(project_id=PROJECT_ID)

        assert result.summary == []
        assert result.daily == []
        for mock_fn in (mock_summary, mock_daily):
            call_kwargs = mock_fn.call_args.kwargs
            assert call_kwargs["start_date"] == expected_start
            assert call_kwargs["end_date"] == today

    @pytest.mark.asyncio
    async def test_get_funnel_statistics_forwards_all_filters(self) -> None:
        mock_session = MagicMock(spec=AsyncSession)
        service = DashboardService(mock_session)

        with (
            patch.object(
                service._repo, "get_funnel_summary_rows", new_callable=AsyncMock, return_value=[]
            ) as mock_summary,
            patch.object(service._repo, "get_funnel_daily_rows", new_callable=AsyncMock, return_value=[]) as mock_daily,
        ):
            await service.get_funnel_statistics(
                project_id=PROJECT_ID,
                start_date=datetime(2026, 1, 1, 0, 0, 0),
                end_date=datetime(2026, 1, 31, 23, 59, 59),
                source=SourceType.ROBOT,
                channel_name=["web"],
                status="completed",
            )

        for mock_fn in (mock_summary, mock_daily):
            call_kwargs = mock_fn.call_args.kwargs
            assert call_kwargs["project_id"] == PROJECT_ID
            assert call_kwargs["source"] == SourceType.ROBOT
            assert call_kwargs["channel_name"] == ["web"]
            assert call_kwargs["status"] == "completed"

    @pytest.mark.asyncio
    async def test_get_funnel_statistics_total_from_summary(self) -> None:
        mock_session = MagicMock(spec=AsyncSession)
        service = DashboardService(mock_session)

        summary_rows = [
            SimpleNamespace(
                campaign_name="c1",
                start_count=2,
                active_count=1,
                link_count=1,
                phone_count=0,
                transfered_to_operator_count=1,
                like_count=3,
                dislike_count=1,
                rated_calls_count=2,
            ),
            SimpleNamespace(
                campaign_name="c2",
                start_count=2,
                active_count=2,
                link_count=1,
                phone_count=1,
                transfered_to_operator_count=2,
                like_count=4,
                dislike_count=2,
                rated_calls_count=3,
            ),
        ]

        with (
            patch.object(service._repo, "get_funnel_summary_rows", new_callable=AsyncMock, return_value=summary_rows),
            patch.object(service._repo, "get_funnel_daily_rows", new_callable=AsyncMock, return_value=[]),
        ):
            result = await service.get_funnel_statistics(project_id=PROJECT_ID)

        assert result.total.like == 7
        assert result.total.dislike == 3
        assert result.total.rated_calls_count == 5
        assert result.total.like_rate_percent == 70.0
        assert result.total.start_interactions_count == 4
        assert result.total.transfered_to_operator_count == 3
        assert result.total.transfered_to_operator_rate_percent == 75.0

    @pytest.mark.asyncio
    async def test_get_funnel_statistics_daily_includes_compilation_per_day(self) -> None:
        mock_session = MagicMock(spec=AsyncSession)
        service = DashboardService(mock_session)
        d = date(2026, 3, 19)
        daily_rows = [
            SimpleNamespace(
                day=d,
                campaign_name="alpha",
                start_count=10,
                active_count=4,
                link_count=2,
                phone_count=1,
                transfered_to_operator_count=1,
                like_count=1,
                dislike_count=1,
            ),
            SimpleNamespace(
                day=d,
                campaign_name="beta",
                start_count=20,
                active_count=10,
                link_count=5,
                phone_count=4,
                transfered_to_operator_count=2,
                like_count=3,
                dislike_count=1,
            ),
        ]

        with (
            patch.object(service._repo, "get_funnel_summary_rows", new_callable=AsyncMock, return_value=[]),
            patch.object(service._repo, "get_funnel_daily_rows", new_callable=AsyncMock, return_value=daily_rows),
        ):
            result = await service.get_funnel_statistics(project_id=PROJECT_ID)

        assert len(result.daily) == 1
        assert result.daily[0].date == d
        assert set(result.daily[0].campaigns.keys()) == {"alpha", "beta", FUNNEL_DAILY_COMPILATION_CAMPAIGN_NAME}
        comp = result.daily[0].campaigns[FUNNEL_DAILY_COMPILATION_CAMPAIGN_NAME]
        assert comp.start_interactions_count == 30
        assert comp.active_interactions_count == 14
        assert comp.active_rate_percent == _safe_pct(14, 30)
        assert comp.link_provided_count == 7
        assert comp.phone_provided_count == 5
        assert comp.transfered_to_operator_count == 3
        assert comp.transfered_to_operator_rate_percent == _safe_pct(3, 30)
        assert comp.like == 4
        assert comp.dislike == 2
        assert comp.cr_ppot_percent == _safe_pct(5, 30)

    @pytest.mark.asyncio
    async def test_get_funnel_statistics_daily_compilation_multiple_dates(self) -> None:
        mock_session = MagicMock(spec=AsyncSession)
        service = DashboardService(mock_session)
        d1 = date(2026, 3, 18)
        d2 = date(2026, 3, 19)
        daily_rows = [
            SimpleNamespace(
                day=d2,
                campaign_name="z",
                start_count=5,
                active_count=1,
                link_count=0,
                phone_count=0,
                transfered_to_operator_count=0,
                like_count=0,
                dislike_count=0,
            ),
            SimpleNamespace(
                day=d1,
                campaign_name="a",
                start_count=2,
                active_count=2,
                link_count=1,
                phone_count=0,
                transfered_to_operator_count=0,
                like_count=0,
                dislike_count=0,
            ),
        ]

        with (
            patch.object(service._repo, "get_funnel_summary_rows", new_callable=AsyncMock, return_value=[]),
            patch.object(service._repo, "get_funnel_daily_rows", new_callable=AsyncMock, return_value=daily_rows),
        ):
            result = await service.get_funnel_statistics(project_id=PROJECT_ID)

        assert [x.date for x in result.daily] == [d1, d2]
        assert set(result.daily[0].campaigns.keys()) == {"a", FUNNEL_DAILY_COMPILATION_CAMPAIGN_NAME}
        assert result.daily[0].campaigns[FUNNEL_DAILY_COMPILATION_CAMPAIGN_NAME].start_interactions_count == 2
        assert set(result.daily[1].campaigns.keys()) == {"z", FUNNEL_DAILY_COMPILATION_CAMPAIGN_NAME}
        assert result.daily[1].campaigns[FUNNEL_DAILY_COMPILATION_CAMPAIGN_NAME].start_interactions_count == 5

    @pytest.mark.asyncio
    async def test_daily_with_compilation_empty(self) -> None:
        assert DashboardService._daily_with_compilation([]) == []


# ==================== Service Tests: Result Statistics ====================


class TestDashboardServiceResultStats:
    @pytest.mark.asyncio
    async def test_build_result_block_basic(self) -> None:
        rows = [
            SimpleNamespace(result_call_norm="link provided", total=27, with_conv=27, without_conv=0),
            SimpleNamespace(result_call_norm="no_result", total=8, with_conv=5, without_conv=3),
        ]
        block = DashboardService._build_result_block(rows)

        assert block.totals.total_interactions == 35
        assert block.totals.with_conversation == 32
        assert block.totals.without_conversation == 3
        assert len(block.data) == 2
        assert block.data[0].result_call == "link provided"
        assert block.data[0].percentage == _safe_pct(27, 35)
        assert block.data[0].with_conversation_percentage == 100.0
        assert block.data[0].without_conversation_percentage == 0.0

    @pytest.mark.asyncio
    async def test_build_result_block_empty(self) -> None:
        block = DashboardService._build_result_block([])
        assert block.totals.total_interactions == 0
        assert block.totals.with_conversation_percentage == 0.0
        assert block.data == []

    @pytest.mark.asyncio
    async def test_get_result_statistics_calls_repo_twice(self) -> None:
        mock_session = MagicMock(spec=AsyncSession)
        service = DashboardService(mock_session)

        with patch.object(
            service._repo,
            "get_result_distribution_rows",
            new_callable=AsyncMock,
            return_value=[],
        ) as mock_repo:
            result = await service.get_result_statistics(
                project_id=PROJECT_ID,
                start_date=datetime(2026, 1, 1, 0, 0, 0),
                end_date=datetime(2026, 1, 31, 23, 59, 59),
            )

        assert mock_repo.call_count == 2
        first_call = mock_repo.call_args_list[0].kwargs
        second_call = mock_repo.call_args_list[1].kwargs
        assert "long_call_threshold" not in first_call or first_call.get("long_call_threshold") is None
        assert second_call["long_call_threshold"] == 120

        assert result.all_interactions.totals.total_interactions == 0
        assert result.long_interactions.totals.total_interactions == 0

    @pytest.mark.asyncio
    async def test_get_result_statistics_filters_passed(self) -> None:
        mock_session = MagicMock(spec=AsyncSession)
        service = DashboardService(mock_session)

        with patch.object(
            service._repo,
            "get_result_distribution_rows",
            new_callable=AsyncMock,
            return_value=[],
        ) as mock_repo:
            result = await service.get_result_statistics(
                project_id=PROJECT_ID,
                result_call=["no_result"],
                channel_name=["camp_x"],
                source=SourceType.OPERATOR,
                long_call_threshold=60,
            )

        for call in mock_repo.call_args_list:
            kwargs = call.kwargs
            assert kwargs["result_call"] == ["no_result"]
            assert kwargs["channel_name"] == ["camp_x"]
            assert kwargs["source"] == SourceType.OPERATOR

        assert result.filters.result_call == ["no_result"]
        assert result.filters.channel_name == ["camp_x"]
        assert result.filters.source == SourceType.OPERATOR


# ==================== API-Level Tests: Campaign Statistics ====================


class TestCampaignStatisticsEndpoint:
    @pytest.mark.asyncio
    async def test_returns_200(self, test_client: AsyncClient) -> None:
        with pytest.MonkeyPatch.context() as mp:
            mock_service = AsyncMock()
            mock_service.get_campaign_statistics.return_value = _make_campaign_response()
            mp.setattr("app.api.dashboard.DashboardService", lambda db: mock_service)

            response = await test_client.get(f"{BASE_URL_CAMPAIGN}?project_id={PROJECT_ID}")
            assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_missing_project_id_returns_400(self, test_client: AsyncClient) -> None:
        response = await test_client.get(BASE_URL_CAMPAIGN)
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_invalid_project_id_returns_400(self, test_client: AsyncClient) -> None:
        response = await test_client.get(f"{BASE_URL_CAMPAIGN}?project_id=not-a-uuid")
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_response_structure(self, test_client: AsyncClient) -> None:
        with pytest.MonkeyPatch.context() as mp:
            resp_data = _make_campaign_response(
                campaigns=[
                    CampaignStatItem(
                        campaign_name="test_camp",
                        total_interactions=10,
                        long_interactions=2,
                        long_interactions_percentage=20.0,
                        result_stats={
                            "link provided": ResultStatEntry(count=7, percentage=70.0),
                            "no_result": ResultStatEntry(count=3, percentage=30.0),
                        },
                    )
                ],
                totals=CampaignStatsTotals(
                    total_interactions=10,
                    long_interactions=2,
                    long_interactions_percentage=20.0,
                ),
            )
            mock_service = AsyncMock()
            mock_service.get_campaign_statistics.return_value = resp_data
            mp.setattr("app.api.dashboard.DashboardService", lambda db: mock_service)

            response = await test_client.get(f"{BASE_URL_CAMPAIGN}?project_id={PROJECT_ID}")
            data = response.json()

            assert "campaigns" in data
            assert "totals" in data
            assert "date_range" in data
            assert "filters" in data
            assert data["campaigns"][0]["campaign_name"] == "test_camp"
            assert data["campaigns"][0]["result_stats"]["link provided"]["count"] == 7

    @pytest.mark.asyncio
    async def test_source_filter_enum_validation(self, test_client: AsyncClient) -> None:
        response = await test_client.get(f"{BASE_URL_CAMPAIGN}?project_id={PROJECT_ID}&source=INVALID")
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_source_filter_valid(self, test_client: AsyncClient) -> None:
        with pytest.MonkeyPatch.context() as mp:
            mock_service = AsyncMock()
            mock_service.get_campaign_statistics.return_value = _make_campaign_response()
            mp.setattr("app.api.dashboard.DashboardService", lambda db: mock_service)

            response = await test_client.get(f"{BASE_URL_CAMPAIGN}?project_id={PROJECT_ID}&source=ROBOT")
            assert response.status_code == 200
            call_kwargs = mock_service.get_campaign_statistics.call_args.kwargs
            assert call_kwargs["source"] == SourceType.ROBOT

    @pytest.mark.asyncio
    async def test_channel_name_list(self, test_client: AsyncClient) -> None:
        with pytest.MonkeyPatch.context() as mp:
            mock_service = AsyncMock()
            mock_service.get_campaign_statistics.return_value = _make_campaign_response()
            mp.setattr("app.api.dashboard.DashboardService", lambda db: mock_service)

            response = await test_client.get(
                f"{BASE_URL_CAMPAIGN}?project_id={PROJECT_ID}&channel_name=a&channel_name=b"
            )
            assert response.status_code == 200
            call_kwargs = mock_service.get_campaign_statistics.call_args.kwargs
            assert call_kwargs["channel_name"] == ["a", "b"]

    @pytest.mark.asyncio
    async def test_long_call_threshold_forwarded(self, test_client: AsyncClient) -> None:
        with pytest.MonkeyPatch.context() as mp:
            mock_service = AsyncMock()
            mock_service.get_campaign_statistics.return_value = _make_campaign_response()
            mp.setattr("app.api.dashboard.DashboardService", lambda db: mock_service)

            response = await test_client.get(f"{BASE_URL_CAMPAIGN}?project_id={PROJECT_ID}&long_call_threshold=60")
            assert response.status_code == 200
            call_kwargs = mock_service.get_campaign_statistics.call_args.kwargs
            assert call_kwargs["long_call_threshold"] == 60

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("start_value", "end_value", "expected_start", "expected_end"),
        [
            (
                "2026-02-17T00:00:00+04:00",
                "2026-02-18T00:00:00+04:00",
                datetime.fromisoformat("2026-02-17T00:00:00+04:00"),
                datetime.fromisoformat("2026-02-18T00:00:00+04:00"),
            ),
            (
                "2026-02-17",
                "2026-02-18",
                datetime(2026, 2, 17, 0, 0, 0),
                datetime(2026, 2, 18, 0, 0, 0),
            ),
        ],
    )
    async def test_date_params_forwarded(
        self,
        test_client: AsyncClient,
        start_value: str,
        end_value: str,
        expected_start: datetime,
        expected_end: datetime,
    ) -> None:
        with pytest.MonkeyPatch.context() as mp:
            mock_service = AsyncMock()
            mock_service.get_campaign_statistics.return_value = _make_campaign_response()
            mp.setattr("app.api.dashboard.DashboardService", lambda db: mock_service)

            response = await test_client.get(
                BASE_URL_CAMPAIGN,
                params={
                    "project_id": str(PROJECT_ID),
                    "start_date": start_value,
                    "end_date": end_value,
                },
            )
            assert response.status_code == 200
            call_kwargs = mock_service.get_campaign_statistics.call_args.kwargs
            assert call_kwargs["start_date"] == expected_start
            assert call_kwargs["end_date"] == expected_end

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "param,value",
        [
            ("dialog_type", "INVALID"),
            ("language", "INVALID"),
            ("type", "INVALID"),
        ],
    )
    async def test_invalid_enum_values_return_400(self, test_client: AsyncClient, param: str, value: str) -> None:
        response = await test_client.get(f"{BASE_URL_CAMPAIGN}?project_id={PROJECT_ID}&{param}={value}")
        assert response.status_code == 400

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "param,value,expected_key,expected_value",
        [
            ("dialog_type", "LLM", "dialog_type", "LLM"),
            ("language", "RU", "language", "RU"),
            ("type", "VOICE", "type", "VOICE"),
            ("status", "completed", "status", "completed"),
            ("phone_number", "12345", "phone_number", "12345"),
            ("is_autoban", "true", "is_autoban", True),
            ("is_rag", "false", "is_rag", False),
            ("dialog_length", "5", "dialog_length", 5),
            ("dialog_length_min", "2", "dialog_length_min", 2),
            ("dialog_length_max", "10", "dialog_length_max", 10),
            ("duration_min", "30", "duration_min", 30),
            ("duration_max", "120", "duration_max", 120),
            ("is_transfered_to_operator", "true", "is_transfered_to_operator", True),
            ("aiph_scenario_path", "/test/path", "aiph_scenario_path", "/test/path"),
            ("hangup_reason", "User", "hangup_reason", "User"),
            ("rating", "good", "rating", "good"),
            ("is_empty", "true", "is_empty", True),
        ],
    )
    async def test_new_filter_params_forwarded(
        self,
        test_client: AsyncClient,
        param: str,
        value: str,
        expected_key: str,
        expected_value: Any,
    ) -> None:
        with pytest.MonkeyPatch.context() as mp:
            mock_service = AsyncMock()
            mock_service.get_campaign_statistics.return_value = _make_campaign_response()
            mp.setattr("app.api.dashboard.DashboardService", lambda db: mock_service)

            response = await test_client.get(f"{BASE_URL_CAMPAIGN}?project_id={PROJECT_ID}&{param}={value}")
            assert response.status_code == 200
            call_kwargs = mock_service.get_campaign_statistics.call_args.kwargs
            assert call_kwargs[expected_key] == expected_value

    @pytest.mark.asyncio
    async def test_channel_id_forwarded(self, test_client: AsyncClient) -> None:
        cid = uuid4()
        with pytest.MonkeyPatch.context() as mp:
            mock_service = AsyncMock()
            mock_service.get_campaign_statistics.return_value = _make_campaign_response()
            mp.setattr("app.api.dashboard.DashboardService", lambda db: mock_service)

            response = await test_client.get(f"{BASE_URL_CAMPAIGN}?project_id={PROJECT_ID}&channel_id={cid}")
            assert response.status_code == 200
            call_kwargs = mock_service.get_campaign_statistics.call_args.kwargs
            assert call_kwargs["channel_id"] == cid

    @pytest.mark.asyncio
    async def test_reviewer_id_forwarded(self, test_client: AsyncClient) -> None:
        rid = uuid4()
        with pytest.MonkeyPatch.context() as mp:
            mock_service = AsyncMock()
            mock_service.get_campaign_statistics.return_value = _make_campaign_response()
            mp.setattr("app.api.dashboard.DashboardService", lambda db: mock_service)

            response = await test_client.get(f"{BASE_URL_CAMPAIGN}?project_id={PROJECT_ID}&reviewer_id={rid}")
            assert response.status_code == 200
            call_kwargs = mock_service.get_campaign_statistics.call_args.kwargs
            assert call_kwargs["reviewer_id"] == rid

    @pytest.mark.asyncio
    async def test_list_filters_forwarded(self, test_client: AsyncClient) -> None:
        with pytest.MonkeyPatch.context() as mp:
            mock_service = AsyncMock()
            mock_service.get_campaign_statistics.return_value = _make_campaign_response()
            mp.setattr("app.api.dashboard.DashboardService", lambda db: mock_service)

            response = await test_client.get(
                f"{BASE_URL_CAMPAIGN}?project_id={PROJECT_ID}"
                "&tools_used=tool_a&tools_used=tool_b"
                "&feedback=good&feedback=bad"
                "&result_call=link+provided&result_call=no_result"
                "&tts_score=1&tts_score=3"
            )
            assert response.status_code == 200
            call_kwargs = mock_service.get_campaign_statistics.call_args.kwargs
            assert call_kwargs["tools_used"] == ["tool_a", "tool_b"]
            assert call_kwargs["feedback"] == ["good", "bad"]
            assert call_kwargs["feedback_other"] is False
            assert call_kwargs["result_call"] == ["link provided", "no_result"]
            assert call_kwargs["tts_score"] == [1, 3]


# ==================== API-Level Tests: Funnel Statistics ====================


class TestFunnelStatisticsEndpoint:
    @pytest.mark.asyncio
    async def test_returns_200(self, test_client: AsyncClient) -> None:
        with pytest.MonkeyPatch.context() as mp:
            mock_service = AsyncMock()
            mock_service.get_funnel_statistics.return_value = _make_funnel_response()
            mp.setattr("app.api.dashboard.DashboardService", lambda db: mock_service)

            response = await test_client.get(f"{BASE_URL_FUNNEL}?project_id={PROJECT_ID}")
            assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_missing_project_id_returns_400(self, test_client: AsyncClient) -> None:
        response = await test_client.get(BASE_URL_FUNNEL)
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_response_structure(self, test_client: AsyncClient) -> None:
        with pytest.MonkeyPatch.context() as mp:
            resp_data = _make_funnel_response(
                summary=[
                    FunnelStatItem(
                        campaign_name="web",
                        start_interactions_count=10,
                        active_interactions_count=8,
                        active_rate_percent=80.0,
                        link_provided_count=7,
                        phone_provided_count=2,
                        transfered_to_operator_count=2,
                        transfered_to_operator_rate_percent=20.0,
                        like=5,
                        dislike=1,
                        cr_ppot_percent=20.0,
                    )
                ],
                daily=[
                    FunnelDailyStatsByDate(
                        date=date(2026, 3, 19),
                        campaigns={
                            "web": FunnelDailyCampaignStats(
                                start_interactions_count=10,
                                active_interactions_count=8,
                                active_rate_percent=80.0,
                                link_provided_count=7,
                                phone_provided_count=2,
                                transfered_to_operator_count=1,
                                transfered_to_operator_rate_percent=10.0,
                                like=3,
                                dislike=0,
                                cr_ppot_percent=20.0,
                            )
                        },
                    )
                ],
                total=FunnelTotals(
                    like=5,
                    dislike=1,
                    rated_calls_count=4,
                    like_rate_percent=83.33,
                    start_interactions_count=10,
                    transfered_to_operator_count=2,
                    transfered_to_operator_rate_percent=20.0,
                ),
            )
            mock_service = AsyncMock()
            mock_service.get_funnel_statistics.return_value = resp_data
            mp.setattr("app.api.dashboard.DashboardService", lambda db: mock_service)

            response = await test_client.get(f"{BASE_URL_FUNNEL}?project_id={PROJECT_ID}")
            data = response.json()

            assert "summary" in data
            assert "daily" in data
            assert "total" in data
            assert data["summary"][0]["campaign_name"] == "web"
            assert data["summary"][0]["like"] == 5
            assert data["summary"][0]["dislike"] == 1
            assert data["summary"][0]["transfered_to_operator_count"] == 2
            assert data["summary"][0]["transfered_to_operator_rate_percent"] == 20.0
            assert data["daily"][0]["date"] == "2026-03-19"
            assert data["daily"][0]["campaigns"]["web"]["transfered_to_operator_count"] == 1
            assert data["total"]["rated_calls_count"] == 4
            assert data["total"]["like_rate_percent"] == 83.33
            assert data["total"]["start_interactions_count"] == 10
            assert data["total"]["transfered_to_operator_count"] == 2
            assert data["total"]["transfered_to_operator_rate_percent"] == 20.0

    @pytest.mark.asyncio
    async def test_source_filter_forwarded(self, test_client: AsyncClient) -> None:
        with pytest.MonkeyPatch.context() as mp:
            mock_service = AsyncMock()
            mock_service.get_funnel_statistics.return_value = _make_funnel_response()
            mp.setattr("app.api.dashboard.DashboardService", lambda db: mock_service)

            response = await test_client.get(f"{BASE_URL_FUNNEL}?project_id={PROJECT_ID}&source=OPERATOR")
            assert response.status_code == 200
            call_kwargs = mock_service.get_funnel_statistics.call_args.kwargs
            assert call_kwargs["source"] == SourceType.OPERATOR

    @pytest.mark.asyncio
    async def test_channel_name_forwarded(self, test_client: AsyncClient) -> None:
        with pytest.MonkeyPatch.context() as mp:
            mock_service = AsyncMock()
            mock_service.get_funnel_statistics.return_value = _make_funnel_response()
            mp.setattr("app.api.dashboard.DashboardService", lambda db: mock_service)

            response = await test_client.get(
                f"{BASE_URL_FUNNEL}?project_id={PROJECT_ID}&channel_name=web_cpc&channel_name=sms"
            )
            assert response.status_code == 200
            call_kwargs = mock_service.get_funnel_statistics.call_args.kwargs
            assert call_kwargs["channel_name"] == ["web_cpc", "sms"]

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("start_value", "end_value", "expected_start", "expected_end"),
        [
            (
                "2026-02-17T00:00:00+04:00",
                "2026-02-18T00:00:00+04:00",
                datetime.fromisoformat("2026-02-17T00:00:00+04:00"),
                datetime.fromisoformat("2026-02-18T00:00:00+04:00"),
            ),
            (
                "2026-02-17",
                "2026-02-18",
                datetime(2026, 2, 17, 0, 0, 0),
                datetime(2026, 2, 18, 0, 0, 0),
            ),
        ],
    )
    async def test_datetime_params_forwarded(
        self,
        test_client: AsyncClient,
        start_value: str,
        end_value: str,
        expected_start: datetime,
        expected_end: datetime,
    ) -> None:
        with pytest.MonkeyPatch.context() as mp:
            mock_service = AsyncMock()
            mock_service.get_funnel_statistics.return_value = _make_funnel_response()
            mp.setattr("app.api.dashboard.DashboardService", lambda db: mock_service)

            response = await test_client.get(
                BASE_URL_FUNNEL,
                params={
                    "project_id": str(PROJECT_ID),
                    "start_date": start_value,
                    "end_date": end_value,
                },
            )
            assert response.status_code == 200
            call_kwargs = mock_service.get_funnel_statistics.call_args.kwargs
            assert call_kwargs["start_date"] == expected_start
            assert call_kwargs["end_date"] == expected_end

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "param,value,expected_key,expected_value",
        [
            ("dialog_type", "LLM", "dialog_type", "LLM"),
            ("status", "completed", "status", "completed"),
            ("is_autoban", "true", "is_autoban", True),
            ("type", "CHAT", "type", "CHAT"),
            ("duration_min", "30", "duration_min", 30),
            ("duration_max", "120", "duration_max", 120),
            ("rating", "good", "rating", "good"),
        ],
    )
    async def test_new_filter_params_forwarded(
        self,
        test_client: AsyncClient,
        param: str,
        value: str,
        expected_key: str,
        expected_value: Any,
    ) -> None:
        with pytest.MonkeyPatch.context() as mp:
            mock_service = AsyncMock()
            mock_service.get_funnel_statistics.return_value = _make_funnel_response()
            mp.setattr("app.api.dashboard.DashboardService", lambda db: mock_service)

            response = await test_client.get(f"{BASE_URL_FUNNEL}?project_id={PROJECT_ID}&{param}={value}")
            assert response.status_code == 200
            call_kwargs = mock_service.get_funnel_statistics.call_args.kwargs
            assert call_kwargs[expected_key] == expected_value

    @pytest.mark.asyncio
    async def test_invalid_dialog_type_returns_400(self, test_client: AsyncClient) -> None:
        response = await test_client.get(f"{BASE_URL_FUNNEL}?project_id={PROJECT_ID}&dialog_type=INVALID")
        assert response.status_code == 400


# ==================== API-Level Tests: Result Statistics ====================


class TestResultStatisticsEndpoint:
    @pytest.mark.asyncio
    async def test_returns_200(self, test_client: AsyncClient) -> None:
        with pytest.MonkeyPatch.context() as mp:
            mock_service = AsyncMock()
            mock_service.get_result_statistics.return_value = _make_result_response()
            mp.setattr("app.api.dashboard.DashboardService", lambda db: mock_service)

            response = await test_client.get(f"{BASE_URL_RESULT}?project_id={PROJECT_ID}")
            assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_missing_project_id_returns_400(self, test_client: AsyncClient) -> None:
        response = await test_client.get(BASE_URL_RESULT)
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_response_structure(self, test_client: AsyncClient) -> None:
        with pytest.MonkeyPatch.context() as mp:
            block = ResultDistributionBlock(
                data=[
                    ResultDistributionItem(
                        result_call="link provided",
                        count=27,
                        percentage=77.14,
                        with_conversation=27,
                        without_conversation=0,
                        with_conversation_percentage=100.0,
                        without_conversation_percentage=0.0,
                    )
                ],
                totals=ResultDistributionTotals(
                    total_interactions=27,
                    with_conversation=27,
                    with_conversation_percentage=100.0,
                    without_conversation=0,
                    without_conversation_percentage=0.0,
                ),
            )
            resp_data = _make_result_response(all_interactions=block)
            mock_service = AsyncMock()
            mock_service.get_result_statistics.return_value = resp_data
            mp.setattr("app.api.dashboard.DashboardService", lambda db: mock_service)

            response = await test_client.get(f"{BASE_URL_RESULT}?project_id={PROJECT_ID}")
            data = response.json()

            assert "all_interactions" in data
            assert "long_interactions" in data
            assert "date_range" in data
            assert "filters" in data
            assert data["all_interactions"]["data"][0]["result_call"] == "link provided"

    @pytest.mark.asyncio
    async def test_result_call_list_forwarded(self, test_client: AsyncClient) -> None:
        with pytest.MonkeyPatch.context() as mp:
            mock_service = AsyncMock()
            mock_service.get_result_statistics.return_value = _make_result_response()
            mp.setattr("app.api.dashboard.DashboardService", lambda db: mock_service)

            response = await test_client.get(
                f"{BASE_URL_RESULT}?project_id={PROJECT_ID}&result_call=no_result&result_call=link+provided"
            )
            assert response.status_code == 200
            call_kwargs = mock_service.get_result_statistics.call_args.kwargs
            assert call_kwargs["result_call"] == ["no_result", "link provided"]

    @pytest.mark.asyncio
    async def test_result_call_single_value_backward_compatible(self, test_client: AsyncClient) -> None:
        with pytest.MonkeyPatch.context() as mp:
            mock_service = AsyncMock()
            mock_service.get_result_statistics.return_value = _make_result_response()
            mp.setattr("app.api.dashboard.DashboardService", lambda db: mock_service)

            response = await test_client.get(f"{BASE_URL_RESULT}?project_id={PROJECT_ID}&result_call=no_result")
            assert response.status_code == 200
            call_kwargs = mock_service.get_result_statistics.call_args.kwargs
            assert call_kwargs["result_call"] == ["no_result"]

    @pytest.mark.asyncio
    async def test_channel_name_list_forwarded(self, test_client: AsyncClient) -> None:
        with pytest.MonkeyPatch.context() as mp:
            mock_service = AsyncMock()
            mock_service.get_result_statistics.return_value = _make_result_response()
            mp.setattr("app.api.dashboard.DashboardService", lambda db: mock_service)

            response = await test_client.get(
                f"{BASE_URL_RESULT}?project_id={PROJECT_ID}&channel_name=web_cpc&channel_name=sms"
            )
            assert response.status_code == 200
            call_kwargs = mock_service.get_result_statistics.call_args.kwargs
            assert call_kwargs["channel_name"] == ["web_cpc", "sms"]

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("start_value", "end_value", "expected_start", "expected_end"),
        [
            (
                "2026-02-17T00:00:00+04:00",
                "2026-02-18T00:00:00+04:00",
                datetime.fromisoformat("2026-02-17T00:00:00+04:00"),
                datetime.fromisoformat("2026-02-18T00:00:00+04:00"),
            ),
            (
                "2026-02-17",
                "2026-02-18",
                datetime(2026, 2, 17, 0, 0, 0),
                datetime(2026, 2, 18, 0, 0, 0),
            ),
        ],
    )
    async def test_datetime_params_forwarded(
        self,
        test_client: AsyncClient,
        start_value: str,
        end_value: str,
        expected_start: datetime,
        expected_end: datetime,
    ) -> None:
        with pytest.MonkeyPatch.context() as mp:
            mock_service = AsyncMock()
            mock_service.get_result_statistics.return_value = _make_result_response()
            mp.setattr("app.api.dashboard.DashboardService", lambda db: mock_service)

            response = await test_client.get(
                BASE_URL_RESULT,
                params={
                    "project_id": str(PROJECT_ID),
                    "start_date": start_value,
                    "end_date": end_value,
                },
            )
            assert response.status_code == 200
            call_kwargs = mock_service.get_result_statistics.call_args.kwargs
            assert call_kwargs["start_date"] == expected_start
            assert call_kwargs["end_date"] == expected_end

    @pytest.mark.asyncio
    async def test_long_call_threshold_forwarded(self, test_client: AsyncClient) -> None:
        with pytest.MonkeyPatch.context() as mp:
            mock_service = AsyncMock()
            mock_service.get_result_statistics.return_value = _make_result_response()
            mp.setattr("app.api.dashboard.DashboardService", lambda db: mock_service)

            response = await test_client.get(f"{BASE_URL_RESULT}?project_id={PROJECT_ID}&long_call_threshold=10")
            assert response.status_code == 200
            call_kwargs = mock_service.get_result_statistics.call_args.kwargs
            assert call_kwargs["long_call_threshold"] == 10

    @pytest.mark.asyncio
    async def test_source_filter_invalid(self, test_client: AsyncClient) -> None:
        response = await test_client.get(f"{BASE_URL_RESULT}?project_id={PROJECT_ID}&source=INVALID")
        assert response.status_code == 400

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "param,value,expected_key,expected_value",
        [
            ("dialog_type", "LLM", "dialog_type", "LLM"),
            ("status", "completed", "status", "completed"),
            ("is_autoban", "true", "is_autoban", True),
            ("type", "VOICE", "type", "VOICE"),
            ("language", "UZ", "language", "UZ"),
            ("is_transfered_to_operator", "true", "is_transfered_to_operator", True),
            ("duration_min", "30", "duration_min", 30),
            ("duration_max", "120", "duration_max", 120),
            ("rating", "good", "rating", "good"),
        ],
    )
    async def test_new_filter_params_forwarded(
        self,
        test_client: AsyncClient,
        param: str,
        value: str,
        expected_key: str,
        expected_value: Any,
    ) -> None:
        with pytest.MonkeyPatch.context() as mp:
            mock_service = AsyncMock()
            mock_service.get_result_statistics.return_value = _make_result_response()
            mp.setattr("app.api.dashboard.DashboardService", lambda db: mock_service)

            response = await test_client.get(f"{BASE_URL_RESULT}?project_id={PROJECT_ID}&{param}={value}")
            assert response.status_code == 200
            call_kwargs = mock_service.get_result_statistics.call_args.kwargs
            assert call_kwargs[expected_key] == expected_value

    @pytest.mark.asyncio
    async def test_invalid_uuid_channel_id_returns_400(self, test_client: AsyncClient) -> None:
        response = await test_client.get(f"{BASE_URL_RESULT}?project_id={PROJECT_ID}&channel_id=not-a-uuid")
        assert response.status_code == 400


# ==================== Edge Case Tests ====================


class TestEdgeCases:
    @pytest.mark.asyncio
    async def test_campaign_all_null_result_call(self) -> None:
        rows = [
            SimpleNamespace(campaign_name="camp_a", result_call_norm="no_result", total=5, long_count=0),
        ]
        items = DashboardService._pivot_campaign_rows(rows)
        assert items[0].result_stats["no_result"].count == 5
        assert items[0].result_stats["no_result"].percentage == 100.0

    @pytest.mark.asyncio
    async def test_result_block_all_without_conversation(self) -> None:
        rows = [
            SimpleNamespace(result_call_norm="no_result", total=3, with_conv=0, without_conv=3),
        ]
        block = DashboardService._build_result_block(rows)
        assert block.totals.with_conversation == 0
        assert block.totals.without_conversation == 3
        assert block.totals.with_conversation_percentage == 0.0
        assert block.totals.without_conversation_percentage == 100.0

    @pytest.mark.asyncio
    async def test_result_block_single_row(self) -> None:
        rows = [
            SimpleNamespace(result_call_norm="link provided", total=1, with_conv=1, without_conv=0),
        ]
        block = DashboardService._build_result_block(rows)
        assert block.data[0].percentage == 100.0

    @pytest.mark.asyncio
    async def test_funnel_item_all_zeros(self) -> None:
        row = SimpleNamespace(
            campaign_name="ghost",
            start_count=0,
            active_count=0,
            link_count=0,
            phone_count=0,
            transfered_to_operator_count=0,
            like_count=0,
            dislike_count=0,
        )
        item = DashboardService._build_funnel_item(row)
        assert item.like == 0
        assert item.dislike == 0
        assert item.active_rate_percent == 0.0
        assert item.cr_ppot_percent == 0.0
        assert item.transfered_to_operator_count == 0

    @pytest.mark.asyncio
    async def test_campaign_statistics_empty_dataset(self, test_client: AsyncClient) -> None:
        with pytest.MonkeyPatch.context() as mp:
            mock_service = AsyncMock()
            mock_service.get_campaign_statistics.return_value = _make_campaign_response()
            mp.setattr("app.api.dashboard.DashboardService", lambda db: mock_service)

            response = await test_client.get(f"{BASE_URL_CAMPAIGN}?project_id={PROJECT_ID}")
            data = response.json()
            assert data["campaigns"] == []
            assert data["totals"]["total_interactions"] == 0

    @pytest.mark.asyncio
    async def test_result_statistics_empty_dataset(self, test_client: AsyncClient) -> None:
        with pytest.MonkeyPatch.context() as mp:
            mock_service = AsyncMock()
            mock_service.get_result_statistics.return_value = _make_result_response()
            mp.setattr("app.api.dashboard.DashboardService", lambda db: mock_service)

            response = await test_client.get(f"{BASE_URL_RESULT}?project_id={PROJECT_ID}")
            data = response.json()
            assert data["all_interactions"]["data"] == []
            assert data["all_interactions"]["totals"]["total_interactions"] == 0

    @pytest.mark.asyncio
    async def test_funnel_empty_dataset(self, test_client: AsyncClient) -> None:
        with pytest.MonkeyPatch.context() as mp:
            mock_service = AsyncMock()
            mock_service.get_funnel_statistics.return_value = _make_funnel_response()
            mp.setattr("app.api.dashboard.DashboardService", lambda db: mock_service)

            response = await test_client.get(f"{BASE_URL_FUNNEL}?project_id={PROJECT_ID}")
            data = response.json()
            assert data["summary"] == []
            assert data["daily"] == []

    @pytest.mark.asyncio
    async def test_negative_long_call_threshold_returns_400(self, test_client: AsyncClient) -> None:
        response = await test_client.get(f"{BASE_URL_CAMPAIGN}?project_id={PROJECT_ID}&long_call_threshold=-1")
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_result_stats_filters_echo_list_types(self) -> None:
        filters = ResultStatsFilters(
            result_call=["no_result", "link provided"],
            channel_name=["web_cpc"],
            source=SourceType.ROBOT,
        )
        assert filters.result_call == ["no_result", "link provided"]
        assert filters.channel_name == ["web_cpc"]

    @pytest.mark.asyncio
    async def test_result_stats_filters_echo_none(self) -> None:
        filters = ResultStatsFilters()
        assert filters.result_call is None
        assert filters.channel_name is None
        assert filters.source is None

    @pytest.mark.asyncio
    async def test_invalid_reviewer_id_returns_400(self, test_client: AsyncClient) -> None:
        response = await test_client.get(f"{BASE_URL_CAMPAIGN}?project_id={PROJECT_ID}&reviewer_id=not-a-uuid")
        assert response.status_code == 400
