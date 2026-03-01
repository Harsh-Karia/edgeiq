"""Backtest routes — view historical accuracy and calibration data."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from database import TradeOutcome, get_db

router = APIRouter(prefix="/backtest", tags=["backtest"])


@router.get("/results")
async def get_backtest_results(db: AsyncSession = Depends(get_db)):
    """Aggregate historical accuracy, ROI, and Brier score from trade outcomes."""
    result = await db.execute(select(TradeOutcome))
    outcomes = result.scalars().all()

    if not outcomes:
        return {
            "total_trades": 0,
            "accuracy": 0,
            "total_pnl_cents": 0,
            "avg_brier_score": 0,
            "trades": [],
        }

    total = len(outcomes)
    correct = sum(1 for o in outcomes if o.was_correct)
    total_pnl = sum(o.pnl_cents or 0 for o in outcomes)
    avg_brier = sum(o.brier_score or 0 for o in outcomes) / total

    return {
        "total_trades": total,
        "accuracy": round(correct / total, 3),
        "total_pnl_cents": total_pnl,
        "avg_brier_score": round(avg_brier, 4),
        "trades": [
            {
                "market_id": o.market_id,
                "model_probability": o.model_probability,
                "entry_price": o.entry_price,
                "side": o.side,
                "resolution": o.resolution,
                "was_correct": o.was_correct,
                "pnl_cents": o.pnl_cents,
                "brier_score": o.brier_score,
                "resolved_at": str(o.resolved_at) if o.resolved_at else None,
            }
            for o in outcomes
        ],
    }


@router.get("/chart")
async def get_calibration_chart(db: AsyncSession = Depends(get_db)):
    """Build calibration chart data: predicted vs actual probability buckets."""
    result = await db.execute(select(TradeOutcome))
    outcomes = result.scalars().all()

    buckets: dict[int, dict] = {}
    for o in outcomes:
        prob = o.model_probability or 50
        bucket = int((prob // 10) * 10)
        if bucket not in buckets:
            buckets[bucket] = {"bucket": bucket, "count": 0, "correct": 0}
        buckets[bucket]["count"] += 1
        if o.was_correct:
            buckets[bucket]["correct"] += 1

    calibration = []
    for b in sorted(buckets.values(), key=lambda x: x["bucket"]):
        b["actual_rate"] = round(b["correct"] / b["count"], 3) if b["count"] > 0 else 0
        b["predicted_rate"] = (b["bucket"] + 5) / 100
        calibration.append(b)

    return {"calibration": calibration}


@router.post("/run")
async def run_backtest_route(num_markets: int = Query(50, le=200)):
    """Trigger a backtest run (can take several minutes)."""
    from backtest.backtester import run_backtest

    results = await run_backtest(num_markets=num_markets)
    return results
