from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_admin, require_csrf
from app.core.database import get_db
from app.models.auth import AdminAccount
from app.models.market_data import Stock
from app.schemas.jobs import JobResponse
from app.schemas.market_data import (
    DailyPriceListResponse,
    PriceFreshnessResponse,
    PriceImportRequest,
    StockListResponse,
    StockResponse,
    WatchlistCsvImportRequest,
    WatchlistCsvImportResponse,
    WatchlistResponse,
    WatchlistSymbolRequest,
)
from app.services.audit import audit
from app.services.jobs import create_job, serialize_job, update_job_status
from app.services.market_data import (
    add_watchlist_symbol,
    import_watchlist_csv,
    list_daily_prices,
    list_stocks,
    normalize_symbol,
    price_freshness,
    remove_watchlist_symbol,
    serialize_daily_price,
    serialize_stock,
    serialize_watchlist,
)
from app.tasks.market_data import run_price_import

stocks_router = APIRouter(prefix="/stocks", tags=["stocks"])
watchlist_router = APIRouter(prefix="/watchlist", tags=["watchlist"])
prices_router = APIRouter(prefix="/prices", tags=["prices"])


@stocks_router.get("", response_model=StockListResponse)
def get_stocks(
    _: AdminAccount = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> StockListResponse:
    return StockListResponse(stocks=[serialize_stock(stock) for stock in list_stocks(db)])


@stocks_router.get("/{symbol}", response_model=StockResponse)
def get_stock(
    symbol: str,
    _: AdminAccount = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> StockResponse:
    try:
        normalized = normalize_symbol(symbol)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    stock = db.query(Stock).filter(Stock.symbol == normalized).one_or_none()
    if stock is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stock not found")
    return serialize_stock(stock)


@watchlist_router.get("", response_model=WatchlistResponse)
def get_watchlist(
    _: AdminAccount = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> WatchlistResponse:
    return serialize_watchlist(db)


@watchlist_router.post("/symbols", response_model=WatchlistResponse, status_code=status.HTTP_201_CREATED)
def add_symbol(
    payload: WatchlistSymbolRequest,
    _: AdminAccount = Depends(get_current_admin),
    __=Depends(require_csrf),
    db: Session = Depends(get_db),
) -> WatchlistResponse:
    try:
        entry = add_watchlist_symbol(db, payload.symbol, payload.notes)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    audit(
        db,
        actor_type="admin",
        action="watchlist.add_symbol",
        entity_type="stock",
        entity_id=str(entry.stock_id),
        details={"symbol": entry.stock.symbol},
    )
    db.commit()
    return serialize_watchlist(db)


@watchlist_router.delete("/symbols/{symbol}", response_model=WatchlistResponse)
def remove_symbol(
    symbol: str,
    _: AdminAccount = Depends(get_current_admin),
    __=Depends(require_csrf),
    db: Session = Depends(get_db),
) -> WatchlistResponse:
    try:
        removed = remove_watchlist_symbol(db, symbol)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    if not removed:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Watchlist symbol not found")

    audit(
        db,
        actor_type="admin",
        action="watchlist.remove_symbol",
        entity_type="stock",
        entity_id=normalize_symbol(symbol),
    )
    db.commit()
    return serialize_watchlist(db)


@watchlist_router.post("/import-csv", response_model=WatchlistCsvImportResponse)
def import_csv(
    payload: WatchlistCsvImportRequest,
    _: AdminAccount = Depends(get_current_admin),
    __=Depends(require_csrf),
    db: Session = Depends(get_db),
) -> WatchlistCsvImportResponse:
    added, skipped = import_watchlist_csv(db, payload.csv_text)
    audit(
        db,
        actor_type="admin",
        action="watchlist.import_csv",
        entity_type="watchlist",
        details={"added_count": len(added), "skipped_count": len(skipped)},
    )
    db.commit()
    return WatchlistCsvImportResponse(
        added=added,
        skipped=skipped,
        watchlist=serialize_watchlist(db),
    )


@prices_router.post("/import", response_model=JobResponse, status_code=status.HTTP_202_ACCEPTED)
def import_prices(
    payload: PriceImportRequest,
    admin: AdminAccount = Depends(get_current_admin),
    __=Depends(require_csrf),
    db: Session = Depends(get_db),
) -> JobResponse:
    job = create_job(
        db,
        job_type="price_import",
        message="Daily price import queued",
        payload=payload.model_dump(),
        created_by_admin_id=admin.id,
    )
    db.commit()
    db.refresh(job)

    try:
        task_result = run_price_import.delay(job.id)
    except Exception as exc:
        update_job_status(
            db,
            job,
            status="failed",
            progress_percent=0,
            message="Daily price import could not be queued",
            failure_details={"error": str(exc)},
        )
        db.commit()
        db.refresh(job)
        return serialize_job(job)

    job.celery_task_id = task_result.id
    db.commit()
    db.refresh(job)
    return serialize_job(job)


@prices_router.get("/{symbol}/daily", response_model=DailyPriceListResponse)
def get_daily_prices(
    symbol: str,
    _: AdminAccount = Depends(get_current_admin),
    db: Session = Depends(get_db),
    limit: int = Query(default=100, ge=1, le=1000),
) -> DailyPriceListResponse:
    try:
        normalized = normalize_symbol(symbol)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    prices = list_daily_prices(db, normalized, limit=limit)
    return DailyPriceListResponse(
        symbol=normalized,
        prices=[serialize_daily_price(price) for price in prices],
    )


@prices_router.get("/freshness", response_model=PriceFreshnessResponse)
def get_price_freshness(
    _: AdminAccount = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> PriceFreshnessResponse:
    return PriceFreshnessResponse(symbols=price_freshness(db))
