from __future__ import annotations

from datetime import date
from typing import Any

import httpx
from sqlalchemy.orm import Session

from app.services.market_data import PriceBar, parse_alpaca_bar
from app.services.settings import get_setting_value

DEFAULT_ALPACA_DATA_BASE_URL = "https://data.alpaca.markets"


class AlpacaMarketDataError(RuntimeError):
    pass


class AlpacaMarketDataClient:
    def __init__(self, *, api_key: str, secret_key: str, base_url: str | None = None) -> None:
        self.api_key = api_key
        self.secret_key = secret_key
        self.base_url = (base_url or DEFAULT_ALPACA_DATA_BASE_URL).rstrip("/")

    @classmethod
    def from_settings(cls, db: Session) -> "AlpacaMarketDataClient":
        api_key = get_setting_value(db, "alpaca.api_key")
        secret_key = get_setting_value(db, "alpaca.secret_key")
        base_url = get_setting_value(db, "alpaca.data_base_url")
        legacy_base_url = get_setting_value(db, "alpaca.base_url")
        if not base_url and legacy_base_url and "data.alpaca.markets" in str(legacy_base_url):
            base_url = legacy_base_url
        if not base_url:
            base_url = DEFAULT_ALPACA_DATA_BASE_URL
        if not api_key or not secret_key:
            raise AlpacaMarketDataError("Alpaca API key and secret key are required")
        return cls(api_key=str(api_key), secret_key=str(secret_key), base_url=str(base_url))

    def get_daily_bars(
        self,
        *,
        symbols: list[str],
        start: date,
        end: date,
    ) -> dict[str, list[PriceBar]]:
        if not symbols:
            return {}

        headers = {
            "APCA-API-KEY-ID": self.api_key,
            "APCA-API-SECRET-KEY": self.secret_key,
        }
        params: dict[str, Any] = {
            "symbols": ",".join(symbols),
            "timeframe": "1Day",
            "start": start.isoformat(),
            "end": end.isoformat(),
            "adjustment": "all",
            "feed": "iex",
            "limit": 10_000,
        }
        collected: dict[str, list[PriceBar]] = {symbol: [] for symbol in symbols}

        with httpx.Client(timeout=30) as client:
            while True:
                response = client.get(
                    f"{self.base_url}/v2/stocks/bars",
                    headers=headers,
                    params=params,
                )
                try:
                    response.raise_for_status()
                except httpx.HTTPStatusError as exc:
                    raise AlpacaMarketDataError(
                        f"Alpaca market data request failed with status {response.status_code}"
                    ) from exc

                payload = response.json()
                bars_by_symbol = payload.get("bars") or {}
                for symbol, bars in bars_by_symbol.items():
                    collected.setdefault(symbol, [])
                    collected[symbol].extend(parse_alpaca_bar(symbol, bar) for bar in bars)

                next_page_token = payload.get("next_page_token")
                if not next_page_token:
                    break
                params["page_token"] = next_page_token

        return collected
