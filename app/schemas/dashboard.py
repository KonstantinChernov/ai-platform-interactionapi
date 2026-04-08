"""Dashboard statistics schemas for API request/response."""

from datetime import date, datetime

from pydantic import BaseModel, Field

from app.infra.db.models.enums import SourceType


class DateRangeResponse(BaseModel):
    """Date range used in the query."""

    start_date: datetime
    end_date: datetime


# --- Endpoint 1: Campaign Statistics ---


class ResultStatEntry(BaseModel):
    """A single result_call breakdown within a campaign."""

    count: int = Field(..., ge=0)
    percentage: float = Field(..., ge=0.0, le=100.0)


class CampaignStatItem(BaseModel):
    """Statistics for a single campaign (channel)."""

    campaign_name: str
    total_interactions: int = Field(..., ge=0)
    long_interactions: int = Field(..., ge=0)
    long_interactions_percentage: float = Field(..., ge=0.0, le=100.0)
    result_stats: dict[str, ResultStatEntry]


class CampaignStatsTotals(BaseModel):
    """Totals across all campaigns."""

    total_interactions: int = Field(..., ge=0)
    long_interactions: int = Field(..., ge=0)
    long_interactions_percentage: float = Field(..., ge=0.0, le=100.0)


class CampaignStatsFilters(BaseModel):
    """Applied filters echo."""

    channel_name: list[str] | None = None
    source: SourceType | None = None


class CampaignStatisticsResponse(BaseModel):
    """Response for GET /interactions/dashboard/campaign-statistics."""

    campaigns: list[CampaignStatItem]
    totals: CampaignStatsTotals
    date_range: DateRangeResponse
    filters: CampaignStatsFilters


# --- Endpoint 2: Funnel Statistics ---


class FunnelMetrics(BaseModel):
    """Base funnel metrics payload."""

    start_interactions_count: int = Field(..., ge=0)
    active_interactions_count: int = Field(..., ge=0)
    active_rate_percent: float = Field(..., ge=0.0, le=100.0)
    link_provided_count: int = Field(..., ge=0)
    phone_provided_count: int = Field(..., ge=0)
    transfered_to_operator_count: int = Field(..., ge=0)
    transfered_to_operator_rate_percent: float = Field(..., ge=0.0, le=100.0)
    like: int = Field(..., ge=0)
    dislike: int = Field(..., ge=0)
    cr_ppot_percent: float = Field(..., ge=0.0, le=100.0)


class FunnelStatItem(FunnelMetrics):
    """Funnel metrics for a single campaign."""

    campaign_name: str


class FunnelDailyItem(FunnelMetrics):
    """Funnel metrics for a single campaign on a specific date.

    The service may append a synthetic row with campaign_name "compilation"
    per date: sums of counts across all campaigns that day, with rates derived
    from those totals.
    """

    date: date
    campaign_name: str


class FunnelDailyCampaignStats(FunnelMetrics):
    """Funnel metrics for a campaign in daily grouped response."""


class FunnelDailyStatsByDate(BaseModel):
    """Funnel daily statistics grouped by date."""

    date: date
    campaigns: dict[str, FunnelDailyCampaignStats]


class FunnelTotals(BaseModel):
    """Overall likes/dislikes and transfer metrics for current funnel selection."""

    like: int = Field(..., ge=0)
    dislike: int = Field(..., ge=0)
    rated_calls_count: int = Field(..., ge=0)
    like_rate_percent: float = Field(..., ge=0.0, le=100.0)
    start_interactions_count: int = Field(..., ge=0)
    transfered_to_operator_count: int = Field(..., ge=0)
    transfered_to_operator_rate_percent: float = Field(..., ge=0.0, le=100.0)


class FunnelStatisticsResponse(BaseModel):
    """Response for GET /interactions/dashboard/funnel-statistics."""

    summary: list[FunnelStatItem]
    daily: list[FunnelDailyStatsByDate]
    total: FunnelTotals


# --- Endpoint 3: Result Statistics ---


class ResultDistributionItem(BaseModel):
    """A single result_call row in the distribution."""

    result_call: str
    count: int = Field(..., ge=0)
    percentage: float = Field(..., ge=0.0, le=100.0)
    with_conversation: int = Field(..., ge=0)
    without_conversation: int = Field(..., ge=0)
    with_conversation_percentage: float = Field(..., ge=0.0, le=100.0)
    without_conversation_percentage: float = Field(..., ge=0.0, le=100.0)


class ResultDistributionTotals(BaseModel):
    """Totals for a result distribution block."""

    total_interactions: int = Field(..., ge=0)
    with_conversation: int = Field(..., ge=0)
    with_conversation_percentage: float = Field(..., ge=0.0)
    without_conversation: int = Field(..., ge=0)
    without_conversation_percentage: float = Field(..., ge=0.0)


class ResultDistributionBlock(BaseModel):
    """Block containing data rows + totals."""

    data: list[ResultDistributionItem]
    totals: ResultDistributionTotals


class ResultStatsFilters(BaseModel):
    """Applied filters echo."""

    result_call: list[str] | None = None
    channel_name: list[str] | None = None
    source: SourceType | None = None


class ResultStatisticsResponse(BaseModel):
    """Response for GET /interactions/dashboard/result-statistics."""

    all_interactions: ResultDistributionBlock
    long_interactions: ResultDistributionBlock
    date_range: DateRangeResponse
    filters: ResultStatsFilters
