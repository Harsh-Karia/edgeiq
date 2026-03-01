"""Position monitor — watches open positions for material changes."""

import logging
from uuid import UUID

from sqlalchemy import select

from database import Market, MarketAnalysis, Position, User, async_session
from kalshi.client import kalshi_client
from monitor.alert_engine import create_alert

logger = logging.getLogger(__name__)

# Import pipeline lazily to avoid circular imports
_pipeline = None


def _get_pipeline():
    global _pipeline
    if _pipeline is None:
        from pipeline import run_full_pipeline
        _pipeline = run_full_pipeline
    return _pipeline


async def monitor_open_positions():
    """Check all open positions for price moves, re-analyze if needed."""
    async with async_session() as session:
        result = await session.execute(
            select(Position).where(Position.status == "open")
        )
        positions = result.scalars().all()

    if not positions:
        return

    logger.info("Monitoring %d open positions", len(positions))

    for pos in positions:
        try:
            await _check_position(pos)
        except Exception:
            logger.exception("Error monitoring position %s", pos.id)


async def _check_position(pos: Position):
    """Check a single position for changes."""
    # Fetch latest market data
    try:
        raw_market = await kalshi_client.get_market(pos.market_id)
    except Exception:
        logger.warning("Could not fetch market %s", pos.market_id)
        return

    yes_price = raw_market.get("yes_ask", 0)
    if isinstance(yes_price, int) and yes_price > 1:
        yes_price = yes_price / 100

    # Check for resolution
    if raw_market.get("result"):
        await _handle_resolution(pos, raw_market)
        return

    # Check 1: significant price move?
    old_price = pos.current_price or pos.entry_price
    price_delta = abs(yes_price - old_price)

    # Update current price and unrealized P&L
    if pos.side == "YES":
        unrealized = int((yes_price - pos.entry_price) * pos.num_contracts * 100)
    else:
        unrealized = int((pos.entry_price - yes_price) * pos.num_contracts * 100)

    async with async_session() as session:
        pos.current_price = yes_price
        pos.unrealized_pnl_cents = unrealized
        session.add(pos)
        await session.commit()

    # Check 2: if price moved > 5 cents, re-analyze
    if price_delta > 0.05:
        logger.info("Line move of %.2f on %s, re-analyzing", price_delta, pos.market_id)
        market_dict = {
            "id": pos.market_id,
            "question": raw_market.get("title", ""),
            "sport": None,  # will be inferred
            "teams": [],
            "yes_price": yes_price,
            "no_price": 1 - yes_price,
            "closes_at": raw_market.get("close_time"),
        }

        pipeline = _get_pipeline()
        new_analysis = await pipeline(market_dict)

        # Fetch user for alert
        async with async_session() as session:
            user_result = await session.execute(
                select(User).where(User.id == pos.user_id)
            )
            user = user_result.scalar_one_or_none()

        if user and new_analysis:
            pos_dict = {
                "id": str(pos.id),
                "side": pos.side,
                "entry_price": pos.entry_price,
            }
            prob_delta = abs(
                new_analysis.get("probability", 50)
                - (pos.entry_price * 100 if pos.side == "YES" else (1 - pos.entry_price) * 100)
            )
            if prob_delta > 10:
                await create_alert(
                    user_id=str(user.id),
                    position=pos_dict,
                    market=market_dict,
                    new_analysis=new_analysis,
                    reason="model_update",
                )
            else:
                await create_alert(
                    user_id=str(user.id),
                    position=pos_dict,
                    market=market_dict,
                    new_analysis=new_analysis,
                    reason="line_move",
                )


async def _handle_resolution(pos: Position, raw_market: dict):
    """Handle a resolved market — close position and record outcome."""
    from database import TradeOutcome

    resolution = raw_market.get("result", "").upper()
    was_correct = (
        (pos.side == "YES" and resolution == "YES")
        or (pos.side == "NO" and resolution == "NO")
    )
    pnl = (
        int((1 - pos.entry_price) * pos.num_contracts * 100)
        if was_correct
        else int(-pos.entry_price * pos.num_contracts * 100)
    )

    async with async_session() as session:
        pos.status = "resolved"
        pos.close_price = 1.0 if was_correct else 0.0
        pos.realized_pnl_cents = pnl
        session.add(pos)

        outcome = TradeOutcome(
            position_id=pos.id,
            market_id=pos.market_id,
            user_id=pos.user_id,
            model_probability=pos.entry_price * 100,
            entry_price=pos.entry_price,
            side=pos.side,
            resolution=resolution,
            was_correct=was_correct,
            pnl_cents=pnl,
            brier_score=(pos.entry_price - (1 if resolution == "YES" else 0)) ** 2,
        )
        session.add(outcome)
        await session.commit()

    logger.info(
        "Position %s resolved: %s (correct=%s, pnl=%d cents)",
        pos.id, resolution, was_correct, pnl,
    )
