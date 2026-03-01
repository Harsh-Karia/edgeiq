"""Backtester — runs the pipeline on resolved markets to validate model accuracy."""

import logging

from kalshi.client import kalshi_client
from kalshi.parser import parse_market
from pipeline import run_full_pipeline

logger = logging.getLogger(__name__)


def _calculate_pnl(analysis: dict, market: dict) -> int:
    """Calculate hypothetical P&L in cents for a $25 stake."""
    signal = analysis.get("signal", "NO EDGE")
    resolution = market.get("resolution", "").upper()
    stake_cents = 2500

    if signal == "NO EDGE":
        return 0

    if signal == "BUY YES":
        entry_price = market.get("yes_price", 0.5)
        num_contracts = max(1, int(stake_cents / (entry_price * 100)))
        if resolution == "YES":
            return int((1 - entry_price) * num_contracts * 100)
        else:
            return int(-entry_price * num_contracts * 100)
    else:  # BUY NO
        entry_price = market.get("no_price", 0.5)
        num_contracts = max(1, int(stake_cents / (entry_price * 100)))
        if resolution == "NO":
            return int((1 - entry_price) * num_contracts * 100)
        else:
            return int(-entry_price * num_contracts * 100)


def _build_calibration_data(results: list[dict]) -> list[dict]:
    """Group results into probability buckets for a calibration chart."""
    buckets = {}
    for r in results:
        prob = r.get("model_prob", 50)
        bucket = (prob // 10) * 10  # 0, 10, 20, ..., 90
        if bucket not in buckets:
            buckets[bucket] = {"bucket": bucket, "count": 0, "correct": 0}
        buckets[bucket]["count"] += 1
        if r.get("was_correct"):
            buckets[bucket]["correct"] += 1

    calibration = []
    for b in sorted(buckets.values(), key=lambda x: x["bucket"]):
        b["actual_rate"] = round(b["correct"] / b["count"], 3) if b["count"] > 0 else 0
        b["predicted_rate"] = (b["bucket"] + 5) / 100  # midpoint
        calibration.append(b)
    return calibration


async def run_backtest(num_markets: int = 50) -> dict:
    """Run the full pipeline on resolved Kalshi markets.

    Returns aggregate stats + per-trade details.
    """
    logger.info("Starting backtest on %d resolved markets", num_markets)

    raw_markets = await kalshi_client.get_resolved_markets(limit=num_markets)
    results: list[dict] = []

    for raw in raw_markets:
        market = parse_market(raw)
        if not market.get("sport"):
            continue
        if not market.get("resolution"):
            continue

        try:
            analysis = await run_full_pipeline(market)
        except Exception:
            logger.exception("Pipeline failed for %s", market.get("id"))
            continue

        resolution = market.get("resolution", "").upper()
        was_correct = (
            (analysis.get("signal") == "BUY YES" and resolution == "YES")
            or (analysis.get("signal") == "BUY NO" and resolution == "NO")
            or (analysis.get("signal") == "NO EDGE")  # no trade = not wrong
        )

        brier = ((analysis.get("probability", 50) / 100) - (1 if resolution == "YES" else 0)) ** 2
        pnl = _calculate_pnl(analysis, market)

        results.append({
            "market_id": market["id"],
            "question": market.get("question", ""),
            "model_prob": analysis.get("probability", 50),
            "market_price": market.get("yes_price", 0.5),
            "signal": analysis.get("signal", "NO EDGE"),
            "resolution": resolution,
            "was_correct": was_correct,
            "brier_score": round(brier, 4),
            "edge": analysis.get("edge", 0),
            "pnl_cents": pnl,
        })

    trades = [r for r in results if r["signal"] != "NO EDGE"]
    total = len(trades) or 1

    return {
        "total_markets_analyzed": len(results),
        "total_trades": len(trades),
        "accuracy": round(sum(1 for t in trades if t["was_correct"]) / total, 3),
        "total_pnl_cents": sum(t["pnl_cents"] for t in trades),
        "avg_brier_score": round(sum(r["brier_score"] for r in results) / max(len(results), 1), 4),
        "avg_edge": round(sum(abs(t["edge"]) for t in trades) / total, 4),
        "calibration_buckets": _build_calibration_data(results),
        "trades": results,
    }
