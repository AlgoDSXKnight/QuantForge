from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field


class OHLCVCandle(BaseModel):
    symbol: str = Field(min_length=1, max_length=40)
    exchange: str = Field(default="NSE", min_length=1, max_length=20)
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float = Field(ge=0)
    interval: str = Field(default="1d", min_length=1, max_length=10)
    provider: str = Field(min_length=1, max_length=30)
    source_timestamp: datetime | None = None
    retrieval_timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))


class MarketQuote(BaseModel):
    symbol: str
    exchange: str
    ltp: float
    open: float | None = None
    high: float | None = None
    low: float | None = None
    close: float | None = None
    prev_close: float | None = None
    volume: float | None = None
    change: float | None = None
    change_percent: float | None = None
    provider: str
    source_timestamp: datetime | None = None
    retrieval_timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))


class DepthLevel(BaseModel):
    price: float
    quantity: int = Field(ge=0)
    orders: int | None = None


class MarketDepth(BaseModel):
    symbol: str
    exchange: str
    bids: list[DepthLevel] = []
    asks: list[DepthLevel] = []
    total_buy_quantity: int | None = None
    total_sell_quantity: int | None = None
    provider: str
    retrieval_timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))


class InstrumentInfo(BaseModel):
    symbol: str
    name: str
    exchange: str
    asset_type: str = "EQUITY"
    token: str | None = None
    lot_size: int | None = None
    tick_size: float | None = None
    provider: str


class ProviderStatus(BaseModel):
    provider: str
    configured: bool
    connected: bool
    capabilities: list[str]
    limitations: list[str]
    message: str


class FundamentalMetrics(BaseModel):
    symbol: str
    exchange: str = "NSE"
    company_name: str | None = None
    sector: str | None = None
    industry: str | None = None
    pe_ratio: float | None = None
    pb_ratio: float | None = None
    eps: float | None = None
    roe: float | None = None
    roce: float | None = None
    debt_to_equity: float | None = None
    current_ratio: float | None = None
    operating_margin: float | None = None
    revenue_growth: float | None = None
    profit_growth: float | None = None
    free_cash_flow: float | None = None
    income_statement: list[dict[str, Any]] | None = None
    balance_sheet: list[dict[str, Any]] | None = None
    cash_flow_statement: list[dict[str, Any]] | None = None
    quarterly_results: list[dict[str, Any]] | None = None
    corporate_actions: list[dict[str, Any]] | None = None
    provider: str
    data_available: bool = False
    limitation_note: str | None = None
    retrieved_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
