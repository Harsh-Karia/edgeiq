"""Autopilot trading logic and trade helpers."""

import logging
from uuid import uuid4

from database import Position, async_session
from kalshi.client import kalshi_client

logger = logging.getLogger(__name__)


async def execute_trade(
    user: dict,
    analysis: dict,
    market: dict,
) -> dict | None:
    """Place a trade on Kalshi and record the position.

    Returns the new position dict or None if nothing was placed.
    """
    signal = analysis.get("signal", "NO EDGE")
    if signal == "NO EDGE":
        return None

    side = "yes" if signal == "BUY YES" else "no"
    entry_price = market["yes_price"] if side == "yes" else market["no_price"]
    price_cents = int(entry_price * 100)
    stake_cents = user.get("default_stake_cents", 2500)
    num_contracts = max(1, stake_cents // price_cents)

    try:
        order = await kalshi_client.place_order(
            ticker=market["id"],
            side=side,
            count=num_contracts,
            price_cents=price_cents,
        )
    except Exception:
        logger.exception("Failed to place order for %s", market["id"])
        return None

    position_data = {
        "id": uuid4(),
        "user_id": user["id"],
        "market_id": market["id"],
        "analysis_id": analysis.get("analysis_id"),
        "side": side.upper(),
        "entry_price": entry_price,
        "stake_cents": stake_cents,
        "num_contracts": num_contracts,
        "current_price": entry_price,
        "unrealized_pnl_cents": 0,
        "status": "open",
        "kalshi_order_id": order.get("order_id") or order.get("id"),
    }

    async with async_session() as session:
        session.add(Position(**position_data))
        await session.commit()

    return position_data


async def maybe_autopilot_trade(user: dict, analysis: dict, market: dict) -> dict | None:
    """Trade automatically if the user has autopilot enabled and criteria match."""
    if not user.get("autopilot_enabled"):
        return None

    min_conf = user.get("autopilot_min_confidence", "high")
    if analysis.get("confidence") != min_conf and min_conf == "high":
        return None

    return await execute_trade(user, analysis, market)


async def sell_position_on_kalshi(position: dict, market: dict) -> dict | None:
    """Sell / close a position on Kalshi."""
    side = position["side"].lower()
    price_cents = int(
        (market["yes_price"] if side == "yes" else market["no_price"]) * 100
    )

    try:
        order = await kalshi_client.sell_position(
            ticker=position["market_id"],
            side=side,
            count=position["num_contracts"],
            price_cents=price_cents,
        )
    except Exception:
        logger.exception("Failed to sell position %s", position["id"])
        return None

    return order
