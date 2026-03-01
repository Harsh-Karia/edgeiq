"""Background job scheduler using APScheduler."""

import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from database import Market, User, async_session
from kalshi.client import kalshi_client
from kalshi.parser import parse_market, triage_markets
from kalshi.trader import maybe_autopilot_trade
from monitor.position_monitor import monitor_open_positions
from pipeline import run_full_pipeline
from sqlalchemy import select

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


async def refresh_prices():
    """Every 5 min: fetch latest Kalshi prices and update stored markets."""
    try:
        raw_markets = await kalshi_client.get_sports_markets()
        async with async_session() as session:
            for raw in raw_markets:
                parsed = parse_market(raw)
                existing = await session.get(Market, parsed["id"])
                if existing:
                    existing.yes_price = parsed["yes_price"]
                    existing.no_price = parsed["no_price"]
                    existing.volume = parsed["volume"]
                    existing.status = parsed["status"]
                    existing.resolution = parsed.get("resolution")
                else:
                    session.add(Market(**parsed))
            await session.commit()
        logger.info("Refreshed %d market prices", len(raw_markets))
    except Exception:
        logger.exception("refresh_prices failed")


async def scan_for_signals():
    """Every hour: run full pipeline on triaged markets, notify users of edges."""
    try:
        # Gather user sport preferences
        async with async_session() as session:
            result = await session.execute(select(User))
            users = result.scalars().all()

        if not users:
            return

        all_sports = set()
        for u in users:
            if u.sports_preferences:
                all_sports.update(u.sports_preferences)

        # Fetch and triage markets
        raw_markets = await kalshi_client.get_sports_markets()
        triaged = triage_markets(raw_markets, user_sports=list(all_sports) if all_sports else None)
        logger.info("Triaged %d markets for signal scan", len(triaged))

        for market in triaged[:20]:  # cap at 20 per cycle to manage API costs
            try:
                analysis = await run_full_pipeline(market)
                if analysis.get("signal") != "NO EDGE":
                    logger.info(
                        "Signal found: %s on %s (edge %.1f%%)",
                        analysis["signal"],
                        market.get("question", ""),
                        analysis.get("edge", 0) * 100,
                    )
                    # Check autopilot for each user
                    for user in users:
                        prefs = user.sports_preferences or []
                        if market.get("sport") in prefs or not prefs:
                            user_dict = {
                                "id": str(user.id),
                                "autopilot_enabled": user.autopilot_enabled,
                                "autopilot_min_confidence": user.autopilot_min_confidence,
                                "default_stake_cents": user.default_stake_cents,
                            }
                            await maybe_autopilot_trade(user_dict, analysis, market)
            except Exception:
                logger.exception("Pipeline failed for market %s", market.get("id"))
    except Exception:
        logger.exception("scan_for_signals failed")


async def check_resolutions():
    """Every 10 min: check for resolved markets and record outcomes."""
    try:
        await monitor_open_positions()
    except Exception:
        logger.exception("check_resolutions failed")


def start_scheduler():
    """Register all scheduled jobs and start the scheduler."""
    scheduler.add_job(refresh_prices, "interval", minutes=5, id="refresh_prices")
    scheduler.add_job(scan_for_signals, "interval", hours=1, id="scan_for_signals")
    scheduler.add_job(check_resolutions, "interval", minutes=10, id="check_resolutions")
    scheduler.add_job(monitor_open_positions, "interval", minutes=5, id="monitor_positions")
    scheduler.start()
    logger.info("Scheduler started with 4 background jobs")
