from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, Field


class StockResponse(BaseModel):
    id: int
    symbol: str
    name: str | None = None
    exchange: str | None = None
    asset_class: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class StockListResponse(BaseModel):
    stocks: list[StockResponse]


class WatchlistSymbolRequest(BaseModel):
    symbol: str = Field(min_length=1, max_length=20)
    notes: str | None = Field(default=None, max_length=500)


class WatchlistItemResponse(BaseModel):
    id: int
    stock: StockResponse
    notes: str | None = None
    created_at: datetime
    latest_price_date: date | None = None
    candle_count: int = 0


class WatchlistResponse(BaseModel):
    symbols: list[WatchlistItemResponse]


class WatchlistCsvImportRequest(BaseModel):
    csv_text: str = Field(min_length=1, max_length=200_000)


class WatchlistCsvImportResponse(BaseModel):
    added: list[str]
    skipped: list[str]
    watchlist: WatchlistResponse


class DailyPriceResponse(BaseModel):
    symbol: str
    trading_date: date
    open: float
    high: float
    low: float
    close: float
    volume: int
    vwap: float | None = None
    trade_count: int | None = None
    source: str


class DailyPriceListResponse(BaseModel):
    symbol: str
    prices: list[DailyPriceResponse]


class PriceFreshnessItem(BaseModel):
    symbol: str
    latest_price_date: date | None = None
    candle_count: int
    is_stale: bool


class PriceFreshnessResponse(BaseModel):
    symbols: list[PriceFreshnessItem]


class PriceImportRequest(BaseModel):
    days: int = Field(default=365, ge=1, le=3650)
