from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from fastapi.testclient import TestClient

from app.core.database import get_sessionmaker
from app.services.alpaca_market_data import (
    DEFAULT_ALPACA_DATA_BASE_URL,
    AlpacaMarketDataClient,
)
from app.services.market_data import PriceBar
from app.services.settings import upsert_setting
from app.tasks.market_data import run_price_import_body


@dataclass
class FakeTaskResult:
    id: str = "price-import-task"


class InlinePriceImportTask:
    def delay(self, job_id: int) -> FakeTaskResult:
        run_price_import_body(job_id)
        return FakeTaskResult()


class FakeAlpacaClient:
    @classmethod
    def from_settings(cls, db):
        return cls()

    def get_daily_bars(self, *, symbols: list[str], start: date, end: date):
        return {
            symbol: [
                PriceBar(
                    symbol=symbol,
                    trading_date=date.today(),
                    open=Decimal("10.00"),
                    high=Decimal("11.00"),
                    low=Decimal("9.50"),
                    close=Decimal("10.75"),
                    volume=123456,
                    vwap=Decimal("10.25"),
                    trade_count=42,
                )
            ]
            for symbol in symbols
        }


def test_alpaca_client_uses_market_data_url_not_trading_base_url(
    client: TestClient, csrf_headers: dict[str, str]
) -> None:
    db = get_sessionmaker()()
    try:
        market_client = AlpacaMarketDataClient.from_settings(db)
        assert market_client.base_url == DEFAULT_ALPACA_DATA_BASE_URL

        upsert_setting(db, "alpaca.data_base_url", "https://data.alpaca.markets/custom")
        db.commit()

        market_client = AlpacaMarketDataClient.from_settings(db)
        assert market_client.base_url == "https://data.alpaca.markets/custom"
    finally:
        db.close()


def test_watchlist_add_remove_and_validation(client: TestClient, csrf_headers: dict[str, str]) -> None:
    response = client.post("/api/watchlist/symbols", headers=csrf_headers, json={"symbol": " aapl "})

    assert response.status_code == 201
    body = response.json()
    assert [item["stock"]["symbol"] for item in body["symbols"]] == ["AAPL"]

    duplicate = client.post("/api/watchlist/symbols", headers=csrf_headers, json={"symbol": "AAPL"})
    assert duplicate.status_code == 201
    assert len(duplicate.json()["symbols"]) == 1

    invalid = client.post("/api/watchlist/symbols", headers=csrf_headers, json={"symbol": "$BAD"})
    assert invalid.status_code == 400

    removed = client.delete("/api/watchlist/symbols/AAPL", headers=csrf_headers)
    assert removed.status_code == 200
    assert removed.json()["symbols"] == []


def test_watchlist_csv_import(client: TestClient, csrf_headers: dict[str, str]) -> None:
    response = client.post(
        "/api/watchlist/import-csv",
        headers=csrf_headers,
        json={"csv_text": "symbol,name\nAAPL,Apple\nmsft,Microsoft\n$BAD,Bad\nAAPL,Duplicate\n"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["added"] == ["AAPL", "MSFT"]
    assert body["skipped"] == ["$BAD", "AAPL"]
    assert [item["stock"]["symbol"] for item in body["watchlist"]["symbols"]] == ["AAPL", "MSFT"]


def test_price_import_job_stores_daily_candles_and_freshness(
    client: TestClient,
    csrf_headers: dict[str, str],
    monkeypatch,
) -> None:
    from app.api import market_data as market_data_api
    from app.tasks import market_data as market_data_tasks

    monkeypatch.setattr(market_data_api, "run_price_import", InlinePriceImportTask())
    monkeypatch.setattr(market_data_tasks, "AlpacaMarketDataClient", FakeAlpacaClient)

    client.post("/api/watchlist/symbols", headers=csrf_headers, json={"symbol": "AAPL"})

    response = client.post("/api/prices/import", headers=csrf_headers, json={"days": 10})

    assert response.status_code == 202
    body = response.json()
    assert body["type"] == "price_import"
    assert body["status"] == "succeeded"
    assert body["progress_percent"] == 100
    assert body["message"] == "Imported 1 daily candles"
    assert body["celery_task_id"] == "price-import-task"

    prices = client.get("/api/prices/AAPL/daily")
    assert prices.status_code == 200
    price_rows = prices.json()["prices"]
    assert len(price_rows) == 1
    today_text = date.today().isoformat()
    assert price_rows[0] == {
        "symbol": "AAPL",
        "trading_date": today_text,
        "open": 10.0,
        "high": 11.0,
        "low": 9.5,
        "close": 10.75,
        "volume": 123456,
        "vwap": 10.25,
        "trade_count": 42,
        "source": "alpaca",
    }

    freshness = client.get("/api/prices/freshness")
    assert freshness.status_code == 200
    assert freshness.json()["symbols"] == [
        {
            "symbol": "AAPL",
            "latest_price_date": today_text,
            "candle_count": 1,
            "is_stale": False,
        }
    ]
