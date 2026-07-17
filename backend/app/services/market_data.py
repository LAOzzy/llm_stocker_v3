from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.market_data import DailyPrice, Stock, WatchlistSymbol
from app.schemas.market_data import (
    DailyPriceResponse,
    PriceFreshnessItem,
    StockResponse,
    WatchlistItemResponse,
    WatchlistResponse,
)

SYMBOL_PATTERN = re.compile(r"^[A-Z][A-Z0-9.-]{0,19}$")


@dataclass(frozen=True)
class PriceBar:
    symbol: str
    trading_date: date
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: int
    vwap: Decimal | None = None
    trade_count: int | None = None


def normalize_symbol(symbol: str) -> str:
    normalized = symbol.strip().upper()
    if not SYMBOL_PATTERN.fullmatch(normalized):
        raise ValueError("Symbol must start with a letter and contain only letters, numbers, dots, or dashes")
    return normalized


def serialize_stock(stock: Stock) -> StockResponse:
    return StockResponse(
        id=stock.id,
        symbol=stock.symbol,
        name=stock.name,
        exchange=stock.exchange,
        asset_class=stock.asset_class,
        is_active=stock.is_active,
        created_at=stock.created_at,
        updated_at=stock.updated_at,
    )


def get_or_create_stock(db: Session, symbol: str) -> Stock:
    normalized = normalize_symbol(symbol)
    stock = db.scalar(select(Stock).where(Stock.symbol == normalized))
    if stock is None:
        stock = Stock(symbol=normalized)
        db.add(stock)
        db.flush()
    return stock


def list_stocks(db: Session) -> list[Stock]:
    return list(db.scalars(select(Stock).order_by(Stock.symbol.asc())))


def list_watchlist_entries(db: Session) -> list[WatchlistSymbol]:
    return list(
        db.scalars(
            select(WatchlistSymbol).join(Stock).order_by(Stock.symbol.asc(), WatchlistSymbol.id.asc())
        )
    )


def add_watchlist_symbol(db: Session, symbol: str, notes: str | None = None) -> WatchlistSymbol:
    stock = get_or_create_stock(db, symbol)
    entry = db.scalar(select(WatchlistSymbol).where(WatchlistSymbol.stock_id == stock.id))
    if entry is None:
        entry = WatchlistSymbol(stock_id=stock.id, notes=notes)
        db.add(entry)
        db.flush()
    elif notes is not None:
        entry.notes = notes
    return entry


def remove_watchlist_symbol(db: Session, symbol: str) -> bool:
    normalized = normalize_symbol(symbol)
    entry = db.scalar(
        select(WatchlistSymbol).join(Stock).where(Stock.symbol == normalized)
    )
    if entry is None:
        return False
    db.delete(entry)
    return True


def latest_price_date(db: Session, stock_id: int) -> date | None:
    return db.scalar(select(func.max(DailyPrice.trading_date)).where(DailyPrice.stock_id == stock_id))


def candle_count(db: Session, stock_id: int) -> int:
    return int(db.scalar(select(func.count(DailyPrice.id)).where(DailyPrice.stock_id == stock_id)) or 0)


def serialize_watchlist_entry(db: Session, entry: WatchlistSymbol) -> WatchlistItemResponse:
    return WatchlistItemResponse(
        id=entry.id,
        stock=serialize_stock(entry.stock),
        notes=entry.notes,
        created_at=entry.created_at,
        latest_price_date=latest_price_date(db, entry.stock_id),
        candle_count=candle_count(db, entry.stock_id),
    )


def serialize_watchlist(db: Session) -> WatchlistResponse:
    return WatchlistResponse(
        symbols=[serialize_watchlist_entry(db, entry) for entry in list_watchlist_entries(db)]
    )


def parse_watchlist_csv(csv_text: str) -> list[str]:
    reader = csv.reader(io.StringIO(csv_text))
    rows = [[cell.strip() for cell in row] for row in reader if any(cell.strip() for cell in row)]
    if not rows:
        return []

    header = [cell.lower() for cell in rows[0]]
    symbol_index = 0
    data_rows = rows
    for candidate in ("symbol", "ticker"):
        if candidate in header:
            symbol_index = header.index(candidate)
            data_rows = rows[1:]
            break

    symbols: list[str] = []
    for row in data_rows:
        if symbol_index >= len(row):
            continue
        symbols.append(row[symbol_index])
    return symbols


def import_watchlist_csv(db: Session, csv_text: str) -> tuple[list[str], list[str]]:
    added: list[str] = []
    skipped: list[str] = []
    for raw_symbol in parse_watchlist_csv(csv_text):
        try:
            normalized = normalize_symbol(raw_symbol)
        except ValueError:
            skipped.append(raw_symbol.strip())
            continue
        already_present = db.scalar(
            select(WatchlistSymbol.id).join(Stock).where(Stock.symbol == normalized)
        )
        add_watchlist_symbol(db, normalized)
        if already_present:
            skipped.append(normalized)
        elif normalized not in added:
            added.append(normalized)
    return added, skipped


def _decimal(value: Any) -> Decimal:
    return Decimal(str(value))


def upsert_daily_price(db: Session, stock: Stock, bar: PriceBar, *, source: str = "alpaca") -> DailyPrice:
    existing = db.scalar(
        select(DailyPrice).where(
            DailyPrice.stock_id == stock.id,
            DailyPrice.trading_date == bar.trading_date,
        )
    )
    if existing is None:
        existing = DailyPrice(
            stock_id=stock.id,
            symbol=stock.symbol,
            trading_date=bar.trading_date,
            open=bar.open,
            high=bar.high,
            low=bar.low,
            close=bar.close,
            volume=bar.volume,
            vwap=bar.vwap,
            trade_count=bar.trade_count,
            source=source,
        )
        db.add(existing)
    else:
        existing.symbol = stock.symbol
        existing.open = bar.open
        existing.high = bar.high
        existing.low = bar.low
        existing.close = bar.close
        existing.volume = bar.volume
        existing.vwap = bar.vwap
        existing.trade_count = bar.trade_count
        existing.source = source
    return existing


def serialize_daily_price(price: DailyPrice) -> DailyPriceResponse:
    return DailyPriceResponse(
        symbol=price.symbol,
        trading_date=price.trading_date,
        open=float(price.open),
        high=float(price.high),
        low=float(price.low),
        close=float(price.close),
        volume=price.volume,
        vwap=float(price.vwap) if price.vwap is not None else None,
        trade_count=price.trade_count,
        source=price.source,
    )


def list_daily_prices(db: Session, symbol: str, *, limit: int = 100) -> list[DailyPrice]:
    normalized = normalize_symbol(symbol)
    return list(
        db.scalars(
            select(DailyPrice)
            .where(DailyPrice.symbol == normalized)
            .order_by(DailyPrice.trading_date.desc())
            .limit(limit)
        )
    )


def price_freshness(db: Session, *, today: date | None = None) -> list[PriceFreshnessItem]:
    reference_date = today or date.today()
    freshness: list[PriceFreshnessItem] = []
    for entry in list_watchlist_entries(db):
        latest = latest_price_date(db, entry.stock_id)
        count = candle_count(db, entry.stock_id)
        freshness.append(
            PriceFreshnessItem(
                symbol=entry.stock.symbol,
                latest_price_date=latest,
                candle_count=count,
                is_stale=latest is None or latest < reference_date - timedelta(days=3),
            )
        )
    return freshness


def parse_alpaca_bar(symbol: str, payload: dict[str, Any]) -> PriceBar:
    timestamp = str(payload["t"])
    return PriceBar(
        symbol=normalize_symbol(symbol),
        trading_date=date.fromisoformat(timestamp[:10]),
        open=_decimal(payload["o"]),
        high=_decimal(payload["h"]),
        low=_decimal(payload["l"]),
        close=_decimal(payload["c"]),
        volume=int(payload.get("v") or 0),
        vwap=_decimal(payload["vw"]) if payload.get("vw") is not None else None,
        trade_count=int(payload["n"]) if payload.get("n") is not None else None,
    )
