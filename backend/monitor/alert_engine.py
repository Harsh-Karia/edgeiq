"""Alert engine — decides when to surface alerts to users and at what severity."""

import logging
from uuid import uuid4

from sqlalchemy import select

from database import Alert, async_session

logger = logging.getLogger(__name__)


async def create_alert(
    user_id: str,
    position: dict | None,
    market: dict,
    new_analysis: dict,
    reason: str,
) -> dict | None:
    """Evaluate whether a change warrants an alert and persist it.

    reason: 'line_move', 'model_update', 'injury_change'
    """
    signal = new_analysis.get("signal", "NO EDGE")
    edge = new_analysis.get("edge", 0)

    # Determine severity and message
    if reason == "model_update" and position:
        old_signal = position.get("side", "").upper()
        # Signal reversal → urgent
        if (old_signal == "YES" and signal == "BUY NO") or (old_signal == "NO" and signal == "BUY YES"):
            severity = "urgent"
            message = (
                f"Model reversal on {market.get('question', '')}! "
                f"New signal is {signal} (edge {edge:+.1%}). "
                f"Your {old_signal} position may be at risk."
            )
            action_options = [
                {"label": f"Sell now at {market.get('yes_price', 0):.0%}", "action": "sell"},
                {"label": "Hold position", "action": "dismiss"},
            ]
        else:
            severity = "warning"
            message = (
                f"Model update on {market.get('question', '')}. "
                f"Probability shifted — new edge is {edge:+.1%}."
            )
            action_options = [
                {"label": "Review position", "action": "review"},
                {"label": "Dismiss", "action": "dismiss"},
            ]

    elif reason == "line_move":
        if edge > 0.05:
            severity = "info"
            message = (
                f"Price moved in your favor on {market.get('question', '')}. "
                f"Consider locking in profit."
            )
            action_options = [
                {"label": "Lock in profit", "action": "sell"},
                {"label": "Hold for more", "action": "dismiss"},
            ]
        elif edge < -0.05:
            severity = "warning"
            message = (
                f"Price moved against you on {market.get('question', '')}. "
                f"Edge has shrunk to {edge:+.1%}."
            )
            action_options = [
                {"label": "Sell now", "action": "sell"},
                {"label": "Hold", "action": "dismiss"},
            ]
        else:
            return None  # not worth alerting

    elif reason == "injury_change":
        severity = "warning"
        message = (
            f"Injury update detected for {market.get('question', '')}. "
            f"Re-analysis suggests edge is now {edge:+.1%}."
        )
        action_options = [
            {"label": "Review", "action": "review"},
            {"label": "Dismiss", "action": "dismiss"},
        ]
    else:
        return None

    alert_data = {
        "id": uuid4(),
        "user_id": user_id,
        "position_id": position.get("id") if position else None,
        "market_id": market.get("id"),
        "type": reason,
        "severity": severity,
        "message": message,
        "action_options": action_options,
        "is_read": False,
        "is_acted_on": False,
    }

    async with async_session() as session:
        session.add(Alert(**alert_data))
        await session.commit()

    logger.info("Alert created: [%s] %s for user %s", severity, reason, user_id)
    return alert_data
