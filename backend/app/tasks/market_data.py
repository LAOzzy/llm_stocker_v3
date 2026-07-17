from __future__ import annotations

import json
from datetime import date, timedelta

from app.core.celery_app import celery_app
from app.core.database import get_sessionmaker
from app.models.jobs import Job
from app.models.market_data import Stock
from app.services.alpaca_market_data import AlpacaMarketDataClient
from app.services.jobs import update_job_status
from app.services.market_data import (
    list_watchlist_entries,
    upsert_daily_price,
)


def run_price_import_body(job_id: int) -> None:
    session_factory = get_sessionmaker()
    with session_factory() as db:
        job = db.get(Job, job_id)
        if job is None:
            return

        try:
            payload = json.loads(job.payload_json or "{}")
            days = int(payload.get("days") or 365)
            entries = list_watchlist_entries(db)
            if not entries:
                update_job_status(
                    db,
                    job,
                    status="succeeded",
                    progress_percent=100,
                    message="No watchlist symbols to import",
                )
                db.commit()
                return

            update_job_status(
                db,
                job,
                status="running",
                progress_percent=0,
                message=f"Importing daily prices for {len(entries)} symbols",
            )
            db.commit()

            client = AlpacaMarketDataClient.from_settings(db)
            end_date = date.today()
            total_saved = 0
            for index, entry in enumerate(entries, start=1):
                stock = db.get(Stock, entry.stock_id)
                if stock is None:
                    continue

                start_date = end_date - timedelta(days=days)
                bars_by_symbol = client.get_daily_bars(
                    symbols=[stock.symbol],
                    start=start_date,
                    end=end_date,
                )
                saved_for_symbol = 0
                for bar in bars_by_symbol.get(stock.symbol, []):
                    upsert_daily_price(db, stock, bar)
                    saved_for_symbol += 1
                total_saved += saved_for_symbol

                update_job_status(
                    db,
                    job,
                    status="running",
                    progress_percent=int((index / len(entries)) * 100),
                    message=f"Imported {saved_for_symbol} daily candles for {stock.symbol}",
                )
                db.commit()

            update_job_status(
                db,
                job,
                status="succeeded",
                progress_percent=100,
                message=f"Imported {total_saved} daily candles",
            )
            db.commit()
        except Exception as exc:
            job = db.get(Job, job_id)
            if job is None:
                return
            update_job_status(
                db,
                job,
                status="failed",
                progress_percent=job.progress_percent,
                message="Daily price import failed",
                failure_details={"error": str(exc)},
            )
            db.commit()


@celery_app.task(name="prices.import_daily")
def run_price_import(job_id: int) -> None:
    run_price_import_body(job_id)
